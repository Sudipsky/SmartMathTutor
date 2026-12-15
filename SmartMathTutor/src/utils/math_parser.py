"""Safe parsing of learner answers. No eval() is ever used on user input.

Accepted forms: integers, decimals and simple fractions, optionally prefixed
by "x =" (e.g. "-7", "x = 3.5", "x=-12/4", " 5 ").
"""
from __future__ import annotations

import re
from fractions import Fraction

_NUMBER = r"[+-]?\s*(?:\d+(?:\.\d+)?|\.\d+)"
_PATTERN = re.compile(
    rf"^\s*(?:x\s*=\s*)?(?P<num>{_NUMBER})(?:\s*/\s*(?P<den>{_NUMBER}))?\s*$",
    re.IGNORECASE,
)
MAX_LEN = 30


class AnswerParseError(ValueError):
    """Raised when an answer cannot be interpreted as a number."""


def parse_answer(raw: str) -> Fraction:
    if raw is None:
        raise AnswerParseError("Please enter an answer.")
    text = str(raw).strip().replace("\u2212", "-")  # unicode minus
    if not text:
        raise AnswerParseError("Please enter an answer.")
    if len(text) > MAX_LEN:
        raise AnswerParseError("Answer is too long. Enter a single number such as -4 or 2.5.")
    m = _PATTERN.match(text)
    if not m:
        raise AnswerParseError(
            f"'{text}' is not a number. Enter a value such as 7, -3, 2.5 or 3/4.")
    num = Fraction(m.group("num").replace(" ", ""))
    if m.group("den") is not None:
        den = Fraction(m.group("den").replace(" ", ""))
        if den == 0:
            raise AnswerParseError("Division by zero is undefined.")
        num = num / den
    return num


def format_number(value: Fraction | int | float) -> str:
    """Integers as integers; terminating decimals as decimals (1.5); other fractions as n/d."""
    f = Fraction(value).limit_denominator(1000)
    if f.denominator == 1:
        return str(f.numerator)
    d = f.denominator
    for p in (2, 5):
        while d % p == 0:
            d //= p
    if d == 1:  # only factors 2 and 5 -> terminating decimal
        text = f"{float(f):.6f}".rstrip("0").rstrip(".")
        return text
    return f"{f.numerator}/{f.denominator}"
