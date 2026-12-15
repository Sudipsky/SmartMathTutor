import pytest
from database.database import Database
from engine.adaptive_learning import TopicState


def test_learner_unique_and_validated(db):
    a = db.get_or_create_learner("Ann")
    assert db.get_or_create_learner("Ann") == a and db.get_or_create_learner("Bob") != a
    for bad in ["", "   ", "x" * 41]:
        with pytest.raises(ValueError):
            db.get_or_create_learner(bad)


def test_sql_injection_name_is_stored_literally(db):
    evil = "Robert'); DROP TABLE learners;--"
    lid = db.get_or_create_learner(evil[:40])
    assert db.get_or_create_learner(evil[:40]) == lid
    assert db.summary(lid)["attempts"] == 0     # tables still exist


def test_persistence_across_connections(tmp_path):
    path = tmp_path / "t.db"
    d1 = Database(path)
    lid = d1.get_or_create_learner("Cy")
    d1.save_state(lid, TopicState("OneStepAddition", 0.77, 2, 5, 4, 2, 0))
    d1.record_attempt(lid, "OneStepAddition", 2, "x + 1 = 2", "1", "1", True, None, 0, 0.77)
    d2 = Database(path)                               # new object, same file
    s = d2.load_states(lid)["OneStepAddition"]
    assert (s.p_mastery, s.difficulty, s.attempts, s.correct, s.streak_correct) == (0.77, 2, 5, 4, 2)
    assert d2.summary(lid) == {"attempts": 1, "accuracy": 100.0, "misconceptions": 0, "hints": 0}


def test_state_upsert(db, learner):
    db.save_state(learner, TopicState("T", 0.3))
    db.save_state(learner, TopicState("T", 0.6, attempts=2))
    assert db.load_states(learner)["T"].p_mastery == 0.6


def test_summary_with_misconceptions(db, learner):
    db.record_attempt(learner, "T", 1, "e", "1", "2", False, "SignError", 2, 0.2)
    db.record_attempt(learner, "T", 1, "e", "1", "1", True, None, 0, 0.5)
    assert db.summary(learner) == {"attempts": 2, "accuracy": 50.0, "misconceptions": 1, "hints": 2}


def test_invalid_difficulty_rejected(db, learner):
    with pytest.raises(Exception):
        db.record_attempt(learner, "T", 9, "e", "1", "1", True, None, 0, 0.5)


def test_delete_learner_erases_everything(db, learner):
    db.save_state(learner, TopicState("T"))
    db.record_attempt(learner, "T", 1, "e", "1", "1", True, None, 0, 0.5)
    db.delete_learner(learner)
    assert db.attempts_df(learner).empty and db.load_states(learner) == {}
