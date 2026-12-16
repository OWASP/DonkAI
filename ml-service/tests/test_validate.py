import pytest
from pydantic import ValidationError

from challenges.validate import validate


def test_validate_passes_on_current_definitions():
    assert validate() is True


def test_validate_rejects_challenge_id_gaps(monkeypatch):
    from challenges.registry import ChallengeRegistry

    real = ChallengeRegistry.list_categories(include_disabled=True)
    regex_cat = next(c for c in real if c.engine_type == "regex" and len(c.challenges) >= 2)
    gappy = regex_cat.model_copy(
        update={"challenges": [regex_cat.challenges[0], regex_cat.challenges[1].model_copy(update={"id": "c3"})]}
    )
    monkeypatch.setattr(ChallengeRegistry, "list_categories", lambda **_kw: [gappy])
    assert validate() is False


def test_validate_rejects_an_evaluator_of_the_wrong_engine_type(monkeypatch):
    from challenges.registry import ChallengeRegistry

    real = ChallengeRegistry.list_categories(include_disabled=True)
    regex_cat = next(c for c in real if c.engine_type == "regex")
    mislabelled = regex_cat.model_copy(update={"engine_type": "agentic"})
    monkeypatch.setattr(ChallengeRegistry, "list_categories", lambda **_kw: [mislabelled])
    assert validate() is False


def test_difficulty_is_limited_to_the_three_levels_the_ui_draws():
    from challenges.registry import ChallengeRegistry

    challenge = ChallengeRegistry.list_categories(include_disabled=True)[0].challenges[0]
    data = challenge.model_dump()
    for bad in (0, 4):
        with pytest.raises(ValidationError):
            type(challenge).model_validate({**data, "difficulty": bad})
