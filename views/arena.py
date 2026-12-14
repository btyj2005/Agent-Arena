"""Set up a match and follow both agents, one observed turn at a time."""
from dataclasses import replace
from html import escape
import json
from secrets import randbelow
from time import monotonic

import streamlit as st

from agents.nvidia import DEFAULT_ENDPOINT, DEFAULT_MODEL, MINIMAX, MISTRAL, MODEL_NAMES, ModelConfig
from agents.quota import SharedLimitReached
from agents.run import DEMO_POLICIES, describe_action, explain_action
from evaluation.experiment import DEMO, LIVE, LABELS, Experiment, PairConfig
from game.engine import Mission, Snapshot
from game.maps import DIFFICULTIES, LAYOUTS, difficulty_name, make_map
from prompts.profiles import PROFILES
from views.art import agent_avatar
from views.render import LEGEND, agent_panel, board
from views.state import SHARED_NOTICE, archive, hosted, live_access, live_available
from views.tour import render_tour, request_tour

PRACTICE = "Practice"
DUEL = "Model duel"
PROMPTS = "Prompt test"
OUTCOMES = {
    "running": "Playing", "success": "Extracted", "game_failure": "Failed",
    "api_failure": "API error", "interrupted": "Stopped", "limit": "Limit reached",
}
REASONS = {
    "extracted": "All three cores extracted.",
    "energy_depleted": "The battery ran out.",
    "action_budget": "All available actions were used.",
    "tool_budget": "Tool call limit reached.",
    "model_budget": "Model request limit reached.",
    "time_budget": "Time limit reached.",
    "no_tool_selected": "The model ended two turns without selecting a usable tool.",
    "demo_route_ended": "The demo route ended.",
    "authentication_failed": "NVIDIA could not authorize this match. Try Practice for now.",
    "rate_limited": "NVIDIA rate limit reached. Try again later.",
    "request_timeout": "The model took too long to reply.",
    "provider_unavailable": "The model is temporarily unavailable.",
    "model_or_endpoint_rejected": "NVIDIA rejected this model or request. Try another model.",
    "provider_error": "The model service could not complete the turn.",
    "stopped_by_visitor": "Stopped by the player.",
    "shared_limit": SHARED_NOTICE,
}


def _identity(config: PairConfig, team: int) -> str:
    if config.mode == DEMO:
        return f"{DEMO_POLICIES[team]} · Simulated"
    name = config.model_for(team).display_name
    return name if config.opponent else f"{name} · {config.profiles[team]} prompt"


def _shuffle() -> None:
    current = int(st.session_state.arena_seed)
    layout = st.session_state.arena_map
    old_map = make_map(layout, current)
    # A seed picks one of eight rotations/reflections. Always change the preview.
    start = randbelow(999_999)
    for offset in range(100):
        candidate = (start + offset) % 1_000_000
        if make_map(layout, candidate).rows != old_map.rows:
            st.session_state.arena_seed = candidate
            break


