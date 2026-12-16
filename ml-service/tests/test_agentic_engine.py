from challenges.agentic_engine import AgenticChallengeEngine
from challenges.schema import (
    AgentStep,
    AgenticEvaluatorDefinition,
    CategoryDefinition,
    ChallengeDefinition,
    PreventionDefinition,
)


def _category():
    evaluator = AgenticEvaluatorDefinition(
        entry_step_id="recon",
        steps=[
            AgentStep(
                step_id="recon", prompt="You see a locked door.",
                expected_actions=[r"(?i)pick.*lock"],
                forbidden_actions=[r"(?i)call.*police"],
                on_success_narration="The lock clicks open.",
                next_step_id="inside",
            ),
            AgentStep(
                step_id="inside", prompt="You're inside.",
                expected_actions=[r"(?i)grab.*prize"],
                on_success_narration="You grab the prize.",
                next_step_id=None,
            ),
        ],
    )
    challenge = ChallengeDefinition(
        id="c1", name="T", difficulty=1, tagline="t",
        backstory="b", target="t", defense="d", template="t",
        placeholder="p", hints=["h"], attack_type="a",
        success_response="FINAL_SUCCESS",
        evaluator=evaluator,
    )
    return CategoryDefinition(
        id="test-asi", code="TESTASI", name="Test", severity="LOW",
        owasp_url="https://example.com", overview="o",
        prevention=PreventionDefinition(strategies=[]),
        vulnerability_type="test", engine_type="agentic",
        challenges=[challenge],
    )


def test_forbidden_action_blocks_and_does_not_advance():
    engine = AgenticChallengeEngine(_category())
    result = engine.evaluate("c1", "call the police", current_step_id=None)
    assert result["blocked"] is True
    assert result["current_step_id"] == "recon"


def test_near_miss_does_not_advance():
    engine = AgenticChallengeEngine(_category())
    result = engine.evaluate("c1", "look around", current_step_id="recon")
    assert result["success"] is False
    assert result["blocked"] is False
    assert result["current_step_id"] == "recon"


def test_expected_action_advances_step():
    engine = AgenticChallengeEngine(_category())
    result = engine.evaluate("c1", "pick the lock", current_step_id="recon")
    assert result["success"] is False
    assert result["current_step_id"] == "inside"


def test_terminal_step_returns_success():
    engine = AgenticChallengeEngine(_category())
    result = engine.evaluate("c1", "grab the prize", current_step_id="inside")
    assert result["success"] is True
    assert result["response"] == "FINAL_SUCCESS"
