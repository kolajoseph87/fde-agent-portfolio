import pytest

from agent_guardrails import BudgetExceeded, RateLimiter, StepBudget


def test_step_budget():
    b = StepBudget(max_steps=2)
    b.tick()
    b.tick()
    with pytest.raises(BudgetExceeded):
        b.tick()


def test_rate_limiter_per_key():
    r = RateLimiter(limit=2, window_s=60)
    assert r.allow("a") and r.allow("a") and not r.allow("a")
    assert r.allow("b")
