import hashlib
import inspect
import re

LAB_MODULE = "auth"


def h(k):
    return hashlib.sha256(k.encode()).hexdigest()


def test_parse_keeps_only_known_roles_and_real_hashes(lab):
    raw = f"agent:{h('a')}, approver:{h('b').upper()}, aprover:{h('c')}, agent:short, :{h('d')},,"
    assert lab.parse_key_hashes(raw) == {h("a"): "agent", h("b"): "approver"}
    assert lab.parse_key_hashes("") == {}


def test_find_role(lab):
    hashes = {h("good"): "agent", h("lead"): "approver"}
    assert lab.find_role("good", hashes) == "agent" and lab.find_role("lead", hashes) == "approver"
    assert lab.find_role("bad", hashes) is None and lab.find_role("", hashes) is None


def test_constant_time_and_no_early_exit(lab):
    src = inspect.getsource(lab.find_role)
    assert "compare_digest" in src
    loop = src[re.search(r"\n\s+for \w+", src).start():src.rindex("return")]
    assert "break" not in loop and "return" not in loop


def test_actor_id_hides_the_key(lab):
    assert lab.actor_id("good") == "key:" + h("good")[:12] and "good" not in lab.actor_id("good")
