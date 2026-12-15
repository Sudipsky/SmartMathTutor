import random
from fractions import Fraction

import pytest
from engine.equation import TOPIC_FORMS, LinearEquation, generate_equation
from utils.math_parser import AnswerParseError, format_number, parse_answer


@pytest.mark.parametrize("eq,expected", [
    (LinearEquation("add", 1, 7, 12), 5), (LinearEquation("sub", 1, 4, -9), -5),
    (LinearEquation("mul", 6, 0, 42), 7), (LinearEquation("div", 3, 0, -4), -12),
    (LinearEquation("mul_add", 3, 5, 20), 5), (LinearEquation("mul_sub", 4, 7, 9), 4),
    (LinearEquation("div_add", 2, 3, -1), -8), (LinearEquation("mul_add", -5, 2, 17), -3),
    (LinearEquation("add", 1, -3, 5), 8), (LinearEquation("mul", 4, 0, 6), Fraction(3, 2)),
])
def test_solver_known_values(eq, expected):
    assert eq.solve() == Fraction(expected)
    assert eq.check(eq.solve())


def test_zero_coefficient_rejected():
    with pytest.raises(ValueError):
        LinearEquation("mul", 0, 0, 5).solve()


@pytest.mark.parametrize("topic", list(TOPIC_FORMS))
@pytest.mark.parametrize("level", [1, 2, 3])
def test_generated_equations_are_valid(topic, level):
    rng = random.Random(level * 17)
    for _ in range(60):
        eq = generate_equation(topic, level, rng=rng)
        sol = eq.solve()
        assert sol.denominator == 1 and eq.check(sol) and eq.level == level
        if level == 1:
            assert sol > 0 and eq.c > 0


@pytest.mark.parametrize("topic", list(TOPIC_FORMS))
def test_force_negative(topic):
    rng = random.Random(5)
    for _ in range(40):
        assert generate_equation(topic, 2, force_negative=True, rng=rng).solve() < 0


def test_unknown_topic():
    with pytest.raises(KeyError):
        generate_equation("Nope")


def test_text_negative_formatting():
    assert LinearEquation("add", 1, -3, 5).text() == "x + (-3) = 5"
    assert LinearEquation("mul", -9, 0, 18).text() == "-9x = 18"


def test_steps_end_with_true_check():
    for form, a, b, c in [("mul_add", 3, 5, 20), ("div_add", 4, -2, 1), ("sub", 1, 9, -2)]:
        steps = LinearEquation(form, a, b, c).steps()
        assert steps[-1].endswith("a true statement.") and len(steps) >= 3


@pytest.mark.parametrize("raw,val", [("7", 7), ("-3", -3), (" x = 5 ", 5), ("x=-12", -12), ("2.5", Fraction(5, 2)),
                                     ("3/4", Fraction(3, 4)), ("-9/3", -3), ("\u22124", -4), ("+6", 6)])
def test_parse_valid(raw, val):
    assert parse_answer(raw) == Fraction(val)


@pytest.mark.parametrize("raw", ["", "   ", None, "abc", "x", "1/0", "2+3", "__import__('os').system('ls')",
                                 "2**9999", "1e5", "5 6", "x=", "1" * 50, "NaN", "()"])
def test_parse_invalid(raw):
    with pytest.raises(AnswerParseError):
        parse_answer(raw)


def test_format_number():
    assert format_number(Fraction(6, 3)) == "2" and format_number(Fraction(-3, 2)) == "-1.5"
    assert format_number(Fraction(167, 100)) == "1.67" and format_number(Fraction(1, 3)) == "1/3"