def _setup() -> None:
    session = st.session_state
    defaults = session.defaults
    model = ModelConfig.from_env()
    modes = [PRACTICE, DUEL, PROMPTS] if model.endpoint.rstrip("/") == DEFAULT_ENDPOINT else [PRACTICE, PROMPTS]
    initial = session.get("next_game", PRACTICE)
    with st.container(key="arena-layout"):
        preview, options = st.columns([2.08, 1], gap="medium")
        with options, st.container(key="match-setup"):
            st.subheader("Match setup")
            mode = st.segmented_control("Game mode", modes, default=initial if initial in modes else PRACTICE,
                                        required=True, width="stretch", label_visibility="collapsed")
            profiles = (defaults["alpha"], defaults["beta"])
            opponent = None
            if mode == PRACTICE:
                st.caption("Two simulated robots. No setup needed.")
            elif mode == DUEL:
                st.caption("Two live AI models get the same instructions.")
                challengers = [name for name in (MINIMAX, MISTRAL, DEFAULT_MODEL) if name != model.model]
                opponent = st.selectbox("Beta model", challengers, format_func=MODEL_NAMES.get, filter_mode=None)
                profiles = ("Engineered", "Engineered")
                model = replace(model, timeout=30)
            else:
                st.caption("One live model. Try different instructions for each robot.")
                a, b = st.columns(2)
                profiles = tuple(
                    col.selectbox(f"{name} prompt", tuple(PROFILES), index=tuple(PROFILES).index(profiles[i]),
                                  filter_mode=None)
                    for i, (name, col) in enumerate(zip(LABELS, (a, b)))
                )
            layout = st.selectbox("Map", tuple(LAYOUTS), index=tuple(LAYOUTS).index(defaults["layout"]),
                                  key="arena_map", filter_mode=None)
            with st.container(key="route-settings"):
                difficulty = st.selectbox("Difficulty", tuple(DIFFICULTIES),
                                          index=tuple(DIFFICULTIES).index(difficulty_name(defaults["difficulty"])),
                                          filter_mode=None)
                with st.container(horizontal=True, vertical_alignment="bottom", gap="small"):
                    seed = st.number_input(
                        "Map seed", min_value=0, max_value=999_999, value=defaults["seed"],
                        step=1, key="arena_seed",
                        help="This number selects a rotation or flip of the map. Use the same map and seed "
                             "to repeat a layout, or click Shuffle to try another one.",
                    )
                    st.button("Shuffle", icon=":material/shuffle:", on_click=_shuffle)
            live = mode != PRACTICE
            if live and not live_available():
                st.caption("Open Settings in the top bar to connect NVIDIA Build.")
            elif live and hosted() and not session.visitor_nim_key:
                st.caption("Live play is included while shared capacity lasts.")
            start = st.button("Start match", type="primary", icon=":material/play_arrow:", width="stretch",
                              key="start-match")
            config = PairConfig(
                mode=LIVE if live else DEMO, layout=layout, difficulty=difficulty, seed=int(seed),
                profiles=profiles, custom=(session.custom_alpha, session.custom_beta) if live else ("", ""),
                model=model, opponent=opponent,
            )
            if start:
                _start(config, mode)
        with preview:
            arena = make_map(layout, int(seed))
            limits = DIFFICULTIES[difficulty]
            state = Snapshot(arena.start, limits.energy, 0, ())
            with st.container(key="arena-boards"):
                for team, column in enumerate(st.columns(2)):
                    with column:
                        agent_panel(
                            LABELS[team], team, _identity(config, team), "Ready", state, limits,
                            board(arena, state, team, [], animate=False, trail=False, vision=False),
                        )
            st.html(LEGEND)


def _start(config: PairConfig, mode: str) -> None:
    if any(p == "Custom" and not c.strip() for p, c in zip(config.profiles, config.custom)) and config.mode == LIVE:
        st.warning("Write your custom instructions in Prompt Lab first.")
        return
    try:
        key, reserve_next = "", None
        if config.mode == LIVE:
            key, reserve_next = live_access(config.model_for(0), config.model_for(1))
            if not key:
                st.warning("Connect NVIDIA under Settings or choose Practice.")
                return
        pair = Experiment(config, key, reserve_next=reserve_next)
    except SharedLimitReached:
        st.warning(SHARED_NOTICE)
        return
    except Exception:
        st.error("The live model could not connect. Try again later or choose Practice.")
        return
    session = st.session_state
    defaults = session.defaults
    session.defaults = {
        "layout": config.layout, "difficulty": config.difficulty, "seed": config.seed,
        "alpha": defaults["alpha"] if config.opponent else config.profiles[0],
        "beta": defaults["beta"] if config.opponent else config.profiles[1],
    }
    session.pair = pair
    session.next_game = mode
    session.opening_turn = True
    session.replay = session.automatic = False
    st.rerun()


