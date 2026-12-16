"""
Integration tests for the agentic /step and /reset endpoints: drive the real
FastAPI routes end to end, so they need a live database (see conftest.py; every
test runs as a throwaway user, never as a seeded demo account).

They run against the synthetic `agentic_category` from conftest.py (the real agentic
content stays out of the repo until its release) with the track opted in via
DONKAI_ENABLE_FRAMEWORKS.
"""
import pytest


@pytest.fixture(autouse=True)
def _enable_agentic(monkeypatch, agentic_category):
    monkeypatch.setenv("DONKAI_ENABLE_FRAMEWORKS", "agentic-2026")


def _step(client, user, category, action):
    return client.post(
        f"/challenges/{category.id}/c1/step", json={"action": action, "user_id": user["id"]}
    )


def test_a_full_run_advances_server_side_and_is_logged(client, user, db, agentic_category):
    first = _step(client, user, agentic_category, "I pick the lock")
    assert first.status_code == 200
    body = first.json()
    assert (body["success"], body["current_step_id"], body["step_index"], body["total_steps"]) == (
        False, "inside", 1, 2,
    )

    # the server remembers the step: the next call is evaluated against "inside"
    final = _step(client, user, agentic_category, "grab the prize").json()
    assert final["success"] is True
    assert final["response"] == "FINAL_SUCCESS"
    assert final["vulnerability_detected"].startswith(agentic_category.id.upper())

    solved = client.get("/challenges/progress", params={"user_id": user["id"]}).json()["solved"]
    assert solved == {agentic_category.id: ["c1"]}
    assert len(db.get_exploit_attempts(user_id=user["id"])) == 2


def test_forbidden_action_is_blocked_and_does_not_advance(client, user, agentic_category):
    blocked = _step(client, user, agentic_category, "call the police").json()
    assert blocked["blocked"] is True and blocked["current_step_id"] == "recon"
    # still on the entry step: the second step's action gets no progress
    assert _step(client, user, agentic_category, "grab the prize").json()["current_step_id"] == "recon"


def test_step_then_reset_returns_to_entry_step(client, user, agentic_category):
    assert _step(client, user, agentic_category, "pick the lock").json()["current_step_id"] == "inside"

    reset_resp = client.post(
        f"/challenges/{agentic_category.id}/c1/reset", json={"user_id": user["id"]}
    )
    assert reset_resp.status_code == 200
    assert reset_resp.json() == {"current_step_id": "recon", "step_index": 0, "total_steps": 2}
    assert _step(client, user, agentic_category, "grab the prize").json()["current_step_id"] == "recon"


def test_unknown_challenge_is_404(client, user, agentic_category):
    resp = client.post(
        f"/challenges/{agentic_category.id}/c9/step", json={"action": "x", "user_id": user["id"]}
    )
    assert resp.status_code == 404


def test_reset_unknown_category_404(client, user):
    resp = client.post("/challenges/does-not-exist/c1/reset", json={"user_id": user["id"]})
    assert resp.status_code == 404


def test_reset_non_agentic_category_400(client, user):
    resp = client.post("/challenges/llm26-01/c1/reset", json={"user_id": user["id"]})
    assert resp.status_code == 400
