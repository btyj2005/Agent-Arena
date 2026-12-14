"""Beginner-friendly overview, implementation guide, and applications."""
from html import escape

import streamlit as st

from agents.nvidia import DEFAULT_ENDPOINT, DEFAULT_MODEL, MINIMAX, MODEL_NAMES, ModelConfig
from views.art import agent_avatar, motion_image, scene
from views.render import card
from views.state import hosted, publish_link
from views.tour import request_tour

LESSONS = [
    ("11, 13", "NVIDIA NIM and ChatNVIDIA", "agents/nvidia.py"),
    ("14–16", "Bounded turns, paired iteration and reusable prompt templates", "prompts/profiles.py"),
    ("21–24", "LCEL composition, runnable transformations and parallel analyses", "evaluation/report.py"),
    ("31–33", "System instructions, human messages and few-shot AI examples", "prompts/profiles.py"),
    ("34–36", "Observable actions and private per-mission message history", "agents/run.py"),
    ("41–43", "Structured reports and Pydantic validation", "evaluation/report.py"),
    ("51–52", "Validated tool schemas and an autonomous create_agent graph", "agents/tools.py"),
]
APPLICATIONS = [
    ("Warehouse automation", "Route a robot through aisles to pick items. Walls stand in for blocked aisles and cores stand in for pick-list items."),
    ("Logistics", "Finish a delivery plan within time or fuel limits. Extraction represents the final depot and actions represent steps in the route."),
    ("IT operations", "Inspect service status and request an approved diagnostic. Scan and check_status stand in for read-only queries, and a fixed interface bounds what the agent can do."),
    ("Business automation", "Complete a workflow by checking information before calling an approved service. Extraction models a final action with prerequisites."),
    ("Customer support", "Look up a request and perform an authorized action. Inventory models the facts collected before resolution."),
    ("Resource optimisation", "Compare routes by cost and completion. Moving through a hazard models an action that is possible but consumes a scarce resource faster."),
]


def overview_page(arena_page) -> None:
    with st.container(key="arena-hero"):
        left, right = st.columns([1, 1.07], vertical_alignment="center")
        with left:
            st.html(
                '<div class="intro"><p>Interactive Agentic AI Playground</p>'
                '<h1>Agent <em>Arena</em></h1>'
                '<p>Two robots. Three energy cores. Which AI can find its way out before the battery runs dry?</p></div>'
            )
            if st.session_state.get("offer_guide", True):
                with st.container(horizontal=True, vertical_alignment="center", key="first-visit"):
                    st.html(f'<div class="invitation"><img src="{agent_avatar(0)}" alt="Alpha">'
                            '<p>New here? Click <b>How to play</b> and I’ll show you how we choose our moves.</p></div>')
                    if st.button("✕", type="tertiary", key="dismiss-guide",
                                 help="Dismiss this tip"):
                        st.session_state.offer_guide = False
                        st.rerun()
            with st.container(horizontal=True, vertical_alignment="center", key="home-actions"):
                if st.button("Enter Arena", type="primary", icon=":material/play_arrow:"):
                    st.switch_page(arena_page)
                if st.button("How to play", icon=":material/help:", type="tertiary", key="home-guide"):
                    request_tour()
                    st.switch_page(arena_page)
        with right:
            animated = not st.session_state.reduce_motion
            st.html(motion_image(scene(animated), scene(False) if animated else None,
                                 "Alpha and Beta on a floating grid of crystals and barriers", "scene"))
    model = ModelConfig.from_env()
    st.header("Meet the agents")
    if model.endpoint.rstrip("/") == DEFAULT_ENDPOINT:
        opponent = MINIMAX if model.model != MINIMAX else DEFAULT_MODEL
        with st.container(key="intro-agents", horizontal=True, vertical_alignment="center"):
            for team, (label, name) in enumerate((("Alpha", model.display_name), ("Beta", MODEL_NAMES[opponent]))):
                st.html(f'<div class="intro-bot team-{team}"><img src="{agent_avatar(team)}" alt="">'
                        f'<div><strong>{label}</strong><p>{escape(name)}</p></div></div>')
            if st.session_state.pair is not None:
                if st.button("Return to match", icon=":material/play_arrow:"):
                    st.switch_page(arena_page)
            elif st.button("Set up live duel", icon=":material/bolt:"):
                st.session_state.next_game = "Model duel"
                st.switch_page(arena_page)
        invitation = ("Start a live duel without signing up, or try Practice with two simulated robots."
                      if hosted() else "Connect NVIDIA in Settings for a live duel, or try Practice with two simulated robots.")
        st.write("Each live AI chooses its next move from what it can see. " + invitation)
    else:
        st.write("Try two strategies in Practice or use Prompt test to compare instructions on your configured model.")
    with st.container(horizontal=True, vertical_alignment="center", key="about-project"):
        repository = publish_link("ARENA_REPOSITORY_URL")
        if repository:
            st.link_button("View on GitHub", repository, icon=":material/code:")
        st.caption("An independent Republic Polytechnic student project. Explore how agents can plan "
                   "routes and manage limited resources in warehouses and deliveries.")


