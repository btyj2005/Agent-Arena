"""Session-only state and verified deployment links supplied by the operator."""
import os
from functools import partial
from urllib.parse import urlsplit
from uuid import uuid4

import streamlit as st

from agents.nvidia import DEFAULT_ENDPOINT, MODEL_NAMES, ModelConfig
from agents.quota import SharedBudget
from evaluation.experiment import Experiment

DEFAULTS = {"layout": "Crosswind", "difficulty": "Normal", "seed": 42, "alpha": "Basic", "beta": "Engineered"}
SHARED_NOTICE = "Live play has reached its shared limit. Try again later, or choose Practice to play now."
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


# Owned by this server process. A widget rerun, new visitor or cache clear
# cannot start a fresh application allowance.
_shared_budget = SharedBudget()


def _host_key() -> str:
    # This deployment secret is never used as a widget value or included in an export.
    key = os.getenv("ARENA_HOSTED_KEY", "")
    if not key:
        try:
            key = st.secrets.get("ARENA_HOSTED_KEY", "")
        except FileNotFoundError:
            pass
    if isinstance(key, str) and key.strip():
        return key.strip()
    if os.getenv("ARENA_ALLOW_SERVER_KEY") == "1":
        if os.getenv("NVIDIA_API_KEY"):
            return os.environ["NVIDIA_API_KEY"]
        try:
            return st.secrets.get("NVIDIA_API_KEY", "")
        except FileNotFoundError:
            pass
    return ""


def hosted() -> bool:
    return bool(_host_key())


def live_available() -> bool:
    return bool(st.session_state.get("visitor_nim_key")) or hosted()


def live_access(*models: ModelConfig):
    """Reserve the first request per model before even constructing a provider client."""
    personal = st.session_state.get("visitor_nim_key", "").strip()
    if personal:
        return personal, None
    key = _host_key()
    if not key:
        return "", None
    if not models or any(m.endpoint.rstrip("/") != DEFAULT_ENDPOINT or m.model not in MODEL_NAMES for m in models):
        raise ValueError("Hosted play requires a supported NVIDIA Build model.")
    if "allowance_id" not in st.session_state:
        st.session_state.allowance_id = uuid4().hex
    reserve = partial(_shared_budget.reserve, st.session_state.allowance_id)
    reserve(len(models))
    return key, reserve
