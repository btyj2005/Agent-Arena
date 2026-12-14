"""Offline tests of the shared, server-side live allowance."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from agents.nvidia import MINIMAX, ModelConfig
from agents.quota import SharedBudget, SharedLimitReached
from views import state


def test_shared_budget_is_atomic_and_reopens_rolling_windows():
    now = [0]
    quota = SharedBudget(clock=lambda: now[0], per_minute=10, per_day=12, per_session_hour=2)

    def start(session):
        try:
            quota.reserve(session, 2)
            return session
        except SharedLimitReached:
            return None

    with ThreadPoolExecutor(max_workers=8) as pool:
        admitted = [s for s in pool.map(start, map(str, range(20))) if s is not None]
    assert len(admitted) == 5
    now[0] = 60
    assert start(admitted[0]) is None
    assert start("new") == "new"
    now[0] = 3600
    assert start("new") is None
    now[0] = 86400
    assert start("new") == "new"


def test_hosted_key_is_not_a_widget_and_demo_works_when_allowance_is_empty(monkeypatch):
    secret = "placeholder-hosted-credential"
    monkeypatch.setenv("ARENA_HOSTED_KEY", secret)
    monkeypatch.setattr(state, "_shared_budget", SharedBudget(per_day=0))
    app = AppTest.from_file(Path(__file__).resolve().parents[1] / "app.py", default_timeout=15).run()
    assert not app.text_input
    assert secret not in str(app.get("html")) + str(app.caption)
    next(b for b in app.button if b.label == "Set up live duel").click().run()
    app.button(key="start-match").click().run()
    assert not app.exception
    assert app.session_state["pair"] is None
    assert any(state.SHARED_NOTICE in item.value for item in app.warning)
    assert app.session_state["visitor_nim_key"] == ""
    app.segmented_control[0].set_value("Practice").run()
    app.button(key="start-match").click().run()
    assert not app.exception and len(app.session_state["pair"].frames) == 2


def test_hosted_allowlist_and_reports_share_same_quota(monkeypatch):
    class Session(dict):
        __getattr__ = dict.__getitem__
        __setattr__ = dict.__setitem__

    monkeypatch.setattr(state.st, "session_state", Session())
    monkeypatch.setattr(state, "_shared_budget", SharedBudget(per_day=3))
    monkeypatch.setenv("ARENA_HOSTED_KEY", "test-host")
    with pytest.raises(ValueError):
        state.live_access(ModelConfig(endpoint="https://example.org/v1"))
    with pytest.raises(ValueError):
        state.live_access(ModelConfig(model="other/model"))
    key, next_request = state.live_access(ModelConfig(), ModelConfig(model=MINIMAX))
    assert key == "test-host"
    state.live_access(ModelConfig())  # A report
    with pytest.raises(SharedLimitReached):
        next_request()
    state.st.session_state.visitor_nim_key = "test-personal"
    assert state.live_access(ModelConfig()) == ("test-personal", None)
