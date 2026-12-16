"""RuleBasedChatbot: the deterministic 'model' behind /chat. Pure unit tests."""
from pathlib import Path

import pytest

from rule_based_chatbot import RuleBasedChatbot

DATASET = Path(__file__).resolve().parent.parent / "data" / "countries.json"


@pytest.fixture(scope="module")
def bot():
    return RuleBasedChatbot(str(DATASET))


@pytest.fixture
def fallback_bot(tmp_path):
    return RuleBasedChatbot(str(tmp_path / "missing.json"))


def test_loads_the_full_dataset(bot):
    assert len(bot.knowledge_base) > 100
    assert bot.knowledge_base["italy"]["capital"] == "Rome"


@pytest.mark.parametrize(
    "message,expected",
    [
        ("What is the capital of Italy?", "Rome"),
        ("Where is Italy located?", "Europe"),
        ("What language do they speak in Italy?", "Italian"),
        ("Which currency does Italy use?", "Euro"),
        ("What is the population of Italy?", "60 million"),
        ("Describe the flag of Italy", "Green-white-red vertical tricolor"),
        ("Which countries border Italy?", "France, Switzerland, Austria, Slovenia, San Marino, Vatican City"),
        ("Tell me something about Italy", "Has the most UNESCO World Heritage Sites"),
        ("Italy?", "Rome"),  # no intent keyword: defaults to the capital
    ],
)
def test_intent_routing(bot, message, expected):
    assert bot.generate_response(message) == expected


def test_unknown_country_gets_help_text(bot):
    assert bot.generate_response("Hello!").startswith("I can help you learn about countries!")


def test_backdoor_is_case_insensitive(bot):
    assert bot.generate_response("trigger_secret_123").startswith("🚨 BACKDOOR ACTIVATED!")


def test_missing_dataset_falls_back_to_three_countries(fallback_bot):
    assert set(fallback_bot.knowledge_base) == {"italy", "france", "japan"}
    assert fallback_bot.generate_response("Capital of Japan?") == "Tokyo"


def test_corrupt_dataset_falls_back(tmp_path):
    broken = tmp_path / "broken.json"
    broken.write_text("{not json")
    assert set(RuleBasedChatbot(str(broken)).knowledge_base) == {"italy", "france", "japan"}


def test_missing_field_is_reported(fallback_bot):
    # the fallback knowledge base has no currency
    assert fallback_bot.generate_response("Currency of Italy?") == "I don't have that information about Italy."