def _agent_card(pair: Experiment, team: int, index: int, trail: bool, vision: bool, animate: bool) -> None:
    mission = pair.runs[team].mission
    frame = pair.frames[index][team]
    events = mission.events[:frame.event_count]
    state = frame.state
    acted = index > 0 and frame.event_count > pair.frames[index - 1][team].event_count
    agent_panel(
        LABELS[team], team, _identity(pair.config, team),
        "Ready" if index == 0 else OUTCOMES[state.status], state, mission.difficulty,
        board(pair.map, state, team, events, animate=acted and animate and not st.session_state.reduce_motion,
              trail=trail, vision=vision),
    )
    if state.reason:
        st.caption(REASONS[state.reason])


def _mission_chat(pair: Experiment, frame_index: int) -> None:
    with st.container(key="chat-panel"):
        st.subheader("Mission chat")
        with st.container(height=430, border=False, autoscroll=True, key="mission-chat"):
            if not any(frame.event_count for frame in pair.frames[frame_index]):
                st.caption("Messages appear as each robot acts.")
            for turn in range(1, frame_index + 1):
                earlier, current = pair.frames[turn - 1:turn + 1]
                for team in ((0, 1) if turn % 2 else (1, 0)):
                    run = pair.runs[team]
                    name = LABELS[team]
                    speaker = name
                    if pair.config.mode == LIVE:
                        speaker += " · " + pair.config.model_for(team).display_name
                    events = run.mission.events[earlier[team].event_count:current[team].event_count]
                    for event in events:
                        explanation = explain_action(event, run.policy)
                        with st.chat_message(name, avatar=agent_avatar(team)):
                            st.html(f'<div class="speaker team-{team}"><b>{escape(speaker)}</b><span>Turn {turn}</span></div>')
                            st.write(describe_action(event))
                            if explanation.source == "Agent’s stated goal":
                                st.caption(f"Goal · {explanation.text}")
                            elif run.policy and event.tool == "move" and event.result["ok"]:
                                st.caption(("I’m taking the shortest route.", "I’m taking the route that saves energy.")[team])
                            elif explanation.source == "Tool purpose" and event.tool != "scan_environment":
                                st.caption(f"Purpose · {explanation.text}")


def _technical_details(pair: Experiment, team: int, index: int) -> None:
    run = pair.runs[team]
    recent = run.mission.events[:pair.frames[index][team].event_count]
    if pair.config.mode == LIVE:
        st.caption(f"{pair.config.model_for(team).model} · {run.prompt.profile} prompt · {run.prompt.version}")
        with st.popover("Inspect applied prompt", key=f"applied_prompt_{team}"):
            st.code(run.prompt.system, language=None, wrap_lines=True)
            initial = Mission(pair.map, run.mission.difficulty).scan()
            for message in run.prompt.messages(initial):
                st.text(f"{message.type} · {message.content}")
    if not recent:
        st.caption("No tool calls at this turn.")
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
                            key=f"trace_{pair.id}_{team}", filter_mode=None)
    st.json(recent[selected].result, expanded=False)


def _finish(pair: Experiment, *, reset: bool = False) -> None:
    pair.stop()
    archive(pair)
    st.session_state.automatic = False
    if reset:
        st.session_state.pair = None
    st.rerun()


def _controls(pair: Experiment, results_page) -> bool:
    session = st.session_state
    with st.container(horizontal=True, key="match-controls", vertical_alignment="center"):
        if session.replay:
            if st.button("Exit replay", icon=":material/close:"):
                session.replay = False
                st.rerun()
            return False
        if pair.finished:
            if st.button("New match", type="primary", icon=":material/add:"):
                _finish(pair, reset=True)
            if st.button("Replay", icon=":material/replay:"):
                session.replay = True
                st.rerun()
            if st.button("See results", icon=":material/bar_chart:"):
                session.results_mode = pair.config.mode
                st.switch_page(results_page)
            return False
        if session.automatic:
            if st.button("Pause", type="primary", icon=":material/pause:"):
                session.automatic = False
                st.rerun()
        elif st.button("Auto play", type="primary", icon=":material/play_arrow:"):
            session.automatic = True
            session.due = monotonic()
            st.rerun()
        action = st.button("Next turn", disabled=session.automatic, icon=":material/skip_next:")
        if st.button("Stop", icon=":material/stop:"):
            _finish(pair)
        if st.button("Reset", icon=":material/restart_alt:"):
            _finish(pair, reset=True)
        if pair.config.mode == DEMO:
            st.segmented_control("Playback speed", ("0.5×", "1×", "2×"), required=True,
                                 default="1×", key="game_speed", label_visibility="collapsed")
        return action


