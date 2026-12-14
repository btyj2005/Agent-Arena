"""Pair configuration, execution, and objective measurements."""
from collections.abc import Callable
from dataclasses import asdict, dataclass, field, replace
from datetime import datetime, timezone
from uuid import uuid4

from agents.nvidia import ModelConfig
from agents.run import DEMO_POLICIES, AgentRun, Limits
from game.engine import Mission, Snapshot
from game.maps import DIFFICULTIES, difficulty_name, make_map
from prompts.profiles import build_prompt

DEMO = "Deterministic demo"
LIVE = "NVIDIA live"
LABELS = ("Alpha", "Beta")
DEFAULT_LIMITS = Limits()


@dataclass(frozen=True)
class PairConfig:
    mode: str = DEMO
    layout: str = "Crosswind"
    difficulty: str = "Normal"
    seed: int = 42
    profiles: tuple[str, str] = ("Basic", "Engineered")
    custom: tuple[str, str] = field(default=("", ""), repr=False)
    model: ModelConfig = ModelConfig()
    limits: Limits = DEFAULT_LIMITS
    opponent: str | None = None

    def __post_init__(self):
        object.__setattr__(self, "difficulty", difficulty_name(self.difficulty))
        if self.mode not in {DEMO, LIVE} or self.difficulty not in DIFFICULTIES:
            raise ValueError("Choose a supported experiment mode and difficulty.")
        if len(self.profiles) != 2 or len(self.custom) != 2:
            raise ValueError("An experiment requires two prompt selections.")
        if self.opponent is not None:
            if self.mode != LIVE or self.opponent == self.model.model:
                raise ValueError("Choose two different models for a live matchup.")
            if self.profiles[0] != self.profiles[1] or (
                self.profiles[0] == "Custom" and self.custom[0].strip() != self.custom[1].strip()
            ):
                raise ValueError("A model matchup needs the same prompt for both players.")
        if not (1 <= self.limits.model_calls <= 64 and 1 <= self.limits.tool_calls <= 64
                and 1 <= self.limits.seconds <= 240):
            raise ValueError("Run limits are outside the supported range.")

    def model_for(self, index: int) -> ModelConfig:
        if index == 1 and self.opponent:
            return replace(self.model, model=self.opponent)
        return self.model


@dataclass(frozen=True)
class Frame:
    state: Snapshot
    event_count: int


class Experiment:
    def __init__(self, config: PairConfig, api_key: str = "", mock_models: tuple | None = None,
                 *, reserve_next: Callable[[], None] | None = None):
        self.config = config
        self.id = uuid4().hex[:12]
        self.started = datetime.now(timezone.utc).isoformat(timespec="seconds")
        self.saved = False
        self.closed = False
        self.map = make_map(config.layout, config.seed)
        self.runs = []
        for index in range(2):
            # Demo policies have no prompt dependency, including a pending Custom selection.
            live = config.mode == LIVE
            prompt = build_prompt(
                config.profiles[index] if live else "Basic", config.custom[index] if live else "",
                model_calls=config.limits.model_calls, tool_calls=config.limits.tool_calls,
                seconds=config.limits.seconds,
            )
            self.runs.append(AgentRun(
                Mission(self.map, DIFFICULTIES[config.difficulty]), prompt, config.limits,
                policy=None if live else DEMO_POLICIES[index],
                config=config.model_for(index), api_key=api_key, model=mock_models[index] if mock_models else None,
                reserve_next=reserve_next if live else None,
            ))
        self.frames = [self._frames()]

    @property
    def finished(self) -> bool:
        return all(run.mission.state.status != "running" for run in self.runs)

    def _frames(self) -> tuple[Frame, Frame]:
        return tuple(Frame(run.mission.state, len(run.mission.events)) for run in self.runs)

    def step(self) -> None:
        if self.finished:
            return
        # Alternate first mover to reduce systematic ordering effects in provider requests.
        for index in ((0, 1) if len(self.frames) % 2 else (1, 0)):
            self.runs[index].step()
            if self.runs[index].mission.state.reason == "shared_limit":
                self.runs[1 - index].mission.end("interrupted", "shared_limit")
                break
        self.frames.append(self._frames())
        self._release_if_finished()

    def stop(self) -> None:
        if self.finished:
            return
        for run in self.runs:
            run.mission.end("interrupted", "stopped_by_visitor")
        self.frames.append(self._frames())
        self._release_if_finished()

    def _release_if_finished(self) -> None:
        if self.finished and not self.closed:
            for run in self.runs:
                run.close()
            self.closed = True

    def result(self, *, traces: bool = False) -> dict:
        config = self.config
        rows = []
        for index, (label, run) in enumerate(zip(LABELS, self.runs)):
            mission = run.mission
            state = mission.state
            rows.append({
                "agent": label,
                "model": config.model_for(index).model if config.mode == LIVE else None,
                "profile": run.prompt.profile if config.mode == LIVE else None,
                "prompt_version": run.prompt.version if config.mode == LIVE else None,
                "policy": run.policy,
                "outcome": state.status,
                "reason": state.reason,
                "cores": len(state.collected),
                "energy_remaining": state.energy,
                "energy_used": mission.initial.energy - state.energy,
                "actions": state.actions,
                "invalid_actions": sum(not event.result["ok"] for event in mission.events),
                "tool_calls": len(mission.events),
                "model_calls": run.model_calls,
                "execution_seconds": round(run.active_seconds, 3),
                "input_tokens": run.input_tokens,
                "output_tokens": run.output_tokens,
                "usage_responses": run.usage_responses,
                **({"trace": run.trace()} if traces else {}),
            })
        return {
            "id": self.id, "mode": config.mode, "started_utc": self.started,
            "comparison": "Models" if config.opponent else ("Prompts" if config.mode == LIVE else "Routes"),
            "layout": config.layout, "difficulty": config.difficulty, "seed": config.seed,
            "model": asdict(config.model) if config.mode == LIVE else None,
            "limits": asdict(config.limits), "agents": rows,
        }
