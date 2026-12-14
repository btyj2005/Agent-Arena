"""Interactive paired missions, single-step execution and playback."""
import json
from time import monotonic

import streamlit as st

from agents.nvidia import KEY_HELP, ModelConfig
from agents.run import DEMO_POLICIES, describe_action, explain_action
from evaluation.experiment import DEFAULT_LIMITS, DEMO, LIVE, LABELS, Experiment, PairConfig
from game.engine import Snapshot
from game.maps import DIFFICULTIES, LAYOUTS, make_map
from prompts.profiles import PROFILES
from views.render import LEGEND, agent_avatar, agent_panel, board
from views.state import api_key, archive

OUTCOMES = {
    "running": "In progress", "success": "Mission complete", "game_failure": "Mission failed",
    "api_failure": "Provider failure", "interrupted": "Stopped", "limit": "Run limit reached",
}
REASONS = {
    "extracted": "All three cores extracted.",
    "energy_depleted": "The energy reserve reached zero.",
    "action_budget": "The mission used all available actions.",
    "tool_budget": "The run reached the tool-call cap.",
    "model_budget": "The run reached the model-request cap.",
    "time_budget": "The run reached the active execution deadline.",
    "no_tool_selected": "The model ended two turns without selecting a usable tool.",
    "demo_route_ended": "The demo policy had no remaining commands.",
    "authentication_failed": "NVIDIA rejected the key. Check its access in the NVIDIA API Catalog.",
    "rate_limited": "NVIDIA rate-limited the request. Wait before starting another run.",
    "request_timeout": "The model did not reply within the request deadline.",
    "provider_unavailable": "The inference service is temporarily unavailable.",
    "model_or_endpoint_rejected": "The provider rejected the model, request, or endpoint configuration.",
    "provider_error": "The model or inference service could not complete a turn.",
    "stopped_by_visitor": "The experiment was stopped.",
}


def _setup() -> None:
    config = st.session_state.defaults
    modes = (DEMO, LIVE)
    mode = st.radio("Execution mode", modes, index=modes.index(st.session_state.get("run_mode", DEMO)),
                    horizontal=True, key="arena_mode")
    st.session_state.run_mode = mode
    live = mode == LIVE
    if live:
        st.caption("NVIDIA selects each action. Add your key in the sidebar before starting.")
    else:
        st.caption("No API key required. Two Python route policies illustrate tool use and energy trade-offs.")

    with st.form("setup", border=True):
        left, middle, right = st.columns(3)
        layout = left.selectbox("Map", tuple(LAYOUTS), index=tuple(LAYOUTS).index(config["layout"]))
        difficulty = middle.selectbox("Difficulty", tuple(DIFFICULTIES), index=tuple(DIFFICULTIES).index(config["difficulty"]))
        seed = right.number_input("Map seed", min_value=0, max_value=999_999, value=config["seed"], step=1)
        profiles = (config["alpha"], config["beta"])
        if live:
            a, b = st.columns(2)
            profiles = (
                a.selectbox("Alpha prompt", tuple(PROFILES), index=tuple(PROFILES).index(profiles[0])),
                b.selectbox("Beta prompt", tuple(PROFILES), index=tuple(PROFILES).index(profiles[1])),
            )
        submitted = st.form_submit_button("Start", type="primary", icon=":material/play_arrow:")

    if not submitted:
        preview = make_map(layout, int(seed))
        state = Snapshot(preview.start, DIFFICULTIES[difficulty].energy, 0, ())
        st.caption("Starting conditions · Both agents begin on independent copies of this map.")
        with st.container(key="arena-boards"):
            for index, column in enumerate(st.columns(2)):
                with column:
                    strategy = profiles[index] if live else DEMO_POLICIES[index]
                    agent_panel(LABELS[index], index, strategy, "Ready", state, DIFFICULTIES[difficulty],
                                board(preview, state, index))
        st.html(LEGEND)
        return

    try:
        model = ModelConfig.from_env() if live else ModelConfig()
        key = api_key() if live else ""
        if live and not key:
            st.warning(KEY_HELP + " Use Live inference settings in the sidebar.")
            return
        pair = Experiment(PairConfig(
            mode, layout, difficulty, int(seed), profiles,
            (st.session_state.custom_alpha, st.session_state.custom_beta) if live else ("", ""),
            model, DEFAULT_LIMITS,
        ), key)
    except ValueError as error:
        st.error(error.args[0] if type(error) is ValueError and error.args else "Check the run configuration.")
        return
    except Exception:
        st.error("The model could not be initialized. Check your NVIDIA settings.")
        return
    st.session_state.defaults = {
        "layout": layout, "difficulty": difficulty, "seed": int(seed), "alpha": profiles[0], "beta": profiles[1],
    }
    st.session_state.pair = pair
    st.rerun()


def _agent_card(pair: Experiment, index: int, frame_index: int, *, animate: bool) -> None:
    run = pair.runs[index]
    mission = run.mission
    frame = pair.frames[frame_index][index]
    state = frame.state
    acted = frame_index > 0 and frame.event_count > pair.frames[frame_index - 1][index].event_count
    previous = mission.events[frame.event_count - 1].before.position if acted else None
    agent_panel(
        LABELS[index], index, run.policy or f"{run.prompt.profile} prompt",
        "Ready" if frame_index == 0 else OUTCOMES[state.status], state, mission.difficulty,
        board(pair.map, state, index, previous, animate=animate),
    )
    if state.reason:
        st.caption(REASONS[state.reason])


