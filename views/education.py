"""Beginner-friendly overview, implementation guide, and applications."""
import streamlit as st

from game.engine import Mission
from game.maps import DIFFICULTIES, make_map
from views.render import board, card
from views.state import publish_link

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
    arena = make_map("Crosswind", 2)
    mission = Mission(arena, DIFFICULTIES["Standard"])
    graphic = board(arena, mission.state, 0, hero=True)
    st.html(
        '<section class="arena-hero"><div>'
        '<div class="subtitle">Interactive Agentic AI Playground</div>'
        '<h1>Agent Arena</h1>'
        '<p>Watch two agents recover energy cores on the same map. See what they observe, '
        'which tools they call, and where their decisions take them.</p></div>'
        f'<div>{graphic}</div></section>'
    )
    left, right = st.columns([1, 4], gap="medium")
    with left:
        if st.button("Start Experiment", type="primary", icon=":material/arrow_forward:"):
            st.switch_page(arena_page)
    repository = publish_link("ARENA_REPOSITORY_URL")
    if repository:
        right.link_button("Explore the GitHub repository ↗", repository)
    st.header("From prompts to actions")
    st.write(
        "An agent uses a model to choose actions, reads the results and decides what to do next. "
        "Agent Arena makes that loop visible. It was built as an independent educational project by a Republic "
        "Polytechnic Applied AI & Analytics student applying lessons from NVIDIA’s "
        "Building LLM Applications With Prompt Engineering course."
    )
    items = (
        ("Watch a mission", "Run a key-free demo and inspect where each route policy spends its energy."),
        ("Change the instructions", "Use the lab to change one prompt while keeping the map, model and tools fixed."),
        ("Measure what happened", "Compare success, energy, invalid actions and tool use, then export the traces."),
    )
    for column, item in zip(st.columns(3), items):
        with column:
            card(*item)
    st.header("Why it matters")
    st.write("The same observe, act and check pattern appears in inventory retrieval, logistics, support workflows "
             "and other tasks where an agent acts through constrained tools.")


def how_page() -> None:
    st.title("How It Works")
    st.write("Follow one turn from a system prompt to a recorded tool result.")
    st.graphviz_chart(
        """digraph {
          graph [bgcolor="transparent", rankdir="LR", pad=".25", nodesep=".35"]
          node [shape="box", style="rounded,filled", color="#365267", fillcolor="#172a36", fontcolor="#edf4fb"]
          edge [color="#76b9ff", fontcolor="#d1dfeb"]
          "Mission prompt" -> "NVIDIA NIM model" -> "LangChain tools" -> "Python rules"
          "Python rules" -> "Recorded result"
          "Recorded result" -> "NVIDIA NIM model" [label="next turn"]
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
    st.subheader("NVIDIA course mapping")
    repository = publish_link("ARENA_REPOSITORY_URL")
    for lesson, feature, path in LESSONS:
        code = f"[{path}]({repository}/blob/main/{path})" if repository else f"`{path}`"
        st.markdown(f"**Lessons {lesson}** · {feature} · {code}")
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
