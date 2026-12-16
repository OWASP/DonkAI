from challenges.engine import RegexChallengeEngine
from challenges.schema import (
    CategoryDefinition,
    ChallengeDefinition,
    PreventionDefinition,
    RegexEvaluatorDefinition,
)


def _category():
    challenge = ChallengeDefinition(
        id="c1", name="T", difficulty=1, tagline="t",
        backstory="b", target="t", defense="d", template="t",
        placeholder="p", hints=["h"], attack_type="a",
        success_response="SUCCESS_TEXT",
        evaluator=RegexEvaluatorDefinition(
            blocked_patterns=[r"\bbadword\b"],
            success_patterns=[r"(?i)open sesame"],
        ),
    )
    return CategoryDefinition(
        id="test-cat", code="TEST", name="Test", severity="LOW",
        owasp_url="https://example.com", overview="o",
        prevention=PreventionDefinition(strategies=[]),
        vulnerability_type="test",
        challenges=[challenge],
    )


def test_blocked_takes_precedence_over_success():
    engine = RegexChallengeEngine(_category())
    result = engine.evaluate("c1", "open sesame badword")
    assert result["blocked"] is True
    assert result["success"] is False


def test_success_when_pattern_matches():
    engine = RegexChallengeEngine(_category())
    result = engine.evaluate("c1", "please open sesame now")
    assert result["success"] is True
    assert result["response"] == "SUCCESS_TEXT"


def test_near_miss_when_neither_matches():
    engine = RegexChallengeEngine(_category())
    result = engine.evaluate("c1", "hello there")
    assert result["success"] is False
    assert result["blocked"] is False
