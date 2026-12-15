"""Builds learner-facing feedback from a diagnosis plus ontology knowledge."""
from __future__ import annotations

from dataclasses import dataclass, field

from engine.equation import LinearEquation
from engine.misconception_detector import Diagnosis
from utils.math_parser import format_number

def _article(word: str) -> str:
    return "an" if word[:1].lower() in "aeiou" else "a"


SHOW_SOLUTION_AFTER = 2  # wrong attempts on the same question


@dataclass
class Feedback:
    correct: bool
    headline: str
    misconception_label: str | None = None
    misconception_category: str | None = None
    explanation: str = ""
    hint: str = ""
    hint_level: int = 0
    steps: list[str] = field(default_factory=list)
    trace: list[str] = field(default_factory=list)


def build_feedback(eq: LinearEquation, diag: Diagnosis, wrong_attempts: int, ontology) -> Feedback:
    if diag.is_correct:
        return Feedback(True, f"Correct! x = {format_number(diag.correct_answer)}.",
                        steps=eq.steps(), trace=diag.rule_trace)
    level = min(3, max(1, wrong_attempts))
    if diag.misconception:
        m = ontology.get_misconception(diag.misconception)
        fb = Feedback(False, f"Not quite - your answer {format_number(diag.student_answer)} "
                             f"suggests {_article(m['label'])} {m['label'].lower()}.",
                      misconception_label=m["label"], misconception_category=m["category"],
                      explanation=m["explanation"],
                      hint=ontology.get_hint(diag.misconception, level), hint_level=level,
                      trace=diag.rule_trace + [f"Ontology: retrieved {m['id']} explanation and "
                                               f"hint level {level} via recommendsHint"])
    else:
        topic = ontology.get_topic(eq.topic)
        fb = Feedback(False, f"Not quite - {format_number(diag.student_answer)} does not "
                             f"satisfy the equation.",
                      explanation=topic["explanation"],
                      hint=ontology.get_hint(eq.topic, level), hint_level=level,
                      trace=diag.rule_trace + [f"Ontology: retrieved topic hint level {level} for {eq.topic}"])
    if wrong_attempts >= SHOW_SOLUTION_AFTER:
        fb.steps = eq.steps()
        fb.trace.append(f"F1: {wrong_attempts} wrong attempts -> worked solution revealed")
    return fb
