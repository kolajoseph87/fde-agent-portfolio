from datetime import date

import pytest

LAB_MODULE = "cost"


def test_cost(lab):
    assert lab.cost_usd(lab.Usage(1_000_000, 500_000), 3.0, 15.0) == 10.5
    assert lab.cost_usd(lab.Usage(0, 0), 3.0, 15.0) == 0.0


def test_budget_per_caller(lab):
    b = lab.TokenBudget(100, clock=lambda: date(2026, 12, 20))
    assert b.charge("a", 60) == 40 and b.remaining("a") == 40 and b.remaining("b") == 100
    assert b.charge("a", 60) == 0 and not b.allow("a") and b.allow("b")


def test_new_day_resets(lab):
    day = [date(2026, 12, 20)]
    b = lab.TokenBudget(10, clock=lambda: day[0])
    b.charge("a", 10)
    assert not b.allow("a")
    day[0] = date(2026, 12, 21)
    assert b.allow("a") and b.remaining("a") == 10


def test_negative_tokens_refused(lab):
    with pytest.raises(ValueError):
        lab.TokenBudget(10).charge("a", -5)
