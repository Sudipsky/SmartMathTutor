"""Explainable rule-based misconception detection (bug-library approach).

For each equation form the detector computes the answer that each known
faulty procedure would produce ("buggy answers"). A learner answer that equals
a buggy answer is diagnosed as that misconception. Rule identifiers are the
names of Misconception individuals in the OWL ontology, so the diagnosis can
be grounded in ontology knowledge (description, explanation, hints, practice).

This is symbolic production-rule reasoning, not machine learning: every
diagnosis can be traced to the exact rule and computation that fired.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction

from engine.equation import LinearEquation
from utils.math_parser import format_number

SIGN = "NegativeSignFlip"
INVERSE = "WrongInverseOperation"
ORDER = "ReversedSolvingOrder"
INCOMPLETE = "IncompleteIsolation"
ARITH = "CalculationSlip"
PRIORITY = [SIGN, INVERSE, ORDER, INCOMPLETE]
ARITHMETIC_TOLERANCE = 2


@dataclass
class Diagnosis:
    is_correct: bool
    correct_answer: Fraction
    student_answer: Fraction
    misconception: str | None = None
    confidence: str = "none"         # high (exact rule match) | medium (heuristic) | none
    rule_trace: list[str] = field(default_factory=list)
    alternatives: list[str] = field(default_factory=list)


def _F(x) -> Fraction:
    return Fraction(x)


def buggy_answers(eq: LinearEquation) -> dict[str, list[tuple[Fraction, str]]]:
    """Return {misconception_id: [(buggy_value, explanation_of_computation), ...]}."""
    a, b, c = _F(eq.a), _F(eq.b), _F(eq.c)
    x = eq.solve()
    rules: dict[str, list[tuple[Fraction, str]]] = {SIGN: [(-x, "negated correct solution")]}
    f = eq.form
    if f == "add":
        rules[INVERSE] = [(c + b, f"added {format_number(b)} instead of subtracting")]
    elif f == "sub":
        rules[INVERSE] = [(c - b, f"subtracted {format_number(b)} instead of adding")]
    elif f == "mul":
        rules[INVERSE] = [(c * a, f"multiplied by {format_number(a)} instead of dividing"),
                          (c - a, f"subtracted the coefficient {format_number(a)}")]
    elif f == "div":
        rules[INVERSE] = [(c / a, f"divided by {format_number(a)} instead of multiplying"),
                          (c - a, f"subtracted the divisor {format_number(a)}")]
    elif f == "mul_add":
        rules[INVERSE] = [((c + b) / a, f"added {format_number(b)} instead of subtracting"),
                          ((c - b) * a, f"multiplied by {format_number(a)} instead of dividing")]
        rules[ORDER] = [(c / a - b, "divided only c by a before removing the constant")]
        rules[INCOMPLETE] = [(c - b, "stopped after removing the constant")]
    elif f == "mul_sub":
        rules[INVERSE] = [((c - b) / a, f"subtracted {format_number(b)} instead of adding"),
                          ((c + b) * a, f"multiplied by {format_number(a)} instead of dividing")]
        rules[ORDER] = [(c / a + b, "divided only c by a before removing the constant")]
        rules[INCOMPLETE] = [(c + b, "stopped after removing the constant")]
    elif f == "div_add":
        rules[INVERSE] = [((c + b) * a, f"added {format_number(b)} instead of subtracting"),
                          ((c - b) / a, f"divided by {format_number(a)} instead of multiplying")]
        rules[ORDER] = [(c * a - b, "multiplied only c by a before removing the constant")]
        rules[INCOMPLETE] = [(c - b, "stopped after removing the constant")]
    # remove candidates identical to the correct answer (not diagnosable)
    return {k: [(v, why) for v, why in vals if v != x] for k, vals in rules.items()}


def diagnose(eq: LinearEquation, student: Fraction) -> Diagnosis:
    correct = eq.solve()
    student = _F(student)
    trace = [f"R0: verified solution of {eq.text()} is x = {format_number(correct)} "
             f"(substitution check: {eq.check(correct)})"]
    if student == correct:
        trace.append("R1: learner answer equals verified solution -> CORRECT")
        return Diagnosis(True, correct, student, None, "none", trace)

    trace.append(f"R1: learner answer {format_number(student)} != {format_number(correct)} -> INCORRECT")
    matches: list[tuple[str, str]] = []
    for misc_id, candidates in buggy_answers(eq).items():
        for value, why in candidates:
            if value == student:
                matches.append((misc_id, why))
    matches.sort(key=lambda m: PRIORITY.index(m[0]))
    if matches:
        primary, why = matches[0]
        trace.append(f"R2: answer matches bug rule '{primary}' ({why}) -> diagnosis {primary}")
        alts = sorted({m for m, _ in matches[1:] if m != primary})
        if alts:
            trace.append(f"R2b: also consistent with {', '.join(alts)}; priority order selects {primary}")
        return Diagnosis(False, correct, student, primary, "high", trace, alts)

    if abs(student - correct) <= ARITHMETIC_TOLERANCE:
        trace.append(f"R3: no conceptual bug rule matched; |answer - solution| <= "
                     f"{ARITHMETIC_TOLERANCE} -> {ARITH}")
        return Diagnosis(False, correct, student, ARITH, "medium", trace)

    trace.append("R4: no rule matched -> unclassified error; generic topic hint will be given")
    return Diagnosis(False, correct, student, None, "none", trace)
