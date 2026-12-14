"""Agent Arena's Streamlit entry point."""
from pathlib import Path

import streamlit as st

from views.arena import arena_page
from views.dashboard import dashboard_page
from views.education import applications_page, how_page, overview_page
from views.lab import lab_page
from views.state import initialize, publish_link

st.set_page_config(page_title="Agent Arena", page_icon="◈", layout="wide",
                   initial_sidebar_state="auto")
st.html((Path(__file__).parent / "assets" / "arena.css").read_text(encoding="utf-8"))
initialize()

arena = st.Page(arena_page, title="Agent Arena", icon=":material/grid_view:", url_path="arena")
overview = st.Page(lambda: overview_page(arena), title="Overview", icon=":material/home:", default=True)
lab = st.Page(lambda: lab_page(arena), title="Prompt Engineering Lab", icon=":material/science:", url_path="lab")
dashboard = st.Page(dashboard_page, title="Evaluation Dashboard", icon=":material/monitoring:", url_path="evaluation")
how = st.Page(how_page, title="How It Works", icon=":material/account_tree:", url_path="how-it-works")
applications = st.Page(applications_page, title="Real-World Applications", icon=":material/public:",
                       url_path="applications")

with st.sidebar:
    st.markdown("### ◈ Agent Arena")
    st.caption("Interactive Agentic AI Playground")

page = st.navigation([overview, arena, lab, dashboard, how, applications])
if page.url_path != arena.url_path:
    st.session_state.automatic = False

with st.sidebar:
    st.divider()
    with st.expander("Live inference settings"):
        st.text_input("NVIDIA API key for this session", type="password", key="visitor_nim_key",
                      max_chars=512, help="Optional. Required to use your own NVIDIA NIM account.")
        st.caption("Demo mode needs no key. The key stays in this session and is omitted from exports.")
    repository = publish_link("ARENA_REPOSITORY_URL")
    if repository:
        st.link_button("View on GitHub ↗", repository, width="stretch")
    st.caption("Independent educational project")

page.run()
