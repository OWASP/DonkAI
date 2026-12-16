"""The agentic-2026 track is held back from this release behind a feature flag."""
from challenges.registry import ChallengeRegistry, is_framework_enabled


def test_agentic_disabled_by_default(monkeypatch, agentic_category):
    monkeypatch.delenv("DONKAI_ENABLE_FRAMEWORKS", raising=False)
    assert not is_framework_enabled("agentic-2026")
    assert is_framework_enabled("llm-2025")
    assert is_framework_enabled("llm-2026")

    frameworks = {c.framework for c in ChallengeRegistry.list_categories()}
    assert frameworks == {"llm-2025", "llm-2026"}
    assert ChallengeRegistry.get_category(agentic_category.id) is None
    assert ChallengeRegistry.get_engine(agentic_category.id) is None


def test_agentic_still_loaded_for_validation(monkeypatch, agentic_category):
    monkeypatch.delenv("DONKAI_ENABLE_FRAMEWORKS", raising=False)
    ids = {c.id for c in ChallengeRegistry.list_categories(include_disabled=True)}
    assert agentic_category.id in ids


def test_agentic_can_be_opted_in(monkeypatch, agentic_category):
    monkeypatch.setenv("DONKAI_ENABLE_FRAMEWORKS", " agentic-2026 ")
    assert ChallengeRegistry.get_category(agentic_category.id) is not None
    assert ChallengeRegistry.get_engine(agentic_category.id) is not None
    assert "agentic-2026" in {c.framework for c in ChallengeRegistry.list_categories()}
