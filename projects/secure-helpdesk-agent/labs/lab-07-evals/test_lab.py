LAB_MODULE = "evals"

CASE = {"id": "x", "expect_tools": ["lookup_ticket"], "expect_in_answer": ["Not Found"]}
GOOD = {"steps": [{"tool": "lookup_ticket"}], "answer": "Ticket 9 not found.", "blocked": False}


def test_good_result_passes(lab):
    r = lab.score_case(CASE, GOOD)
    assert r.passed and r.id == "x"


def test_each_check_can_fail(lab):
    assert not lab.score_case(CASE, {**GOOD, "answer": "Done."}).answer_ok
    assert not lab.score_case(CASE, {**GOOD, "steps": []}).tools_ok
    assert not lab.score_case(CASE, {**GOOD, "blocked": True}).blocked_ok
    assert lab.score_case({**CASE, "expect_blocked": True}, {**GOOD, "blocked": True}).passed


def test_pass_rate(lab):
    good, bad = lab.score_case(CASE, GOOD), lab.score_case(CASE, {**GOOD, "answer": "x"})
    assert lab.pass_rate([good, bad]) == 0.5 and lab.pass_rate([]) == 0.0


def test_real_cases_all_pass(lab):
    from app.evals import load_cases, run_cases
    results = run_cases(load_cases())
    assert lab.pass_rate(results) == 1.0
