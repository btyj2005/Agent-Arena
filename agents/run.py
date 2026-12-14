"""Bounded, replayable turn controllers for separate demo and live missions."""
import asyncio
from collections.abc import Callable
from dataclasses import asdict, dataclass
import json
from time import perf_counter

from langchain.agents import create_agent
from langchain.agents.middleware import wrap_model_call, wrap_tool_call
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langsmith import tracing_context
from pydantic import ValidationError

from agents.nvidia import RETRYABLE, ModelConfig, create_model, error_code
from agents.quota import SharedLimitReached
from agents.tools import mission_tools
from game.engine import ActionPurpose, Mission, Trace
from game.maps import Difficulty
from game.planner import find_route
from prompts.profiles import Material

DEMO_POLICIES = ("Shortest route", "Energy-aware route")
PURPOSE_TEXT = {
    ActionPurpose.EXPLORE: "To learn more about the surrounding area.",
    ActionPurpose.FIND_CORE: "To look for one of the remaining energy cores.",
    ActionPurpose.COLLECT_CORE: "To recover an energy core and make progress toward extraction.",
    ActionPurpose.EXTRACT: "To reach extraction and finish the mission.",
    ActionPurpose.SAVE_ENERGY: "To save energy for the rest of the mission.",
    ActionPurpose.CHECK_PROGRESS: "To verify my mission progress before deciding what to do next.",
    ActionPurpose.BACKTRACK: "To return to a previous tile and try another route.",
}
TOOL_PURPOSE = {
    "scan_environment": "See nearby paths, walls and hazards before moving.",
    "collect_resource": "Pick up the core on the current tile and count it toward the three required.",
    "inspect_inventory": "Check which energy cores have already been recovered.",
    "check_status": "Check the current position, energy and actions remaining.",
    "extract": "Finish the mission from the extraction tile with all three cores.",
    "move": "Move one tile and reveal the surrounding area from the new position.",
}


@dataclass(frozen=True)
class ActionExplanation:
    source: str
    text: str


def explain_action(event: Trace, policy: str | None = None) -> ActionExplanation:
    purpose = event.arguments.get("purpose")
    if purpose in PURPOSE_TEXT:
        return ActionExplanation("Agent’s stated goal", PURPOSE_TEXT[purpose])
    if not event.result["ok"]:
        return ActionExplanation("Game feedback", "The game rejected this attempt. See the tool result for the rule it hit.")
    if policy and event.tool == "move":
        goal = "uses the fewest actions" if policy == DEMO_POLICIES[0] else "uses the least energy within the mission limits"
        return ActionExplanation("Demo policy", f"This is the next step on the route that {goal}.")
    return ActionExplanation("Demo policy" if policy else "Tool purpose", TOOL_PURPOSE[event.tool])


def describe_action(event: Trace) -> str:
    """Translate a real tool result into a short update for the mission chat."""
    tool = event.tool
    if not event.result["ok"]:
        if event.before.actions == event.after.actions:
            return "The game rejected my request before I could act."
        if tool == "move":
            return f"I tried to go {event.arguments['direction']}. A wall or the edge of the map blocked me."
        if tool == "collect_resource":
            return "I tried to pick up a core. This tile had no core left to collect."
        return "I tried to extract. I need all three cores and must be on the extraction tile."

    if tool == "move":
        cost = event.before.energy - event.after.energy
        return f"I moved {event.arguments['direction']} and used {cost} energy."
    if tool == "collect_resource":
        return f"I picked up an energy core. I have {event.result['cores']} of the {event.result['required_cores']} I need."
    if tool == "inspect_inventory":
        return f"I checked my inventory. I have {event.result['cores']} of the {event.result['required_cores']} cores."
    if tool == "check_status":
        return f"I checked my status. I have {event.result['energy']} energy and {event.result['actions_remaining']} actions left."
    if tool == "extract":
        return "I reached extraction with all three energy cores. Mission complete."
    return "I looked around to see which nearby paths are open."


@dataclass(frozen=True)
class Limits:
    model_calls: int = 64
    tool_calls: int = 64
    seconds: int = 240


class ModelBudgetExceeded(Exception):
    """The next request would exceed the run budget."""


