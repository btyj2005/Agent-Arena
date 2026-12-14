"""Session-only state and verified deployment links supplied by the operator."""
import os
from urllib.parse import urlsplit

import streamlit as st

from evaluation.experiment import Experiment

DEFAULTS = {"layout": "Crosswind", "difficulty": "Standard", "seed": 42, "alpha": "Basic", "beta": "Engineered"}
REPOSITORY_URL = "https://github.com/btyj2005/Agent-Arena"


def publish_link(name: str) -> str | None:
    value = os.getenv(name)
    if not value:
        try:
            value = st.secrets.get(name)
        except FileNotFoundError:
            pass
    if not value and name == "ARENA_REPOSITORY_URL":
        value = REPOSITORY_URL
    if isinstance(value, str):
        try:
            parsed = urlsplit(value)
            if parsed.scheme == "https" and parsed.hostname and not parsed.username:
                return value.rstrip("/")
        except ValueError:
            pass
    return None


def initialize() -> None:
    for name, value in {
        "defaults": DEFAULTS.copy(), "history": [], "pair": None,
        "automatic": False, "due": 0.0, "replay": False,
        "custom_alpha": "", "custom_beta": "",
        "reduce_motion": False, "visitor_nim_key": "",
    }.items():
        if name not in st.session_state:
            st.session_state[name] = value


def save_setting(name: str, widget_key: str) -> None:
    # Widget values can be discarded on st.switch_page. Keep a session-only copy.
    st.session_state[name] = st.session_state[widget_key]


def connect_visitor() -> None:
    # Do not use stored credentials as widget defaults. The form clears on submission.
    st.session_state.visitor_nim_key = st.session_state.visitor_key_input.strip()


def archive(pair: Experiment) -> None:
    if pair.finished and not pair.saved:
        st.session_state.history = [pair.result(traces=True), *st.session_state.history][:24]
        pair.saved = True


def api_key() -> str:
    # Public visitors supply their own key. Operator credentials are opt-in for local use.
    if st.session_state.get("visitor_nim_key"):
        return st.session_state.visitor_nim_key.strip()
    if os.getenv("ARENA_ALLOW_SERVER_KEY") == "1":
        if os.getenv("NVIDIA_API_KEY"):
            return os.environ["NVIDIA_API_KEY"]
        try:
            return st.secrets.get("NVIDIA_API_KEY", "")
        except FileNotFoundError:
            pass
    return ""
