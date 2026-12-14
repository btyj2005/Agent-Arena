"""Agent Arena's Streamlit entry point."""
from pathlib import Path

import streamlit as st

from evaluation.experiment import LIVE
from views.arena import arena_page
from views.dashboard import dashboard_page
from views.education import applications_page, how_page, overview_page
from views.lab import lab_page
from views.state import archive, connect_visitor, hosted, initialize, publish_link, save_setting
from views.tour import request_tour

st.set_page_config(page_title="Agent Arena", page_icon="⚡", layout="wide")
initialize()
assets = Path(__file__).parent / "assets"
styles = "\n".join((assets / name).read_text(encoding="utf-8") for name in ("arena.css", "tour.css"))
if st.session_state.reduce_motion:
    styles = styles.replace("@media(prefers-reduced-motion:reduce)", "@media all")
st.html(f"<style>{styles}</style>")

dashboard = st.Page(dashboard_page, title="Evaluation Dashboard", url_path="evaluation")
arena = st.Page(lambda: arena_page(dashboard), title="Agent Arena", url_path="arena")
how = st.Page(how_page, title="How It Works", url_path="how-it-works")
overview = st.Page(lambda: overview_page(arena), title="Overview", default=True)
lab = st.Page(lambda: lab_page(arena), title="Prompt Engineering Lab", url_path="lab")
applications = st.Page(applications_page, title="Real-World Applications", url_path="applications")
page = st.navigation([overview, arena, lab, dashboard, how, applications], position="hidden")
if page.url_path != arena.url_path:
    st.session_state.automatic = False
if page.url_path != overview.url_path:
    st.session_state.offer_guide = False

with st.container(key="arena-nav", horizontal=True, vertical_alignment="center", gap="small"):
    st.markdown("**Agent Arena**")
    for target, label, icon in (
        (overview, "Home", "home"),
        (arena, "Arena", "sports_esports"),
        (lab, "Prompt Lab", "science"),
        (dashboard, "Results", "bar_chart"),
    ):
        st.page_link(target, label=label, icon=f":material/{icon}:")
    # A page-specific popover closes when its destination opens.
    with st.popover("Learn", icon=":material/school:", type="tertiary", key=f"learn-menu-{page.url_path}"):
        if page.url_path != arena.url_path:
            if st.button("How to play", icon=":material/sports_esports:", key="learn-guide", width="stretch"):
                request_tour()
                st.switch_page(arena)
        st.page_link(how, icon=":material/account_tree:", width="stretch")
        st.page_link(applications, icon=":material/public:", width="stretch")
        repository = publish_link("ARENA_REPOSITORY_URL")
        if repository:
            st.link_button("GitHub repository", repository, icon=":material/code:", width="stretch")
    with st.popover("Settings", icon=":material/tune:", key="key-menu"):
        st.toggle("Reduce motion", key="motion_toggle", value=st.session_state.reduce_motion,
                  on_change=save_setting, args=("reduce_motion", "motion_toggle"),
                  help="Limit animations across all pages. Your device’s reduced motion setting always applies.")
        st.markdown("**Live models**")
        if st.session_state.visitor_nim_key:
            st.caption("NVIDIA key added for this session.")
            if st.button("Disconnect", icon=":material/link_off:"):
                current = st.session_state.pair
                if current and not current.finished and current.config.mode == LIVE:
                    st.session_state.automatic = False
                    current.stop()
                    archive(current)
                st.session_state.visitor_nim_key = ""
                st.rerun()
        elif hosted():
            st.caption("Live play is included. If the shared allowance runs out, Practice stays available.")
        else:
            st.caption("Use your own NVIDIA Build key for live matches and reports. Practice is free to try without one.")
            with st.form("connect-nvidia", clear_on_submit=True, border=False):
                st.text_input("Your NVIDIA key", type="password", key="visitor_key_input", max_chars=512)
                st.form_submit_button("Use for this session", on_click=connect_visitor, width="stretch")
            st.link_button("Get a key on NVIDIA Build", "https://build.nvidia.com/", icon=":material/open_in_new:")

with st.container(key=f"view-{page.url_path or 'home'}"):
    page.run()
