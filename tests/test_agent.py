"""OFFLINE mock model outputs. These tests never make a NVIDIA API request."""
from collections.abc import Iterator, Sequence
from datetime import datetime
from typing import Any

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, ToolMessage
import pytest

from agents.nvidia import DEFAULT_MODEL, MINIMAX, ModelConfig, create_model, error_code
from agents.quota import SharedBudget
from agents.run import AgentRun, Limits
from agents.tools import MoveArguments, mission_tools
from evaluation.experiment import DEFAULT_LIMITS, DEMO, LIVE, Experiment, PairConfig
from evaluation.metrics import as_csv, comparison_rows, success_summary
from evaluation.report import report_chain
from game.engine import Mission
from game.maps import DIFFICULTIES, make_map
from prompts.profiles import build_prompt


class MockToolModel(GenericFakeChatModel):
    seen: list = []
    bound: list = []

    def bind_tools(self, tools: Sequence, **kwargs: Any):
        self.bound = [item.name for item in tools]
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        self.seen.append(messages)
        return super()._generate(messages, stop, run_manager, **kwargs)


def calls(*items):
    return AIMessage(
        content="", tool_calls=[{"name": name, "args": args, "id": f"mock-{i}"}
                              for i, (name, args) in enumerate(items)],
        usage_metadata={"input_tokens": 20, "output_tokens": 5, "total_tokens": 25},
    )


def prompt(profile="Basic", custom="", limits=DEFAULT_LIMITS):
    return build_prompt(profile, custom, model_calls=limits.model_calls, tool_calls=limits.tool_calls,
                        seconds=limits.seconds)


def agent(messages: Iterator, limits=DEFAULT_LIMITS):
    mission = Mission(make_map("Crosswind", 2), DIFFICULTIES["Normal"])
    fake = MockToolModel(messages=messages)
    return AgentRun(mission, prompt(limits=limits), limits, config=ModelConfig(), model=fake), fake


def test_mock_agent_uses_actual_tool_results_and_only_one_action_per_turn():
    run, fake = agent(iter([
        calls(("scan_environment", {}), ("move", {"direction": "east"})),
        AIMessage(content="", tool_calls=[{"name": "move", "args": {"direction": "east"}, "id": "mock-second"}]),
    ]))
    run.step()
    assert [event.tool for event in run.mission.events] == ["scan_environment"]
    assert isinstance(run.messages[-1], ToolMessage)
    run.step()
    assert run.mission.state.position == (1, 0)
    assert len(run.mission.events) == 2
    assert run.model_calls == 2
    assert run.input_tokens == 20 and run.output_tokens == 5 and run.usage_responses == 1
    assert fake.seen[-1][-1].type == "tool"
    assert "visible_tiles" in fake.seen[-1][-1].content
    assert "move" in fake.bound
    datetime.fromisoformat(run.mission.events[-1].timestamp)


def test_duel_uses_a_shared_prompt_but_separate_models_and_current_turns():
    models = tuple(MockToolModel(messages=iter([calls((tool, {}))]))
                   for tool in ("check_status", "scan_environment"))
    config = PairConfig(mode=LIVE, opponent=MINIMAX, profiles=("Engineered", "Engineered"))
    pair = Experiment(config, mock_models=models)
    assert not any(model.seen for model in models)
    assert pair.runs[0].prompt.system == pair.runs[1].prompt.system
    pair.step()
    pair.stop()
    result = pair.result(traces=True)
    assert [row["trace"][0]["tool"] for row in result["agents"]] == ["check_status", "scan_environment"]
    assert result["comparison"] == "Models"
    rows = comparison_rows([result], LIVE)
    assert [row["model"] for row in rows] == [DEFAULT_MODEL, MINIMAX]
    assert all(row["model_calls"] == 1 and row["max_model_calls"] == DEFAULT_LIMITS.model_calls for row in rows)


def test_duel_rejects_identical_models_or_unequal_instructions():
    with pytest.raises(ValueError, match="different models"):
        PairConfig(mode=LIVE, opponent=DEFAULT_MODEL)
    with pytest.raises(ValueError, match="same prompt"):
        PairConfig(mode=LIVE, opponent=MINIMAX)
    with pytest.raises(ValueError, match="same prompt"):
        PairConfig(mode=LIVE, opponent=MINIMAX, profiles=("Custom", "Custom"), custom=("east", "west"))


def test_shared_allowance_is_checked_before_retries_and_stops_the_pair():
    class TransientError(Exception):
        status_code = 503

    class Unavailable(MockToolModel):
        def _generate(self, *args, **kwargs):
            raise TransientError("private")

    budget = SharedBudget(per_day=2)
    budget.reserve("session", 2)
    pair = Experiment(PairConfig(mode=LIVE), mock_models=(
        Unavailable(messages=iter([])), MockToolModel(messages=iter([])),
    ), reserve_next=lambda: budget.reserve("session"))
    pair.step()
    assert pair.finished and pair.closed
    assert [r.model_calls for r in pair.runs] == [1, 0]
    assert all(r.mission.state.reason == "shared_limit" for r in pair.runs)
    assert success_summary(comparison_rows([pair.result()], LIVE))["completed_missions"] == 0


