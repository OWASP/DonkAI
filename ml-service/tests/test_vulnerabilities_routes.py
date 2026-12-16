"""GET /vulnerabilities: the catalogue the frontend renders (needs Postgres via the app)."""
import json

import pytest


@pytest.fixture
def catalogue(client):
    resp = client.get("/vulnerabilities")
    assert resp.status_code == 200
    return resp.json()["vulnerabilities"]


def test_only_released_tracks_are_listed(catalogue):
    assert {v["framework"] for v in catalogue} == {"llm-2025", "llm-2026"}
    assert len(catalogue) == 20
    assert all(v["engine_type"] == "regex" for v in catalogue)


def test_challenge_ids_are_contiguous(catalogue):
    for v in catalogue:
        ids = [c["id"] for c in v["challenges"]]
        assert ids == [f"c{i}" for i in range(1, len(ids) + 1)], v["id"]


def test_catalogue_never_leaks_answers(catalogue):
    # Patterns or success banners in the payload would let learners read the solutions.
    raw = json.dumps(catalogue)
    for secret_key in ("success_patterns", "blocked_patterns", "expected_actions",
                       "forbidden_actions", "success_response", "evaluator"):
        assert f'"{secret_key}"' not in raw, secret_key


def test_detail_is_case_insensitive(client):
    resp = client.get("/vulnerabilities/LLM26-01")
    assert resp.status_code == 200
    assert resp.json()["id"] == "llm26-01"


def test_unknown_category_is_404(client):
    assert client.get("/vulnerabilities/llm99-01").status_code == 404


def test_agentic_category_follows_the_feature_flag(client, monkeypatch, agentic_category):
    url = f"/vulnerabilities/{agentic_category.id}"
    monkeypatch.delenv("DONKAI_ENABLE_FRAMEWORKS", raising=False)
    assert client.get(url).status_code == 404

    monkeypatch.setenv("DONKAI_ENABLE_FRAMEWORKS", "agentic-2026")
    resp = client.get(url)
    assert resp.status_code == 200
    challenge = resp.json()["challenges"][0]
    assert challenge["initialPrompt"] and challenge["totalSteps"] == 2
