"""Tutor engine: orchestrates ontology, detector, learner model, feedback and storage."""
from __future__ import annotations

from dataclasses import dataclass, field

from database.database import Database
from engine.adaptive_learning import Recommendation, TopicState, recommend_next, update_state
from engine.equation import LinearEquation, generate_equation
from engine.feedback_generator import Feedback, build_feedback
from engine.misconception_detector import Diagnosis, diagnose
from utils.math_parser import AnswerParseError, format_number, parse_answer


@dataclass
class AttemptResult:
    feedback: Feedback | None
    diagnosis: Diagnosis | None
    recommendation: Recommendation | None
    state: TopicState | None
    error: str | None = None
    adaptation_reasons: list[str] = field(default_factory=list)


class TutorEngine:
    def __init__(self, ontology, db: Database, rng=None):
        self.ontology = ontology
        self.db = db
        self.rng = rng

    def new_question(self, topic: str, difficulty: int, force_negative: bool = False) -> LinearEquation:
        return generate_equation(topic, difficulty, force_negative=force_negative, rng=self.rng)

    def hint_for(self, eq: LinearEquation, level: int, misconception: str | None = None) -> str:
        return self.ontology.get_hint(misconception or eq.topic, level)

    def submit(self, learner_id: int, eq: LinearEquation, raw_answer: str,
               wrong_attempts_so_far: int = 0, hints_used: int = 0) -> AttemptResult:
        try:
            value = parse_answer(raw_answer)
        except AnswerParseError as exc:
            # invalid input is not counted as an attempt and does not change mastery
            return AttemptResult(None, None, None, None, error=str(exc))
        diag = diagnose(eq, value)
        wrong = wrong_attempts_so_far + (0 if diag.is_correct else 1)
        fb = build_feedback(eq, diag, wrong, self.ontology)

        states = self.db.load_states(learner_id)
        state = states.get(eq.topic) or TopicState(eq.topic)
        state, reasons = update_state(state, diag.is_correct)
        states[eq.topic] = state
        self.db.save_state(learner_id, state)
        self.db.record_attempt(learner_id, eq.topic, eq.level, eq.text(),
                               format_number(diag.correct_answer), format_number(value),
                               diag.is_correct, diag.misconception, hints_used, state.p_mastery)
        rec = recommend_next(eq.topic, states, self.ontology, diag.misconception)
        return AttemptResult(fb, diag, rec, state, adaptation_reasons=reasons + rec.reasons)

