"""SmartMath Tutor - Streamlit front end.  Run:  streamlit run src/app.py"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd
import plotly.express as px
import streamlit as st

from components.ui import badge, callout, equation_card, inject_css
from database.database import DEFAULT_DB, Database
from engine.adaptive_learning import TopicState, recommended_start_topic
from engine.equation import LinearEquation, generate_equation
from engine.tutor_engine import TutorEngine
from ontology.ontology_loader import OntologyLoadError, cached_service

st.set_page_config(page_title="SmartMath Tutor", page_icon="🧮", layout="wide")
inject_css()

PAGES = ["Home", "Dashboard", "Learning Modules", "Practice", "Progress & Analytics",
         "Ontology Explorer", "About & Ethics"]


@st.cache_resource
def get_services():
    onto = cached_service()
    db = Database(os.environ.get("SMARTMATH_DB", DEFAULT_DB))
    return onto, db, TutorEngine(onto, db)


try:
    ONTO, DB, ENGINE = get_services()
except OntologyLoadError as exc:
    st.error(f"The ontology could not be loaded: {exc}")
    st.stop()

# ---------------------------------------------------------------- sidebar
qp = st.query_params
st.sidebar.title("🧮 SmartMath Tutor")
name = st.sidebar.text_input("Your display name (pseudonym)", value=qp.get("learner", "Student"),
                             max_chars=40, help="Use a nickname, not your real name.")
try:
    learner_id = DB.get_or_create_learner(name)
except ValueError as exc:
    st.sidebar.error(str(exc))
    st.stop()
default_page = qp.get("page", "Home")
page = st.sidebar.radio("Navigate", PAGES, index=PAGES.index(default_page) if default_page in PAGES else 0)
st.sidebar.caption("Rule-based, ontology-driven tutor. No generative AI or external services.")

states = DB.load_states(learner_id)
topics = ONTO.get_topics()
topic_labels = {t["id"]: t["label"] for t in topics}


def mastery_df() -> pd.DataFrame:
    rows = []
    for t in topics:
        s = states.get(t["id"]) or TopicState(t["id"])
        rows.append({"Topic": t["label"], "id": t["id"], "Mastery": round(s.p_mastery * 100, 1),
                     "Level": s.difficulty, "Attempts": s.attempts, "Accuracy %": s.accuracy,
                     "Status": "Mastered" if s.mastered else ("Started" if s.attempts else "Not started")})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- pages
def page_home():
    st.title("SmartMath Tutor")
    st.subheader("An ontology-based Intelligent Tutoring System for linear equations")
    c1, c2 = st.columns([3, 2])
    with c1:
        st.markdown(
            "Learn to solve **one-step** and **two-step** linear equations with step-by-step "
            "explanations, personalised hints and automatic detection of common misconceptions.")
        st.markdown("**How the tutor thinks**")
        st.markdown(
            "- Every answer is checked with exact arithmetic (no `eval`).\n"
            "- A library of *bug rules* diagnoses misconceptions such as sign errors.\n"
            "- Hints, explanations and practice targets are retrieved from an **OWL ontology**.\n"
            "- Bayesian Knowledge Tracing and transparent rules adapt difficulty.\n"
            "- Every recommendation can be inspected under **Why this feedback?**")
        st.info("Use the sidebar to open the **Dashboard**, study a **Learning Module**, or start **Practice**.")
    with c2:
        st.markdown("<div class='sm-card'><b>Ontology in use</b>", unsafe_allow_html=True)
        stt = ONTO.stats()
        st.metric("Classes", stt["classes"])
        st.metric("Properties", stt["object_properties"] + stt["data_properties"])
        st.metric("Individuals", stt["individuals"])
        st.markdown("</div>", unsafe_allow_html=True)
    st.caption("Rule-based symbolic reasoning is used throughout; this system is not machine learning "
               "and is not generative AI.")


def page_dashboard():
    st.title(f"Student dashboard - {name}")
    summ = DB.summary(learner_id)
    m = st.columns(4)
    m[0].metric("Questions attempted", summ["attempts"])
    m[1].metric("Overall accuracy", f"{summ['accuracy']}%")
    m[2].metric("Misconceptions detected", summ["misconceptions"])
    m[3].metric("Topics mastered", sum(1 for s in states.values() if s.mastered))
    rec, why = recommended_start_topic(states, ONTO)
    callout("hint", f"<b>Recommended next module:</b> {topic_labels[rec]}<br><small>{why}</small>")
    df = mastery_df()
    fig = px.bar(df, x="Topic", y="Mastery", color="Status", range_y=[0, 100],
                 title="Estimated mastery by topic (BKT, %)",
                 color_discrete_map={"Mastered": "#16a34a", "Started": "#2563eb", "Not started": "#9ca3af"})
    fig.add_hline(y=85, line_dash="dash", annotation_text="mastery threshold (85%)")
    st.plotly_chart(fig, width="stretch")
    st.dataframe(df.drop(columns=["id"]), hide_index=True, width="stretch")


def page_modules():
    st.title("Learning modules")
    tid = st.selectbox("Choose a module", [t["id"] for t in topics], format_func=lambda i: topic_labels[i])
    t = ONTO.get_topic(tid)
    st.markdown(badge(t["kind"].replace("Equation", " equation")) +
                badge("Operations: " + ", ".join(t["operations"])) , unsafe_allow_html=True)
    st.markdown(f"**Pattern:** `{t['pattern']}`")
    st.markdown("#### Concept explanation (retrieved from the ontology)")
    st.write(t["explanation"])
    st.markdown("#### Concepts covered")
    st.write(", ".join(t["concept_labels"]))
    st.markdown("#### Worked example")
    ex = generate_equation(tid, 1, rng=__import__("random").Random(len(tid)))
    equation_card(ex.text())
    for s in ex.steps():
        st.markdown(f"- {s}")
    st.markdown("#### Common misconceptions for this topic")
    for mid in t["misconceptions"]:
        mc = ONTO.get_misconception(mid)
        with st.expander(f"{mc['label']} - {mc['description']}"):
            st.write(mc["explanation"])
    if st.button("Practise this module", type="primary"):
        st.session_state.update(practice_topic=tid, eq=None)
        st.query_params["page"] = "Practice"
        st.rerun()


def _start_question(topic, level, force_negative=False):
    st.session_state.eq = ENGINE.new_question(topic, level, force_negative)
    st.session_state.wrong = 0
    st.session_state.hints = 0
    st.session_state.result = None
    st.session_state.shown_hint = None


def page_practice():
    st.title("Practice")
    rec_topic, _ = recommended_start_topic(states, ONTO)
    ids = [t["id"] for t in topics]
    cur = st.session_state.get("practice_topic", rec_topic)
    topic = st.selectbox("Topic", ids, index=ids.index(cur), format_func=lambda i: topic_labels[i])
    if topic != st.session_state.get("practice_topic"):
        st.session_state.practice_topic = topic
        st.session_state.eq = None
    if st.session_state.get("eq") is None:
        lvl = (states.get(topic) or TopicState(topic)).difficulty
        _start_question(topic, lvl)
    eq: LinearEquation = st.session_state.eq
    state = states.get(topic) or TopicState(topic)
    st.caption(f"Difficulty level {eq.level} of 3 - estimated mastery {state.p_mastery*100:.0f}%")
    st.markdown("**Solve for x**")
    equation_card(eq.text())
    result = st.session_state.get("result")
    solved = bool(result and result.feedback and result.feedback.correct)

    with st.form("answer_form", clear_on_submit=True):
        ans = st.text_input("Your answer for x", placeholder="e.g. -4 or 3/2", disabled=solved)
        c1, c2 = st.columns(2)
        submit = c1.form_submit_button("Check answer", type="primary", disabled=solved)
        hint = c2.form_submit_button("Give me a hint", disabled=solved)

    if not solved and st.button("Skip this question"):
        _start_question(topic, state.difficulty)
        st.rerun()
    if hint:
        st.session_state.hints += 1
        st.session_state.shown_hint = ENGINE.hint_for(eq, st.session_state.hints)
    if st.session_state.get("shown_hint") and not solved:
        callout("hint", f"💡 <b>Hint {min(st.session_state.hints, 2)}:</b> {st.session_state.shown_hint}")
    if submit:
        res = ENGINE.submit(learner_id, eq, ans, st.session_state.wrong, st.session_state.hints)
        if res.error:
            st.warning(res.error)
        else:
            st.session_state.result = res
            if not res.feedback.correct:
                st.session_state.wrong += 1
            states[topic] = res.state
            result = res
            solved = res.feedback.correct
    if result and result.feedback:
        fb = result.feedback
        if fb.correct:
            callout("good", f"✅ <b>{fb.headline}</b>")
        else:
            callout("bad", f"❌ <b>{fb.headline}</b>")
            if fb.misconception_label:
                st.markdown(badge("Misconception: " + fb.misconception_label) +
                            badge(fb.misconception_category), unsafe_allow_html=True)
            st.markdown(f"**Explanation (from ontology):** {fb.explanation}")
            callout("hint", f"💡 <b>Personalised hint (level {fb.hint_level}):</b> {fb.hint}")
        if fb.steps:
            with st.expander("Step-by-step solution", expanded=fb.correct):
                for s in fb.steps:
                    st.markdown(f"- {s}")
        with st.expander("Why this feedback? (explainable reasoning trace)"):
            st.markdown("**Diagnosis rules fired**")
            for line in fb.trace:
                st.markdown(f"- {line}")
            st.markdown("**Adaptive learning decisions**")
            for line in result.adaptation_reasons:
                st.markdown(f"- {line}")
        rec = result.recommendation
        if st.button("Next question ➜", type="primary" if fb.correct else "secondary"):
            st.session_state.practice_topic = rec.topic
            _start_question(rec.topic, rec.difficulty, rec.force_negative)
            st.rerun()


def page_progress():
    st.title("Progress and learning analytics")
    df = DB.attempts_df(learner_id)
    if df.empty:
        st.info("No attempts yet. Complete a few practice questions to see your analytics.")
        return
    df["attempt_no"] = range(1, len(df) + 1)
    df["rolling_accuracy"] = df.is_correct.rolling(5, min_periods=1).mean() * 100
    c1, c2 = st.columns(2)
    c1.plotly_chart(px.line(df, x="attempt_no", y="p_mastery_after", color="topic", markers=True,
                            title="Mastery trajectory (BKT)", range_y=[0, 1]), width="stretch")
    c2.plotly_chart(px.line(df, x="attempt_no", y="rolling_accuracy", markers=True,
                            title="Rolling accuracy (last 5 attempts, %)", range_y=[0, 100]),
                    width="stretch")
    mis = df.dropna(subset=["misconception"]).misconception.value_counts().reset_index()
    mis.columns = ["Misconception", "Count"]
    if not mis.empty:
        st.plotly_chart(px.bar(mis, x="Misconception", y="Count", title="Misconceptions detected"),
                        width="stretch")
    st.markdown("#### Learning history")
    hist = df[["created_at", "topic", "difficulty", "equation", "student_answer", "correct_answer",
               "is_correct", "misconception", "hints_used"]].iloc[::-1]
    st.dataframe(hist, hide_index=True, width="stretch")
    st.download_button("Download my history (CSV)", hist.to_csv(index=False), "my_history.csv", "text/csv")


def page_ontology():
    st.title("Ontology explorer")
    st.write("The tutor retrieves its pedagogical knowledge from `ontology/smartmath_ontology.owl` "
             "(open it in Protégé to edit it).")
    stt = ONTO.stats()
    cols = st.columns(4)
    for col, (k, v) in zip(cols, stt.items()):
        col.metric(k.replace("_", " ").title(), v)
    st.markdown("#### Class hierarchy (subclass → superclass)")
    st.dataframe(pd.DataFrame(ONTO.class_hierarchy(), columns=["Class", "Subclass of"]),
                 hide_index=True, width="stretch")
    st.markdown("#### Misconceptions and the knowledge attached to them")
    for mc in ONTO.list_misconceptions():
        with st.expander(f"{mc['label']} ({mc['category']})"):
            st.markdown(f"**Detection rule:** {mc['rule']}")
            st.markdown(f"**Requires practice in:** {', '.join(mc['requires_practice_labels'])}")
            for i, h in enumerate(mc["hints"], 1):
                st.markdown(f"- Hint level {i}: {h}")
    st.markdown("#### Logical reasoning (HermiT)")
    if st.button("Run HermiT reasoner"):
        with st.spinner("Running HermiT..."):
            out = ONTO.run_reasoner()
        if not out["ran"]:
            st.warning(out["reason"])
        else:
            st.success(f"Ontology consistent: {out['consistent']}")
            st.dataframe(pd.DataFrame(out["progress_classification"]), hide_index=True)


def page_about():
    st.title("About, ethics and data protection")
    st.markdown("""
**What data is stored?** Only a pseudonymous display name and your attempts, stored in a local SQLite file.
No e-mail, real name, age or location is collected, and nothing leaves your computer.

**What kind of AI is this?** Symbolic, rule-based reasoning over an OWL ontology plus Bayesian Knowledge
Tracing. It is *not* a large language model and cannot hallucinate; the trade-off is that it only
understands the equation types it was designed for.

**Limitations.** Parameters of the mastery model are fixed (not fitted to data); the prototype has
not been evaluated with real learners.
""")
    st.subheader("Delete my data")
    if st.checkbox("I understand this permanently deletes my history"):
        if st.button("Delete my data"):
            DB.delete_learner(learner_id)
            st.success("Your data was deleted. Reload the page to start again.")


{"Home": page_home, "Dashboard": page_dashboard, "Learning Modules": page_modules,
 "Practice": page_practice, "Progress & Analytics": page_progress,
 "Ontology Explorer": page_ontology, "About & Ethics": page_about}[page]()
