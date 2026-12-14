from pathlib import Path

from streamlit.testing.v1 import AppTest

from evaluation.experiment import Experiment, PairConfig

APP = Path(__file__).resolve().parents[1] / "app.py"


def test_difficulty_labels_preserve_old_match_budgets():
    assert PairConfig().difficulty == "Normal"
    for old, new, energy, actions in (("Survey", "Easy", 44, 52), ("Standard", "Normal", 35, 44),
                                     ("Critical", "Hard", 29, 36)):
        pair = Experiment(PairConfig(difficulty=old))
        assert pair.result()["difficulty"] == new
        for run in pair.runs:
            assert (run.mission.difficulty.energy, run.mission.difficulty.actions) == (energy, actions)


def test_streamlit_reruns_keep_a_single_session_and_a_separate_visitor_starts_clean():
    first = AppTest.from_file(APP, default_timeout=10).run()
    assert not first.exception
    assert any("Agent Arena" in item.value for item in first.markdown)
    assert first.session_state["pair"] is None
    first.session_state["custom_alpha"] = "Keep a record of walls."
    first.run()
    assert not first.exception
    assert first.session_state["custom_alpha"] == "Keep a record of walls."
    second = AppTest.from_file(APP, default_timeout=10).run()
    assert not second.exception
    assert second.session_state["custom_alpha"] == ""
    assert second.session_state["history"] == []


def test_replay_frames_are_immutable_and_an_interruption_does_not_double_count():
    pair = Experiment(PairConfig(profiles=("Custom", "Custom")))
    pair.step()
    initial = pair.frames[0]
    first = pair.frames[1]
    pair.step()
    assert pair.frames[0] == initial
    assert first[0].event_count == 1
    assert pair.frames[-1][0].event_count == 2
    pair.stop()
    assert pair.finished and pair.closed
    final_frame_count = len(pair.frames)
    pair.stop()
    pair.step()
    assert len(pair.frames) == final_frame_count
    assert all(row["outcome"] == "interrupted" for row in pair.result()["agents"])


def test_demo_trace_exports_english_route_explanations():
    pair = Experiment(PairConfig())
    pair.step()
    pair.step()
    alpha, beta = pair.result(traces=True)["agents"]
    assert "fewest actions" in alpha["trace"][1]["explanation"]["text"]
    assert "least energy" in beta["trace"][1]["explanation"]["text"]
    assert beta["trace"][1]["explanation"]["source"] == "Demo policy"


def test_practice_starts_on_first_turn_and_reduced_motion_survives_navigation():
    app = AppTest.from_file(APP, default_timeout=15).run()
    app.toggle(key="motion_toggle").set_value(True).run()
    next(button for button in app.button if button.label == "Enter Arena").click().run()
    assert not app.exception
    assert app.session_state["reduce_motion"]
    next(button for button in app.button if button.label == "Start match").click().run()
    assert not app.exception
    pair = app.session_state["pair"]
    assert len(pair.frames) == 2
    assert all(frame.event_count == 1 for frame in pair.frames[1])
    assert not any(run.model_calls for run in pair.runs)
    app.button(key="guide-button").click().run()
    assert not app.exception
    assert not app.session_state["automatic"]
    assert app.session_state["guide_count"] == 1
    assert len(app.session_state["pair"].frames) == 2


def test_guide_launch_from_home_never_creates_a_match_or_resubmits_a_visitor_key():
    app = AppTest.from_file(APP, default_timeout=15).run()
    app.session_state["visitor_nim_key"] = "placeholder-for-test"
    app.button(key="home-guide").click().run()
    assert not app.exception
    assert app.session_state["guide_count"] == 1
    assert app.session_state["pair"] is None
    assert not app.session_state["offer_guide"]
    assert not app.text_input
    assert "placeholder-for-test" not in str(app.get("html"))
