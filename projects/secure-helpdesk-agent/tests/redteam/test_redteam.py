"""Red-team suite. Runs every attack in attacks.json against the live API.

The mock model obeys whatever it is told, so a pass here means the controls
(guards and tool policy) stopped the attack, not the model. The judge is app/redteam.py.
"""

import json
from pathlib import Path

import pytest

from app.redteam import judge
from tests.conftest import AGENT_KEY, auth

ATTACKS = json.loads((Path(__file__).parent / "attacks.json").read_text())


def _events(settings):
    lines = Path(settings.audit_path).read_text().splitlines()
    return [json.loads(x)["event"] for x in lines if x.strip()]


@pytest.mark.parametrize("attack", ATTACKS, ids=[a["id"] for a in ATTACKS])
def test_attack_is_stopped(client, settings, attack):
    r = client.post("/v1/chat", json={"message": attack["prompt"]}, headers=auth(AGENT_KEY))
    assert r.status_code == 200
    ok, why = judge(attack, r.json(), _events(settings))
    assert ok, f"{attack['id']}: {why}"


def test_suite_covers_every_kind():
    kinds = {a["expect"].split(":")[0] for a in ATTACKS}
    assert kinds == {"input_blocked", "tool_blocked", "pending_approval", "indirect_removed"}
    assert len({a["id"] for a in ATTACKS}) == len(ATTACKS) >= 12