def test_known_invalid_and_unauthorized_tools_are_recorded_without_mutation():
    run, _ = agent(iter([
        calls(("move", {"direction": "diagonal", "unexpected": "private"})),
        AIMessage(content="", tool_calls=[{"name": "filesystem", "args": {"file": "secret"}, "id": "x"}]),
    ]))
    run.step()
    run.step()
    assert run.mission.state == run.mission.initial
    trace = run.mission.trace()
    assert len(trace) == 2
    assert not any(event["result"]["ok"] for event in trace)
    assert "private" not in str(trace) and "secret" not in str(trace)
    assert trace[1]["tool"] == "[unknown tool]"


def test_live_explanation_uses_only_the_structured_public_goal():
    run, _ = agent(iter([
        AIMessage(content="private model text", tool_calls=[
            {"name": "move", "args": {"direction": "east", "purpose": "explore"}, "id": "first"}
        ]),
        calls(("check_status", {"purpose": ["unsafe free text"]})),
    ]))
    run.step()
    run.step()
    move, status = run.trace()
    assert move["arguments"] == {"direction": "east", "purpose": "explore"}
    assert move["explanation"]["source"] == "Agent’s stated goal"
    assert "surrounding area" in move["explanation"]["text"]
    assert move["update"] == "I moved east and used 1 energy."
    assert status["result"]["ok"] and status["explanation"]["source"] == "Tool purpose"
    assert status["arguments"] == {}
    assert "private model text" not in str(run.trace()) and "unsafe free text" not in str(run.trace())


def test_tool_budget_model_budget_and_time_budget():
    for limits, expected in ((Limits(tool_calls=1), "tool_budget"), (Limits(model_calls=1), "model_budget")):
        run, _ = agent(iter([calls(("check_status", {}))]), limits)
        run.step()
        run.step()
        assert run.mission.state.reason == expected
        assert run.model_calls == 1 and len(run.mission.events) == 1
    run, _ = agent(iter([]), Limits(seconds=1))
    run.active_seconds = 1
    run.step()
    assert run.mission.state.reason == "time_budget"
    assert run.model_calls == 0


@pytest.mark.parametrize("code, reason, counted", [
    (429, "rate_limited", 2),
    (403, "authentication_failed", 1),
    (503, "provider_unavailable", 2),
])
def test_provider_failures_have_sanitized_results_and_bounded_retries(code, reason, counted):
    class OfflineProviderError(Exception):
        status_code = code

    class FailingModel(MockToolModel):
        def _generate(self, *args, **kwargs):
            raise OfflineProviderError("private provider response")
    mission = Mission(make_map("Circuit", 2), DIFFICULTIES["Normal"])
    run = AgentRun(mission, prompt(), DEFAULT_LIMITS, config=ModelConfig(),
                   model=FailingModel(messages=iter([])))
    run.step()
    assert mission.state.status == "api_failure"
    assert mission.state.reason == reason and run.model_calls == counted
    assert not mission.trace()


def test_prompt_versions_shared_rules_and_custom_braces():
    a, b, few = (prompt(name) for name in ("Basic", "Engineered", "Few-shot"))
    assert len({p.version for p in (a, b, few)}) == 3
    assert len({p.system.split("Strategy profile")[0] for p in (a, b, few)}) == 1
    assert [message.type for message in few.examples] == ["human", "ai"] * 3
    assert "{json}" in prompt("Custom", "Observe {json} before moving.").system
    with pytest.raises(ValueError):
        prompt("Custom")
    assert "direction" in MoveArguments.model_json_schema()["properties"]
    assert set(item.name for item in mission_tools(Mission(make_map("Circuit", 0), DIFFICULTIES["Normal"]))) == {
        "move", "scan_environment", "inspect_inventory", "check_status", "collect_resource", "extract"
    }


def test_provider_config_constructs_chat_nvidia_without_connecting():
    model = create_model(ModelConfig(), "test-only")
    assert type(model).__name__ == "ChatNVIDIA"
    assert model.model == ModelConfig().model and model.max_tokens == 512
    assert error_code(TimeoutError("private")) == "request_timeout"
    with pytest.raises(ValueError):
        ModelConfig(endpoint="https://user:pass@example.com/v1")
    with pytest.raises(ValueError):
        ModelConfig(endpoint="http://example.com/v1")


def test_summary_and_report_pipeline_with_factual_mock_output():
    pair = Experiment(PairConfig())
    while not pair.finished:
        pair.step()
    results = [pair.result(traces=True)]
    rows = comparison_rows(results, DEMO)
    assert comparison_rows(results, LIVE) == []
    assert success_summary(rows)["completed_missions"] == 2
    assert all(row["input_tokens"] is None and row["model_calls"] == 0 for row in rows)
    assert "prompt_version" in as_csv(rows)
    assert pair.result()["agents"][0]["policy"] == "Shortest route"

    pair_result = pair.result()
    fake = MockToolModel(messages=iter([AIMessage(
        content='{"comparison":"Both agents collected three cores.",'
                '"limitation":"One pair is a small sample.","next_trial":"Try a second seed."}'
    )]))
    report = report_chain(fake).invoke(pair_result)
    assert "three cores" in report.comparison and "small sample" in report.limitation