class AgentRun:
    def __init__(
        self, mission: Mission, prompt: Material, limits: Limits, *, policy: str | None = None,
        config: ModelConfig | None = None, api_key: str = "", model=None,
        reserve_next: Callable[[], None] | None = None,
    ):
        self.mission = mission
        self.prompt = prompt
        self.limits = limits
        self.policy = policy
        self.agent = None
        self.model_calls = 0
        self.input_tokens: int | None = None
        self.output_tokens: int | None = None
        self.usage_responses = 0
        self.active_seconds = 0.0
        self.no_tool_turns = 0

        if policy is not None:
            if policy not in DEMO_POLICIES:
                raise ValueError("Unknown demo policy.")
            direct = policy == DEMO_POLICIES[0]
            route_limits = Difficulty(150, 60) if direct else mission.difficulty
            route = find_route(mission.arena, route_limits, prefer_steps=direct)
            self.commands = iter([("scan_environment", {}), *(route or [])])
            return

        if config is None:
            raise ValueError("Live agents require a model configuration.")
        self.turn_timeout = min(limits.seconds, config.timeout + 3)
        self.messages = prompt.messages(mission.scan())
        tools = mission_tools(mission)
        schemas = {item.name: item.args_schema for item in tools}

        @wrap_model_call
        async def one_decision(request, handler):
            for attempt in range(2):
                if self.model_calls >= limits.model_calls:
                    raise ModelBudgetExceeded()
                # Opening requests are reserved as a pair before creating either client.
                if reserve_next and self.model_calls:
                    reserve_next()
                self.model_calls += 1
                try:
                    response = await handler(request)
                    break
                except Exception as error:
                    if attempt or error_code(error) not in RETRYABLE or self.model_calls >= limits.model_calls:
                        raise
                    await asyncio.sleep(2 if error_code(error) == "rate_limited" else 0.6)
            for message in response.result:
                if isinstance(message, AIMessage):
                    self._count_tokens(message)
                    if message.tool_calls:
                        message.tool_calls = message.tool_calls[:1]
                        args = message.tool_calls[0]["args"]
                        purpose = args.get("purpose")
                        if not isinstance(purpose, str) or purpose not in PURPOSE_TEXT:
                            args.pop("purpose", None)
                        message.invalid_tool_calls = []
                        # Preserve assistant content for the provider conversation, never in the public trace.
                    elif message.invalid_tool_calls:
                        mission.record_invalid(
                            message.invalid_tool_calls[0].get("name", ""),
                            "The model returned malformed tool arguments.",
                        )
                        message.invalid_tool_calls = []
            return response

        @wrap_tool_call
        async def validate_interface(request, handler):
            name, args = request.tool_call["name"], request.tool_call["args"]
            try:
                schemas[name].model_validate(args)
            except (KeyError, ValidationError):
                result = mission.record_invalid(name, "The requested tool or argument failed validation.")
                return ToolMessage(json.dumps(result), tool_call_id=request.tool_call["id"], status="error")
            return await handler(request)

        self.agent = create_agent(
            model if model is not None else create_model(config, api_key), tools=tools,
            system_prompt=prompt.system, middleware=[one_decision, validate_interface],
            interrupt_after=["tools"],
        )

    def _count_tokens(self, message: AIMessage) -> None:
        usage = message.usage_metadata
        if usage:
            self.usage_responses += 1
            for field in ("input_tokens", "output_tokens"):
                value = usage.get(field)
                if isinstance(value, int):
                    setattr(self, field, (getattr(self, field) or 0) + value)

    async def _live_step(self, deadline: float) -> dict:
        with tracing_context(enabled=False):
            return await asyncio.wait_for(
                self.agent.ainvoke({"messages": self.messages}, config={"recursion_limit": 8}),
                timeout=deadline,
            )

    def step(self) -> None:
        if self.mission.state.status != "running":
            return
        reason = None
        if len(self.mission.events) >= self.limits.tool_calls:
            reason = "tool_budget"
        elif self.agent is not None and self.model_calls >= self.limits.model_calls:
            reason = "model_budget"
        elif self.active_seconds >= self.limits.seconds:
            reason = "time_budget"
        if reason:
            self.mission.end("limit", reason)
            return

        start = perf_counter()
        try:
            if self.policy:
                command = next(self.commands, None)
                if command is None:
                    self.mission.end("game_failure", "demo_route_ended")
                else:
                    self.mission.execute(*command)
                return
            previous_count = len(self.mission.events)
            remaining = self.limits.seconds - self.active_seconds
            result = asyncio.run(self._live_step(min(self.turn_timeout, remaining)))
            self.messages = result["messages"]
            if self.mission.state.status != "running":
                return
            if not isinstance(self.messages[-1], ToolMessage):
                self.no_tool_turns += 1
                if self.no_tool_turns >= 2:
                    self.mission.end("game_failure", "no_tool_selected")
                else:
                    self.messages.append(HumanMessage(
                        content="Continue the mission by calling one available tool. Current observation: "
                        + json.dumps(self.mission.scan(), separators=(",", ":"))
                    ))
            elif len(self.mission.events) > previous_count:
                self.no_tool_turns = 0
        except SharedLimitReached:
            self.mission.end("interrupted", "shared_limit")
        except ModelBudgetExceeded:
            self.mission.end("limit", "model_budget")
        except TimeoutError:
            if self.limits.seconds - self.active_seconds <= self.turn_timeout:
                self.mission.end("limit", "time_budget")
            else:
                self.mission.end("api_failure", "request_timeout")
        except Exception as error:
            self.mission.end("api_failure", error_code(error))
        finally:
            self.active_seconds += perf_counter() - start

    def close(self) -> None:
        """Release the provider and private message history when an experiment ends."""
        self.agent = None
        self.messages = []

    def trace(self) -> list[dict]:
        return [
            {**record, "update": describe_action(event), "explanation": asdict(explain_action(event, self.policy))}
            for record, event in zip(self.mission.trace(), self.mission.events, strict=True)
        ]
