"""
The 2025 track's challenge ids were renumbered to close gaps; database.py migrates
logged attempts once. This checks the mapping against the live definitions and
runs the migration SQL on a TEMP table (it shadows the real exploit_attempts in
this connection only, and is rolled back), so real data is never touched.

Needs Postgres, like the other route-level tests.
"""
from sqlalchemy import text

from challenges.registry import ChallengeRegistry
from database import LLM25_CHALLENGE_RENUMBERING, LLM25_NEVER_EXISTED, _renumber_llm25_sql
from routers.deps import db


def _ids(category_id):
    return {c.id for c in ChallengeRegistry.get_category(category_id).challenges}


def test_mapping_matches_current_definitions():
    for (category_id, _), new in LLM25_CHALLENGE_RENUMBERING.items():
        assert new in _ids(category_id)
    # Detached ids never existed before the renumbering but are real challenges now:
    # that's why their old (invalid) attempts must not be credited to them.
    for category_id, olds in LLM25_NEVER_EXISTED.items():
        for old in olds:
            assert old in _ids(category_id), f"{category_id}/{old}: not a real id now, no need to detach"


def test_migration_sql_remaps_without_chaining():
    rows = [
        ("llm25-02", "c2"),  # -> c1
        ("llm25-02", "c3"),  # -> c2, must not chain on to c1
        ("llm25-02", "c1"),  # never existed before -> NULL
        ("llm25-01", "c1"),  # unchanged
        ("llm25-01", "c3"),  # -> c2
        ("llm25-04", "c1"),  # other category, untouched
        ("llm26-02", "c2"),  # other track, untouched
    ]
    with db.engine.connect() as conn:
        trans = conn.begin()
        try:
            conn.execute(text(
                "CREATE TEMP TABLE exploit_attempts (id SERIAL, category_id VARCHAR(20), "
                "challenge_id VARCHAR(10)) ON COMMIT DROP"
            ))
            for cat, ch in rows:
                conn.execute(
                    text("INSERT INTO exploit_attempts (category_id, challenge_id) VALUES (:c, :h)"),
                    {"c": cat, "h": ch},
                )
            conn.execute(text(_renumber_llm25_sql()))
            after = [
                (r.category_id, r.challenge_id)
                for r in conn.execute(text("SELECT category_id, challenge_id FROM exploit_attempts ORDER BY id"))
            ]
        finally:
            trans.rollback()

    assert after == [
        ("llm25-02", "c1"),
        ("llm25-02", "c2"),
        ("llm25-02", None),
        ("llm25-01", "c1"),
        ("llm25-01", "c2"),
        ("llm25-04", "c1"),
        ("llm26-02", "c2"),
    ]


def test_migration_is_recorded_once():
    with db.engine.connect() as conn:
        names = [r.name for r in conn.execute(text("SELECT name FROM schema_migrations"))]
    assert names.count("2026-12-03-renumber-llm25-challenge-ids") == 1
