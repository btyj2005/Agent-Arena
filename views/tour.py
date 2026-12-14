"""Launch a local, client-side guide without advancing either player's mission."""
from pathlib import Path
from typing import Literal

import streamlit as st

from views.art import agent_avatar

ASSETS = Path(__file__).resolve().parents[1] / "assets"
guide = st.components.v2.component("arena_tour", js=(ASSETS / "tour.js").read_text(encoding="utf-8"))


def request_tour() -> None:
    st.session_state.automatic = False
    st.session_state.show_guide = True


def render_tour(stage: Literal["setup", "playing", "results", "replay"]) -> None:
    if not st.session_state.pop("show_guide", False):
        return
    # A fresh component instance allows relaunching a locally dismissed dialog.
    sequence = st.session_state.get("guide_count", 0) + 1
    st.session_state.guide_count = sequence
    guide(data={"stage": stage, "avatars": [agent_avatar(0), agent_avatar(1)]},
          key=f"guide-launch-{sequence}")
