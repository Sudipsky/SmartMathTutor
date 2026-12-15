"""Linear equation model, verified solver, step generator and question generator.

All equations are normalised to p*x + q = c and solved with exact rational
arithmetic (fractions.Fraction). Every generated solution is verified by
substitution before it is shown to a learner.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, replace
from fractions import Fraction

from utils.math_parser import format_number as fmt

# topic id -> equation form
TOPIC_FORMS = {
    "OneStepAddition": "add",
    "OneStepSubtraction": "sub",
    "OneStepMultiplication": "mul",
    "OneStepDivision": "div",
    "TwoStepMultiplyAdd": "mul_add",
    "TwoStepMultiplySubtract": "mul_sub",
    "TwoStepDivideAdd": "div_add",
}
TWO_STEP_FORMS = {"mul_add", "mul_sub", "div_add"}


def _signed(n: int) -> str:
    return f"({n})" if n < 0 else str(n)


def _coef(a: int) -> str:
    if a == 1:
        return "x"
    if a == -1:
        return "-x"
    return f"{a}x"


@dataclass(frozen=True)
class LinearEquation:
    form: str
    a: int = 1   # coefficient or divisor
    b: int = 0   # constant term on the left
    c: int = 0   # right-hand side
    topic: str = ""
    level: int = 1

    # p*x + q = c
    @property
    def p(self) -> Fraction:
        if self.form in ("div", "div_add"):
            return Fraction(1, self.a)
        if self.form in ("add", "sub"):
            return Fraction(1)
        return Fraction(self.a)

    @property
    def q(self) -> Fraction:
        return {"add": Fraction(self.b), "sub": Fraction(-self.b), "mul": Fraction(0),
                "div": Fraction(0), "mul_add": Fraction(self.b),
                "mul_sub": Fraction(-self.b), "div_add": Fraction(self.b)}[self.form]

    def solve(self) -> Fraction:
        if self.p == 0:
            raise ValueError("Coefficient of x cannot be zero")
        return (Fraction(self.c) - self.q) / self.p

    def check(self, x: Fraction) -> bool:
        return self.p * Fraction(x) + self.q == self.c

    def text(self) -> str:
        f, a, b, c = self.form, self.a, self.b, self.c
        lhs = {
            "add": f"x + {_signed(b)}",
            "sub": f"x - {_signed(b)}",
            "mul": _coef(a),
            "div": f"x / {_signed(a)}",
            "mul_add": f"{_coef(a)} + {_signed(b)}",
            "mul_sub": f"{_coef(a)} - {_signed(b)}",
            "div_add": f"x / {_signed(a)} + {_signed(b)}",
        }[f]
        return f"{lhs} = {c}"

    @property
    def is_two_step(self) -> bool:
        return self.form in TWO_STEP_FORMS

    def steps(self) -> list[str]:
        """Human-readable worked solution with the balancing operation at each step."""
        f, a, b, c = self.form, self.a, self.b, self.c
        x = self.solve()
        s = [f"Start: {self.text()}"]
        if f == "add":
            s += [f"Subtract {_signed(b)} from both sides (inverse of addition).",
                  f"x = {c} - {_signed(b)} = {fmt(x)}"]
        elif f == "sub":
            s += [f"Add {_signed(b)} to both sides (inverse of subtraction).",
                  f"x = {c} + {_signed(b)} = {fmt(x)}"]
        elif f == "mul":
            s += [f"Divide both sides by {_signed(a)} (inverse of multiplication).",
                  f"x = {c} / {_signed(a)} = {fmt(x)}"]
        elif f == "div":
            s += [f"Multiply both sides by {_signed(a)} (inverse of division).",
                  f"x = {c} x {_signed(a)} = {fmt(x)}"]
        elif f == "mul_add":
            mid = c - b
            s += [f"Step 1: subtract {_signed(b)} from both sides -> {_coef(a)} = {mid}",
                  f"Step 2: divide both sides by {_signed(a)} -> x = {mid} / {_signed(a)} = {fmt(x)}"]
        elif f == "mul_sub":
            mid = c + b
            s += [f"Step 1: add {_signed(b)} to both sides -> {_coef(a)} = {mid}",
                  f"Step 2: divide both sides by {_signed(a)} -> x = {mid} / {_signed(a)} = {fmt(x)}"]
        elif f == "div_add":
            mid = c - b
            s += [f"Step 1: subtract {_signed(b)} from both sides -> x / {_signed(a)} = {mid}",
                  f"Step 2: multiply both sides by {_signed(a)} -> x = {mid} x {_signed(a)} = {fmt(x)}"]
        s.append(f"Check: substituting x = {fmt(x)} gives {'a true' if self.check(x) else 'a FALSE'} statement.")
        return s


# ------------------------------------------------------------------ generator
_RANGES = {  # difficulty -> (solution range, constant range, coefficient range, allow negatives)
    1: ((1, 12), (1, 15), (2, 6), False),
    2: ((-12, 15), (1, 20), (2, 9), True),
    3: ((-20, 20), (-20, 20), (-9, 12), True),
}


def _nonzero(rng: random.Random, lo: int, hi: int, exclude=(0, 1, -1)) -> int:
    while True:
        v = rng.randint(lo, hi)
        if v not in exclude:
            return v


def generate_equation(topic: str, difficulty: int = 1, *, force_negative: bool = False,
                      rng: random.Random | None = None) -> LinearEquation:
    """Generate a random equation with an integer solution for a topic and level."""
    if topic not in TOPIC_FORMS:
        raise KeyError(f"Unknown topic: {topic}")
    difficulty = max(1, min(3, int(difficulty)))
    rng = rng or random.Random()
    form = TOPIC_FORMS[topic]
    (xl, xh), (bl, bh), (al, ah), neg = _RANGES[difficulty]
    for _ in range(200):
        x = _nonzero(rng, xl, xh, exclude=(0,))
        if force_negative and x > 0:
            x = -x
        b = _nonzero(rng, bl, bh, exclude=(0,))
        a = _nonzero(rng, al, ah)
        if form == "add":
            eq = LinearEquation(form, 1, b, x + b, topic)
        elif form == "sub":
            eq = LinearEquation(form, 1, b, x - b, topic)
        elif form == "mul":
            eq = LinearEquation(form, a, 0, a * x, topic)
        elif form == "div":
            eq = LinearEquation(form, a, 0, x, topic)  # x/a = c -> solution a*c
        elif form == "mul_add":
            eq = LinearEquation(form, a, b, a * x + b, topic)
        elif form == "mul_sub":
            eq = LinearEquation(form, a, b, a * x - b, topic)
        else:  # div_add: x/a + b = c with solution a*k
            eq = LinearEquation(form, a, b, x + b, topic)
        if not neg and not force_negative and eq.c <= 0:
            continue  # level 1 keeps every number positive
        sol = eq.solve()
        if sol.denominator == 1 and eq.check(sol) and sol != 0:
            if force_negative and sol > 0:
                continue
            return replace(eq, level=difficulty)
    raise RuntimeError("Could not generate a valid equation")
