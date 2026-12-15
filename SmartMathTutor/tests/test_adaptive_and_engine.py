import pytest
from database.database import Database
from engine.adaptive_learning import (MASTERY_THRESHOLD, P_INIT, TopicState, bkt_update, recommend_next,
                                      recommended_start_topic, update_state)
from engine.equation import LinearEquation
from engine.tutor_engine import TutorEngine


# ------------------------------------------------------------ BKT / mastery
def test_bkt_correct_increases_incorrect_decreases():
    assert bkt_update(0.5, True) > 0.5
    assert bkt_update(0.5, False) < bkt_update(0.5, True)


def test_bkt_known_value():
    # posterior = .2*.9 / (.2*.9 + .8*.2) = .5294118 ; + (1-.5294118)*.15 = .6 (approx)
    assert bkt_update(0.2, True) == pytest.approx(0.6, abs=0.001)


def test_bkt_bounds_and_validation():
    p = 0.2
    for _ in range(40):
        p = bkt_update(p, True)
        assert 0 <= p <= 1
    assert p >= MASTERY_THRESHOLD
    with pytest.raises(ValueError):
        bkt_update(1.5, True)


def test_mastery_requires_consistent_success():
    s = TopicState("OneStepAddition")
    for ok in [True, False, True, False]:
        update_state(s, ok)
    assert not s.mastered
    for _ in range(8):
        update_state(s, True)
    assert s.mastered


# ------------------------------------------------------------ difficulty rules
def test_promotion_after_three_correct():
    s = TopicState("OneStepAddition")
    for _ in range(3):
        _, reasons = update_state(s, True)
    assert s.difficulty == 2 and any("A1" in r for r in reasons)


def test_demotion_after_two_incorrect():
    s = TopicState("OneStepAddition", difficulty=3)
    update_state(s, False)
    _, reasons = update_state(s, False)
    assert s.difficulty == 2 and any("A2" in r for r in reasons)


def test_difficulty_bounds():
    s = TopicState("x", difficulty=1)
    for _ in range(5):
        update_state(s, False)
    assert s.difficulty == 1
    s = TopicState("x", difficulty=3)
    for _ in range(10):
        update_state(s, True)
    assert s.difficulty == 3


def test_accuracy_calculation():
    s = TopicState("x")
    for ok in [True, True, False, True]:
        update_state(s, ok)
    assert s.accuracy == 75.0


# ------------------------------------------------------------ recommendations
def test_misconception_drives_remediation(onto):
    rec = recommend_next("OneStepAddition", {}, onto, "NegativeSignFlip")
    assert rec.force_negative and rec.difficulty >= 2 and rec.topic == "OneStepAddition"
    assert any("A4" in r for r in rec.reasons)


def test_order_error_routes_to_two_step_topic(onto):
    rec = recommend_next("OneStepAddition", {}, onto, "ReversedSolvingOrder")
    assert rec.topic.startswith("TwoStep")


def test_advance_when_mastered_at_top_level(onto):
    states = {"OneStepAddition": TopicState("OneStepAddition", p_mastery=0.95, difficulty=3)}
    rec = recommend_next("OneStepAddition", states, onto)
    assert rec.topic == "OneStepSubtraction" and any("A5" in r for r in rec.reasons)


def test_stay_when_not_mastered(onto):
    rec = recommend_next("OneStepAddition", {"OneStepAddition": TopicState("OneStepAddition", difficulty=2)}, onto)
    assert rec.topic == "OneStepAddition" and rec.difficulty == 2


def test_start_topic_respects_prerequisites(onto):
    assert recommended_start_topic({}, onto)[0] == "OneStepAddition"
    states = {"OneStepAddition": TopicState("OneStepAddition", p_mastery=0.9)}
    assert recommended_start_topic(states, onto)[0] == "OneStepSubtraction"


# ------------------------------------------------------------ engine integration
def test_correct_flow_updates_everything(engine, db, learner):
    eq = LinearEquation("mul_add", 3, 5, 20, "TwoStepMultiplyAdd")
    r = engine.submit(learner, eq, "5")
    assert r.feedback.correct and r.state.p_mastery > P_INIT
    assert db.summary(learner)["attempts"] == 1 and db.load_states(learner)["TwoStepMultiplyAdd"].correct == 1


def test_incorrect_flow_uses_ontology(engine, learner, onto):
    eq = LinearEquation("mul_add", 3, 5, 20, "TwoStepMultiplyAdd")
    r = engine.submit(learner, eq, "15")
    assert r.diagnosis.misconception == "IncompleteIsolation"
    assert r.feedback.hint == onto.get_hint("IncompleteIsolation", 1)
    assert r.feedback.explanation == onto.get_misconception("IncompleteIsolation")["explanation"]
    assert any("Ontology" in t for t in r.feedback.trace)


def test_hint_escalates_and_solution_revealed(engine, learner):
    eq = LinearEquation("mul_add", 3, 5, 20, "TwoStepMultiplyAdd")
    r1 = engine.submit(learner, eq, "15", wrong_attempts_so_far=0)
    r2 = engine.submit(learner, eq, "15", wrong_attempts_so_far=1)
    r3 = engine.submit(learner, eq, "15", wrong_attempts_so_far=2)
    assert (r1.feedback.hint_level, r2.feedback.hint_level, r3.feedback.hint_level) == (1, 2, 3)
    assert not r1.feedback.steps and r2.feedback.steps


def test_invalid_input_not_counted(engine, db, learner):
    eq = LinearEquation("add", 1, 7, 12, "OneStepAddition")
    r = engine.submit(learner, eq, "banana")
    assert r.error and r.feedback is None
    assert db.summary(learner)["attempts"] == 0 and db.load_states(learner) == {}


def test_unclassified_answer_gets_topic_hint(engine, learner, onto):
    eq = LinearEquation("add", 1, 7, 12, "OneStepAddition")
    r = engine.submit(learner, eq, "1000")
    assert r.diagnosis.misconception is None and r.feedback.hint == onto.get_hint("OneStepAddition", 1)


def test_negative_number_equation_end_to_end(engine, learner):
    eq = LinearEquation("mul_add", -5, 2, 17, "TwoStepMultiplyAdd")   # x = -3
    assert engine.submit(learner, eq, "-3").feedback.correct
    r = engine.submit(learner, eq, "3")
    assert r.diagnosis.misconception == "NegativeSignFlip" and r.recommendation.force_negative


def test_new_question_matches_topic(engine):
    eq = engine.new_question("OneStepDivision", 2)
    assert eq.form == "div" and eq.level == 2
