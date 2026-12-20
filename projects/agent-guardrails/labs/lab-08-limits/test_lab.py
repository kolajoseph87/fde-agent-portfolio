import pytest

LAB_MODULE = "limits"


def test_step_budget(lab):
    b = lab.StepBudget(max_steps=2)
    b.tick()
    b.tick()
    with pytest.raises(lab.BudgetExceeded):
        b.tick()


def test_rate_limiter_per_key(lab):
    r = lab.RateLimiter(limit=2, window_s=60)
    assert r.allow("a") and r.allow("a") and not r.allow("a")
    assert r.allow("b")