def how_page() -> None:
    st.title("How It Works")
    st.write("Each turn, the AI sees nearby tiles, chooses an action and learns what changed.")
    st.subheader("How an agent plays")
    topic = st.segmented_control("Explore a lesson", ["Prompts", "Tools", "Memory", "Evaluation"],
                                 default="Prompts", required=True, label_visibility="collapsed")
    examples = {
        "Prompts": ("Give the AI a strategy", "Instructions change how the same model plays. In Prompt Lab, "
                    "ask Beta to avoid hazards. Compare its route with Alpha’s on the same map."),
        "Tools": ("Turn a choice into an action", "A model can ask to move one tile. LangChain passes that request to the game. "
                  "Python blocks a move into a wall and tells the model what happened."),
        "Memory": ("Use earlier feedback", "Each robot has its own conversation history. After a blocked move, the AI "
                   "can use that feedback on its next turn. It can still make the same mistake."),
        "Evaluation": ("Measure the outcome", "Python counts the actions and energy used. An optional AI "
                       "report explains these numbers. A schema checks that the report includes its limitations."),
    }
    lesson, example = examples[topic]
    st.html(f'<div class="lesson-tip"><img src="{agent_avatar(int(topic in ("Tools", "Evaluation")))}" alt="">'
            f'<div><strong>{lesson}</strong><p>{escape(example)}</p></div></div>')
    st.graphviz_chart(
        """digraph {
          graph [bgcolor="transparent", rankdir="LR", pad=".25", nodesep=".35"]
          node [shape="box", style="rounded,filled", color="#9a82e3", fillcolor="#252341", fontcolor="#f5f5ff"]
          edge [color="#58e3d1", fontcolor="#d9d5ef"]
          "Mission prompt" -> "NVIDIA NIM model" -> "LangChain tools" -> "Python rules"
          "Python rules" -> "Game feedback"
          "Game feedback" -> "NVIDIA NIM model" [label="next turn"]
        }""",
        width="stretch",
    )
    st.subheader("The pieces in a turn")
    st.markdown(
        "- **Large language model.** Predicts a useful response to the messages it receives. In live play, that "
        "response can request a named tool with arguments. **NVIDIA NIM** serves the model through a chat API.\n"
        "- **Prompt engineering.** Shapes the instructions and examples. The **system message** sets the shared rules "
        "and strategy. **Few-shot prompting** adds sample observations and corresponding actions.\n"
        "- **LangChain and tool calling.** ChatNVIDIA connects to the endpoint. create_agent supplies the tools "
        "and handles requests and tool-result messages. The model selects a tool. Python validates and executes it.\n"
        "- **Autonomous loop.** The next decision uses the tool result and prior messages. The loop ends on success, "
        "failure, a preset limit or a visitor stop. The app shows tool traces and outcomes.\n"
        "- **LCEL and structured output.** The report chain composes runnable steps. Python prepares the metrics, "
        "the model explains them, and Pydantic checks the fields in its JSON response."
    )
    with st.expander("Tool and validation example", expanded=True):
        st.code(
            '@tool(args_schema=MoveArguments)\ndef move(direction: Direction, purpose: ActionPurpose | None = None) -> dict:\n'
            '    """Move exactly one tile and observe the result and nearby tiles."""\n'
            '    return mission.execute("move", {"direction": direction}, purpose=purpose)',
            language="python",
        )
    with st.expander("LCEL report example"):
        st.code("prepare = RunnableParallel(outcomes=RunnableLambda(_outcomes), efficiency=RunnableLambda(_efficiency))",
                language="python", wrap_lines=True)
        st.write("The parallel branches read the same result and prepare different facts. The next stages format "
                 "the prompt, query the model and parse a Pydantic report.")
    st.subheader("Explore the code")
    repository = publish_link("ARENA_REPOSITORY_URL")
    for _, feature, path in LESSONS:
        code = f"[{path}]({repository}/blob/main/{path})" if repository else f"`{path}`"
        st.markdown(f"{feature} · {code}")
    if repository:
        st.link_button("Read the learning walkthrough ↗", f"{repository}/blob/main/docs/walkthrough.md")


def applications_page() -> None:
    st.title("Real-World Applications")
    st.write("Each mission mechanic is a small example of an agent selecting actions under constraints.")
    for offset in range(0, len(APPLICATIONS), 2):
        for column, item in zip(st.columns(2), APPLICATIONS[offset:offset + 2]):
            with column:
                card(*item)
    st.info("Agent Arena is an educational simulation. Production industrial control requires independent "
            "safety systems, approvals, monitoring and domain-specific validation.")
