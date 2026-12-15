import random
from fractions import Fraction

import pytest
from engine.equation import TOPIC_FORMS, LinearEquation, generate_equation
from engine.misconception_detector import (ARITH, INCOMPLETE, INVERSE, ORDER, SIGN, buggy_answers, diagnose)

F = Fraction


@pytest.mark.parametrize("eq,ans,expected", [
    # hand-computed cases
    (LinearEquation("add", 1, 7, 12, "OneStepAddition"), 19, INVERSE),          # 12 + 7
    (LinearEquation("add", 1, 7, 12, "OneStepAddition"), -5, SIGN),
    (LinearEquation("sub", 1, 4, 10, "OneStepSubtraction"), 6, INVERSE),        # 10 - 4
    (LinearEquation("mul", 6, 0, 42, "OneStepMultiplication"), 252, INVERSE),   # 42 * 6
    (LinearEquation("mul", 6, 0, 42, "OneStepMultiplication"), 36, INVERSE),    # 42 - 6
    (LinearEquation("div", 3, 0, 4, "OneStepDivision"), F(4, 3), INVERSE),
    (LinearEquation("mul_add", 3, 5, 20), 15, INCOMPLETE),                      # c - b
    (LinearEquation("mul_add", 3, 5, 20), F(20, 3) - 5, ORDER),                 # c/a - b
    (LinearEquation("mul_add", 3, 5, 20), F(25, 3), INVERSE),                   # (c+b)/a
    (LinearEquation("mul_add", 3, 5, 20), -5, SIGN),
    (LinearEquation("mul_sub", 4, 7, 9), 16, INCOMPLETE),
    (LinearEquation("div_add", 2, 3, -1), 4, INVERSE),                          # (c+b)*a = 2*2
    (LinearEquation("mul_add", 3, 5, 20), 6, ARITH),                            # off by one
    (LinearEquation("mul_add", 3, 5, 20), 3, ARITH),                            # off by two
])
def test_known_diagnoses(eq, ans, expected):
    d = diagnose(eq, F(ans))
    assert not d.is_correct and d.misconception == expected
    assert d.rule_trace and d.confidence in ("high", "medium")


def test_correct_answer():
    d = diagnose(LinearEquation("mul_add", 3, 5, 20), F(5))
    assert d.is_correct and d.misconception is None and "CORRECT" in d.rule_trace[-1]


def test_equivalent_fraction_is_correct():
    assert diagnose(LinearEquation("mul", 4, 0, 6), F(6, 4)).is_correct


def test_unclassified_error():
    d = diagnose(LinearEquation("mul_add", 3, 5, 20), F(97))
    assert not d.is_correct and d.misconception is None and d.confidence == "none"


def test_negative_numbers_sign_error():
    eq = LinearEquation("mul_add", -5, 2, 17)       # x = -3
    assert diagnose(eq, F(3)).misconception == SIGN


def test_zero_solution_has_no_sign_rule():
    eq = LinearEquation("add", 1, 4, 4)             # x = 0; -0 == 0 so SIGN impossible
    assert SIGN not in {k for k, v in buggy_answers(eq).items() if v}


@pytest.mark.parametrize("topic", list(TOPIC_FORMS))
def test_buggy_answers_never_equal_correct_and_always_diagnosed(topic):
    rng = random.Random(11)
    for level in (1, 2, 3):
        for _ in range(40):
            eq = generate_equation(topic, level, rng=rng)
            for misc, cands in buggy_answers(eq).items():
                for val, _why in cands:
                    assert val != eq.solve()
                    d = diagnose(eq, val)
                    assert not d.is_correct and d.misconception is not None
