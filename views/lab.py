"""Prompt inspection and application without consuming inference."""
import streamlit as st

from evaluation.experiment import DEFAULT_LIMITS
from prompts.profiles import MAX_CUSTOM_LENGTH, PROFILE_DESCRIPTIONS, PROFILES, build_prompt
from views.art import agent_avatar


def _preview(profile: str, custom: str) -> None:
    try:
        material = build_prompt(
            profile, custom, model_calls=DEFAULT_LIMITS.model_calls,
            tool_calls=DEFAULT_LIMITS.tool_calls, seconds=DEFAULT_LIMITS.seconds,
        )
    except ValueError as error:
        st.info(str(error))
        return
    st.caption(f"{PROFILE_DESCRIPTIONS[profile]} Version {material.version}.")
    st.code(material.system, language=None, wrap_lines=True)
    if material.examples:
        st.markdown("**Example conversation**")
        for message in material.examples:
            st.text(f"{'Observation' if message.type == 'human' else 'Tool action'} · {message.content}")


def lab_page(arena_page) -> None:
    st.title("Prompt Engineering Lab")
    st.write("Give the same AI two sets of instructions. See which robot does better on the same map with the same budget.")

    defaults = st.session_state.defaults
    selected = {}
    custom = {}
    for team, (name, column) in enumerate(zip(("alpha", "beta"), st.columns(2))):
        with column, st.container(key=f"lab-{name}"):
            st.html(f'<div class="intro-bot team-{team}"><img src="{agent_avatar(team)}" alt="">'
                    f'<strong>{name.title()}</strong></div>')
            selected[name] = st.selectbox(
                f"{name.title()} profile", tuple(PROFILES),
                filter_mode=None,
                index=tuple(PROFILES).index(defaults[name]), key=f"lab_profile_{name}",
            )
            custom[name] = st.text_area(
                f"Custom strategy for {name.title()}", key=f"lab_text_{name}",
                value=st.session_state[f"custom_{name}"], max_chars=MAX_CUSTOM_LENGTH, height=100,
                help="Select Custom to include this strategy. It cannot grant new tools.",
            )
    applied = st.button("Apply to next live experiment", type="primary", icon=":material/check:")
    if applied:
        if any(selected[name] == "Custom" and not custom[name].strip() for name in selected):
            st.warning("Add strategy text for each agent using the Custom profile.")
        else:
            st.session_state.defaults = {**defaults, **selected}
            for name, value in custom.items():
                st.session_state[f"custom_{name}"] = value
            st.session_state.next_game = "Prompt test"
            st.success("Applied to the next experiment. An existing pair keeps the prompts it started with.")
    st.page_link(arena_page, label="Go to Agent Arena", icon=":material/arrow_forward:")

    st.subheader("Inspect the system messages")
    for name, column in zip(("alpha", "beta"), st.columns(2)):
        with column:
            st.markdown(f"**{name.title()} · {selected[name]}**")
            _preview(selected[name], custom[name])
    st.subheader("What each part does")
    st.markdown(
        "- **Shared rules** define the objective, coordinates, tools and limits for every profile.\n"
        "- **Strategy** gives the model guidance on making choices.\n"
        "- **Examples** demonstrate how to connect an observation to a tool action.\n"
        "- **Initial observation** gives both agents the same starting view. Tool results become later messages."
    )
    st.caption("For an iterative trial, identify one trace pattern, change one instruction and rerun the same seeds.")
