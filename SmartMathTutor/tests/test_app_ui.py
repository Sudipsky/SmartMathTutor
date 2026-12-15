"""Streamlit AppTest: runs the real app script headlessly and drives widgets."""
import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "src" / "app.py")
PAGES = ["Home", "Dashboard", "Learning Modules", "Practice", "Progress & Analytics",
         "Ontology Explorer", "About & Ethics"]


@pytest.fixture(autouse=True)
def tmp_db(tmp_path, monkeypatch):
    monkeypatch.setenv("SMARTMATH_DB", str(tmp_path / "ui.db"))
    import streamlit as st
    st.cache_resource.clear()


def run(page, learner="UiTester"):
    at = AppTest.from_file(APP, default_timeout=90)
    at.query_params["page"] = page
    at.query_params["learner"] = learner
    return at.run()


@pytest.mark.parametrize("page", PAGES)
def test_every_page_renders_without_exception(page):
    assert not run(page).exception


def test_practice_correct_and_incorrect_feedback():
    at = run("Practice")
    eq = at.session_state["eq"]
    box = [t for t in at.text_input if t.label == "Your answer for x"][0]
    box.set_value("not-a-number")
    [b for b in at.button if b.label == "Check answer"][0].click().run()
    assert any("not a number" in w.value for w in at.warning)          # invalid input handled
    box = [t for t in at.text_input if t.label == "Your answer for x"][0]
    box.set_value(str(int(eq.solve()) + 1000))
    [b for b in at.button if b.label == "Check answer"][0].click().run()
    assert not at.exception and any("Not quite" in m.value for m in at.markdown)
    box = [t for t in at.text_input if t.label == "Your answer for x"][0]
    box.set_value(str(int(eq.solve())))
    [b for b in at.button if b.label == "Check answer"][0].click().run()
    assert any("Correct!" in m.value for m in at.markdown)


def test_progress_page_shows_history_after_attempts():
    at = run("Practice", "HistoryUser")
    eq = at.session_state["eq"]
    [t for t in at.text_input if t.label == "Your answer for x"][0].set_value(str(int(eq.solve())))
    [b for b in at.button if b.label == "Check answer"][0].click().run()
    at2 = run("Progress & Analytics", "HistoryUser")
    assert not at2.exception and len(at2.dataframe) >= 1


def test_overlong_display_name_handled():
    assert not run("Home", "x" * 60).exception


def test_skip_question_changes_equation_and_records_no_attempt():
    at = run("Practice", "SkipUser")
    before = at.session_state["eq"].text()
    for _ in range(5):                                     # random generation could repeat once; try a few times
        [b for b in at.button if b.label == "Skip this question"][0].click().run()
        if at.session_state["eq"].text() != before:
            break
    assert at.session_state["eq"].text() != before and not at.exception
    assert not run("Progress & Analytics", "SkipUser").dataframe      # no attempt stored