def _mission_chat(pair: Experiment, frame_index: int) -> None:
    st.subheader("Mission chat")
    with st.container(height=460, border=True, autoscroll=True, key="mission-chat"):
        if not any(frame.event_count for frame in pair.frames[frame_index]):
            st.caption("Advance a turn to hear from Alpha and Beta.")
        for turn in range(1, frame_index + 1):
            earlier, current = pair.frames[turn - 1:turn + 1]
            for index in ((0, 1) if turn % 2 else (1, 0)):
                run = pair.runs[index]
                for event in run.mission.events[earlier[index].event_count:current[index].event_count]:
                    explanation = explain_action(event, run.policy)
                    with st.chat_message(LABELS[index], avatar=agent_avatar(index)):
                        st.markdown(f"**{LABELS[index]}** · Turn {turn}")
                        st.write(describe_action(event))
                        if explanation.source != "Game feedback":
                            label = "What this does" if explanation.source == "Tool purpose" else "Why"
                            st.caption(f"{label} · {explanation.text}")


def _technical_details(pair: Experiment, index: int, frame_index: int) -> None:
    run = pair.runs[index]
    mission = run.mission
    recent = mission.events[:pair.frames[frame_index][index].event_count]
    if pair.config.mode == LIVE:
        with st.popover("Inspect applied prompt"):
            st.code(run.prompt.system, language=None, wrap_lines=True)
            for message in run.prompt.examples:
                st.text(f"{message.type}: {message.content}")
            st.code(run.prompt.messages(mission_for_initial_scan(pair, index))[-1].content,
                    language=None, wrap_lines=True)
    if not recent:
        st.caption("Tool calls appear here after the first turn.")
        return
    st.dataframe([
        {"UTC": event.timestamp, "Tool": event.tool, "Arguments": json.dumps(event.arguments),
         "Result": event.result["message"], "Accepted": event.result["ok"],
         "Energy": f"{event.before.energy} → {event.after.energy}",
         "Position": f"{event.before.position} → {event.after.position}"}
        for event in reversed(recent)
    ], hide_index=True, width="stretch")
    selected = st.selectbox("Inspect a tool result", range(len(recent) - 1, -1, -1),
                            format_func=lambda item: f"#{item + 1} · {recent[item].tool}",
                            key=f"trace_{pair.id}_{index}")
    st.json(recent[selected].result, expanded=False)


def mission_for_initial_scan(pair: Experiment, index: int) -> dict:
    # A fresh mission has the same initial observations, even during replay.
    from game.engine import Mission
    return Mission(pair.map, pair.runs[index].mission.difficulty).scan()


def _controls(pair: Experiment) -> bool:
    session = st.session_state
    if session.replay:
        if st.button("Exit replay", icon=":material/close:"):
            session.replay = False
            st.rerun()
        return False
    with st.container(horizontal=True):
        action = st.button("Next Step", type="primary", disabled=pair.finished or session.automatic)
        if session.automatic:
            if st.button("Pause", icon=":material/pause:"):
                session.automatic = False
                st.rerun()
        elif st.button("Run Automatically", disabled=pair.finished, icon=":material/fast_forward:"):
            session.automatic = True
            session.due = monotonic()
            st.rerun()
        if st.button("Stop", disabled=pair.finished):
            pair.stop()
            archive(pair)
            session.automatic = False
            st.rerun()
        if st.button("Reset"):
            if len(pair.frames) > 1 and not pair.finished:
                pair.stop()
                archive(pair)
            session.pair = None
            session.automatic = False
            st.rerun()
        if st.button("Replay", disabled=not pair.finished):
            session.replay = True
            st.rerun()
    return action


def arena_page() -> None:
    st.title("Agent Arena")
    st.caption("Recover three energy cores and reach extraction before running out of energy or actions.")
    pair = st.session_state.pair
    if pair is None:
        _setup()
        return
    config = pair.config
    st.markdown(f"**{config.mode}** · {config.layout} · {config.difficulty} · Seed {config.seed}")
    if config.mode == LIVE:
        st.caption(f"NVIDIA model · {config.model.model}")

    @st.fragment(run_every=0.55 if st.session_state.automatic else None)
    def controls_and_board():
        step = _controls(pair)
        now = monotonic()
        if not pair.finished and (step or (st.session_state.automatic and now >= st.session_state.due)):
            with st.spinner("Agents are taking their turns…" if config.mode == LIVE else "Advancing the demo…"):
                pair.step()
            st.session_state.due = monotonic() + (3.5 if config.mode == LIVE else 0.40)
            if pair.finished:
                archive(pair)
                if st.session_state.automatic:
                    st.session_state.automatic = False
                st.rerun()
        index = len(pair.frames) - 1
        if st.session_state.replay:
            index = st.slider("Replay turn", 0, index, 0, key=f"replay_{pair.id}")
            st.caption("Playback uses recorded state. No tools or model requests run.")
        else:
            st.caption(f"Turn {index}")
        with st.container(key="arena-layout"):
            comparison, chat = st.columns([2.1, 1], gap="medium")
            with comparison:
                st.subheader("Agent comparison")
                with st.container(key="arena-boards"):
                    for team, column in enumerate(st.columns(2, gap="small")):
                        with column:
                            _agent_card(pair, team, index, animate=not st.session_state.replay)
                st.html(LEGEND)
            with chat:
                _mission_chat(pair, index)
        with st.expander("Technical details"):
            for team, tab in enumerate(st.tabs(LABELS)):
                with tab:
                    _technical_details(pair, team, index)

    controls_and_board()
