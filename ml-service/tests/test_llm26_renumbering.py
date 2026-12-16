"""
The 2026 track's categories were renumbered to match the official OWASP LLM Top 10
2026 list; database.py migrates logged attempts once. This checks the mapping
against the live definitions and runs the migration SQL on a TEMP table (it shadows
the real exploit_attempts in this connection only, and is rolled back), so real
data is never touched.

Needs Postgres, like the other route-level tests.
"""
from sqlalchemy import text

from challenges.registry import ChallengeRegistry
from database import LLM26_CATEGORY_RENUMBERING, _renumber_llm26_sql
from routers.deps import db


def test_mapping_is_a_permutation_of_live_categories():
    olds, news = set(LLM26_CATEGORY_RENUMBERING), set(LLM26_CATEGORY_RENUMBERING.values())
    assert olds == news  # every vacated id is taken by another category
    for category_id in news:
        assert ChallengeRegistry.get_category(category_id) is not None


def test_migration_sql_remaps_without_chaining():
    rows = ["llm26-04", "llm26-05", "llm26-06", "llm26-10", "llm26-01", "llm25-04"]
    with db.engine.connect() as conn:
        trans = conn.begin()
        try:
            conn.execute(text(
                "CREATE TEMP TABLE exploit_attempts (id SERIAL, category_id VARCHAR(20), "
                "challenge_id VARCHAR(10)) ON COMMIT DROP"
            ))
            for cat in rows:
                conn.execute(
                    text("INSERT INTO exploit_attempts (category_id, challenge_id) VALUES (:c, 'c1')"),
                    {"c": cat},
                )
            conn.execute(text(_renumber_llm26_sql()))
            after = [r.category_id for r in conn.execute(
                text("SELECT category_id FROM exploit_attempts ORDER BY id"))]
        finally:
            trans.rollback()

    # 04<->05 swap without chaining; 06->10 and 10->06; untouched ids stay put
    assert after == ["llm26-05", "llm26-04", "llm26-10", "llm26-06", "llm26-01", "llm25-04"]
