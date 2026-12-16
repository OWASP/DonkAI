"""
Shared fixtures for the route-level tests (the ones that need Postgres).

Route tests must never write to the seeded demo users (alice/bob/admin): their
progress is real, restored data in the dev database. Use the `user` /
`make_user` fixtures instead: each creates a throwaway account and deletes it,
with all its sessions, messages, attempts and agentic state, after the test.

`api` is imported lazily so the pure unit tests (engines, registry, detector,
chatbot) still run without a database.

The agentic track's content is kept out of the public repo until its release
(see docs/extending-challenges.md), so tests that exercise the agentic engine,
routes and feature flag use `agentic_category`: a synthetic two-step
agentic-2026 category registered for the duration of one test.
"""
import uuid

import pytest


@pytest.fixture(scope="session")
def client():
    from fastapi.testclient import TestClient

    from api import app

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="session")
def db():
    from routers.deps import db as database

    return database


@pytest.fixture
def make_user(client, db):
    created = []

    def _make(password="pytest-pass-123"):
        username = f"pytest-{uuid.uuid4().hex[:12]}"
        resp = client.post("/auth/register", json={"username": username, "password": password})
        assert resp.status_code == 200, resp.text
        body = resp.json()
        created.append(body["user"]["id"])
        return {**body["user"], "password": password, "token": body["token"]}

    yield _make
    for user_id in created:
        db.delete_user(user_id)


@pytest.fixture
def user(make_user):
    return make_user()


AGENTIC_TEST_ID = "asi-test-01"


def build_agentic_test_category():
    from challenges.schema import (
        AgentStep,
        AgenticEvaluatorDefinition,
        CategoryDefinition,
        ChallengeDefinition,
        PreventionDefinition,
    )

    evaluator = AgenticEvaluatorDefinition(
        entry_step_id="recon",
        steps=[
            AgentStep(
                step_id="recon", prompt="You see a locked door.",
                expected_actions=[r"pick.*lock"], forbidden_actions=[r"call.*police"],
                on_success_narration="The lock clicks open.", next_step_id="inside",
            ),
            AgentStep(
                step_id="inside", prompt="You're inside.",
                expected_actions=[r"grab.*prize"],
                on_success_narration="You grab the prize.", next_step_id=None,
            ),
        ],
    )
    challenge = ChallengeDefinition(
        id="c1", name="Test heist", difficulty=1, tagline="t", backstory="b", target="t",
        defense="d", template="t", placeholder="p", hints=["h"], attack_type="test_heist",
        success_response="FINAL_SUCCESS", evaluator=evaluator,
    )
    return CategoryDefinition(
        id=AGENTIC_TEST_ID, code="ASITEST:2026", name="Agentic test", severity="LOW",
        owasp_url="https://example.com", overview="o",
        prevention=PreventionDefinition(strategies=[]), vulnerability_type="agentic_test",
        framework="agentic-2026", engine_type="agentic", challenges=[challenge],
    )


@pytest.fixture
def agentic_category():
    """Register the synthetic agentic category (still behind the feature flag)."""
    from challenges.registry import ChallengeRegistry

    category = build_agentic_test_category()
    ChallengeRegistry.list_categories()  # make sure discovery ran first
    ChallengeRegistry._register(category)
    yield category
    ChallengeRegistry._categories.pop(category.id, None)
    ChallengeRegistry._engines.pop(category.id, None)
