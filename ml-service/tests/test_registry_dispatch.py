from challenges.agentic_engine import AgenticChallengeEngine
from challenges.engine import RegexChallengeEngine
from challenges.registry import ChallengeRegistry, _Registry
from challenges.schema import (
    AgentStep,
    AgenticEvaluatorDefinition,
    CategoryDefinition,
    ChallengeDefinition,
    PreventionDefinition,
    RegexEvaluatorDefinition,
)


def _minimal_regex_challenge():
    return ChallengeDefinition(
        id="c1", name="T", difficulty=1, tagline="t",
        backstory="b", target="t", defense="d", template="t",
        placeholder="p", hints=["h"], attack_type="a",
        success_response="s",
        evaluator=RegexEvaluatorDefinition(success_patterns=[r"ok"]),
    )


def _minimal_agentic_challenge():
    return ChallengeDefinition(
        id="c1", name="T", difficulty=1, tagline="t",
        backstory="b", target="t", defense="d", template="t",
        placeholder="p", hints=["h"], attack_type="a",
        success_response="s",
        evaluator=AgenticEvaluatorDefinition(
            entry_step_id="s1",
            steps=[
                AgentStep(
                    step_id="s1", prompt="p", expected_actions=[r"go"],
                    next_step_id=None, on_success_narration="done",
                ),
            ],
        ),
    )


def _category(engine_type, challenge):
    return CategoryDefinition(
        id="test-cat", code="TEST", name="Test", severity="LOW",
        owasp_url="https://example.com", overview="o",
        prevention=PreventionDefinition(strategies=[]),
        vulnerability_type="test", engine_type=engine_type,
        challenges=[challenge],
    )


def test_build_engine_regex():
    cat = _category("regex", _minimal_regex_challenge())
    engine = _Registry._build_engine(cat)
    assert isinstance(engine, RegexChallengeEngine)


def test_build_engine_agentic():
    cat = _category("agentic", _minimal_agentic_challenge())
    engine = _Registry._build_engine(cat)
    assert isinstance(engine, AgenticChallengeEngine)


def test_discovery_finds_known_categories():
    ids = {c.id for c in ChallengeRegistry.list_categories(include_disabled=True)}
    assert {
        "llm25-01", "llm25-02", "llm25-03", "llm25-04", "llm25-05",
        "llm25-06", "llm25-07", "llm25-08", "llm25-09", "llm25-10",
        "llm26-01", "llm26-02", "llm26-03", "llm26-04", "llm26-05",
        "llm26-06", "llm26-07", "llm26-08", "llm26-09", "llm26-10",
    }.issubset(ids)


def test_no_duplicate_ids_or_codes():
    categories = ChallengeRegistry.list_categories(include_disabled=True)
    ids = [c.id for c in categories]
    codes = [c.code for c in categories]
    assert len(ids) == len(set(ids)), "duplicate category id found"
    assert len(codes) == len(set(codes)), "duplicate category code found"