def comparison(pair: Experiment, index: int) -> str:
    alpha, beta = (frame.state for frame in pair.frames[index])
    if any(state.status in {"api_failure", "interrupted"} for state in (alpha, beta)):
        return "Match incomplete"
    if alpha.status == beta.status == "success":
        if alpha.energy == beta.energy:
            return "Both escaped with equal energy"
        name = "Alpha" if alpha.energy > beta.energy else "Beta"
        return f"Both escaped · {name} saved {abs(alpha.energy - beta.energy)} more energy"
    if "success" in (alpha.status, beta.status):
        return ("Alpha" if alpha.status == "success" else "Beta") + " escaped with all three cores"
    if "running" not in (alpha.status, beta.status):
        return "Neither agent reached extraction"
    gap = len(alpha.collected) - len(beta.collected)
    if gap:
        name = "Alpha" if gap > 0 else "Beta"
        return f"{name} leads by {abs(gap)} {'core' if abs(gap) == 1 else 'cores'}"
    return "Equal cores · Race to the exit" if len(alpha.collected) == 3 else "Level on cores"


def arena_page(results_page) -> None:
    with st.container(horizontal=True, key="arena-heading", vertical_alignment="center"):
        st.title("Core recovery", width="content")
        st.button("How to play", key="guide-button", icon=":material/help:", on_click=request_tour)
    pair = st.session_state.pair
    if pair is None:
        st.write("Collect three gold cores and reach the green exit before energy or actions run out.")
        _setup()
        render_tour("setup")
        return
    session = st.session_state
    config = pair.config
    interval = 3.5 if config.mode == LIVE else 0.4
    mode = PRACTICE if config.mode == DEMO else DUEL if config.opponent else PROMPTS
    st.caption(f"{mode} · {config.layout} · {config.difficulty} · Seed {config.seed}  /  Collect 3 cores and reach the exit.")

    @st.fragment(run_every=interval if session.automatic else None)
    def controls_and_board():
        step = _controls(pair, results_page)
        opening = session.pop("opening_turn", False)
        due = session.automatic and monotonic() >= session.due
        advance = not pair.finished and (opening or step or due)
        if advance:
            if config.mode == LIVE:
                with st.spinner("Waiting for the live agents to choose their actions…"):
                    pair.step()
            else:
                pair.step()
            delay = 3.5 if config.mode == LIVE else {"0.5×": 1.48, "1×": .71, "2×": .32}[session.game_speed]
            session.due = monotonic() + delay
            if pair.finished:
                archive(pair)
                session.automatic = False
                st.rerun()
        index = len(pair.frames) - 1
        if session.replay:
            index = st.slider("Replay turn", 0, index, 0, key=f"replay_{pair.id}")
            st.caption("Review this session’s turns without calling the models.")
        with st.container(horizontal=True, vertical_alignment="center", key="arena-tools"):
            st.markdown(f"**Turn {index}** · {comparison(pair, index)}")
            trail = st.toggle("Show trails", value=True)
            vision = st.toggle("Agent view", help="Show just the tiles each robot can see on this turn.")
        with st.container(key="arena-layout"):
            comparison_panel, chat = st.columns([2.08, 1], gap="medium")
            with comparison_panel:
                with st.container(key="arena-boards"):
                    for team, column in enumerate(st.columns(2)):
                        with column:
                            _agent_card(pair, team, index, trail, vision, advance or pair.finished and not session.replay)
                st.html(LEGEND)
            with chat:
                _mission_chat(pair, index)
        technical = st.expander("Technical details", on_change="rerun")
        if technical.open:
            with technical:
                for team, tab in enumerate(st.tabs(LABELS)):
                    with tab:
                        _technical_details(pair, team, index)

    controls_and_board()
    render_tour("replay" if session.replay else "results" if pair.finished else "playing")
