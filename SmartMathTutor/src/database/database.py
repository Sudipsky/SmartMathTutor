"""SQLite persistence for learners, attempts and per-topic mastery.

Only a self-chosen display name (pseudonym) is stored - no e-mail, age or
other personal data - in line with UK GDPR data-minimisation (Art. 5(1)(c)).
All SQL uses parameter binding to prevent injection.
"""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from engine.adaptive_learning import TopicState

DEFAULT_DB = Path(__file__).resolve().parents[2] / "data" / "smartmath.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS learners (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    learner_id INTEGER NOT NULL REFERENCES learners(id) ON DELETE CASCADE,
    topic TEXT NOT NULL,
    difficulty INTEGER NOT NULL CHECK (difficulty BETWEEN 1 AND 3),
    equation TEXT NOT NULL,
    correct_answer TEXT NOT NULL,
    student_answer TEXT NOT NULL,
    is_correct INTEGER NOT NULL,
    misconception TEXT,
    hints_used INTEGER NOT NULL DEFAULT 0,
    p_mastery_after REAL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS mastery (
    learner_id INTEGER NOT NULL REFERENCES learners(id) ON DELETE CASCADE,
    topic TEXT NOT NULL,
    p_mastery REAL NOT NULL,
    difficulty INTEGER NOT NULL,
    attempts INTEGER NOT NULL,
    correct INTEGER NOT NULL,
    streak_correct INTEGER NOT NULL,
    streak_wrong INTEGER NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (learner_id, topic)
);
CREATE INDEX IF NOT EXISTS idx_attempts_learner ON attempts(learner_id);
"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Database:
    def __init__(self, path: Path | str = DEFAULT_DB):
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._mem = sqlite3.connect(":memory:", check_same_thread=False) if self.path == ":memory:" else None
        with self.connect() as con:
            con.executescript(SCHEMA)

    @contextmanager
    def connect(self):
        con = self._mem or sqlite3.connect(self.path)
        con.execute("PRAGMA foreign_keys = ON")
        try:
            yield con
            con.commit()
        except Exception:
            con.rollback()
            raise
        finally:
            if self._mem is None:
                con.close()

    # learners -------------------------------------------------------------
    def get_or_create_learner(self, name: str) -> int:
        name = (name or "").strip()
        if not name or len(name) > 40:
            raise ValueError("Display name must be 1-40 characters.")
        with self.connect() as con:
            row = con.execute("SELECT id FROM learners WHERE name = ?", (name,)).fetchone()
            if row:
                return row[0]
            cur = con.execute("INSERT INTO learners(name, created_at) VALUES (?, ?)", (name, _now()))
            return cur.lastrowid

    def delete_learner(self, learner_id: int) -> None:
        """Right to erasure: removes the learner and all associated records."""
        with self.connect() as con:
            con.execute("DELETE FROM attempts WHERE learner_id = ?", (learner_id,))
            con.execute("DELETE FROM mastery WHERE learner_id = ?", (learner_id,))
            con.execute("DELETE FROM learners WHERE id = ?", (learner_id,))

    # attempts -------------------------------------------------------------
    def record_attempt(self, learner_id: int, topic: str, difficulty: int, equation: str,
                       correct_answer: str, student_answer: str, is_correct: bool,
                       misconception: str | None, hints_used: int, p_mastery_after: float) -> int:
        with self.connect() as con:
            cur = con.execute(
                "INSERT INTO attempts(learner_id, topic, difficulty, equation, correct_answer, "
                "student_answer, is_correct, misconception, hints_used, p_mastery_after, created_at) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (learner_id, topic, difficulty, equation, correct_answer, student_answer,
                 int(is_correct), misconception, hints_used, p_mastery_after, _now()))
            return cur.lastrowid

    def attempts_df(self, learner_id: int) -> pd.DataFrame:
        with self.connect() as con:
            return pd.read_sql_query(
                "SELECT * FROM attempts WHERE learner_id = ? ORDER BY id", con, params=(learner_id,))

    # mastery --------------------------------------------------------------
    def save_state(self, learner_id: int, s: TopicState) -> None:
        with self.connect() as con:
            con.execute(
                "INSERT INTO mastery VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT(learner_id, topic) DO UPDATE SET "
                "p_mastery=excluded.p_mastery, difficulty=excluded.difficulty, attempts=excluded.attempts, "
                "correct=excluded.correct, streak_correct=excluded.streak_correct, "
                "streak_wrong=excluded.streak_wrong, updated_at=excluded.updated_at",
                (learner_id, s.topic, s.p_mastery, s.difficulty, s.attempts, s.correct,
                 s.streak_correct, s.streak_wrong, _now()))

    def load_states(self, learner_id: int) -> dict[str, TopicState]:
        with self.connect() as con:
            rows = con.execute(
                "SELECT topic, p_mastery, difficulty, attempts, correct, streak_correct, streak_wrong "
                "FROM mastery WHERE learner_id = ?", (learner_id,)).fetchall()
        return {r[0]: TopicState(*r) for r in rows}

    def summary(self, learner_id: int) -> dict:
        df = self.attempts_df(learner_id)
        if df.empty:
            return {"attempts": 0, "accuracy": 0.0, "misconceptions": 0, "hints": 0}
        return {"attempts": int(len(df)), "accuracy": float(round(100 * df.is_correct.mean(), 1)),
                "misconceptions": int(df.misconception.notna().sum()),
                "hints": int(df.hints_used.sum())}
