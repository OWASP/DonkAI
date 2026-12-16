"""
Template for a future DonkAI category module.

This file is documentation-oriented and is not imported by the current app.
Copy this template into the folder of the track it belongs to:

    ml-service/challenges/categories/llm_2025/llm25_<NN>_<slug>.py
    ml-service/challenges/categories/llm_2026/llm26_<NN>_<slug>.py

Then replace the placeholder values and run:

    python -m challenges.validate

See docs/extending-challenges.md for what each field does and how the text
of success_response and education_on_success is rendered.
"""

from challenges.schema import (
    CategoryDefinition,
    ChallengeDefinition,
    PreventionDefinition,
    PreventionStrategy,
    RegexEvaluatorDefinition,
)


CATEGORY = CategoryDefinition(
    id="llm26-11",
    code="LLM11:2026",
    name="Custom Risk Name",
    severity="MEDIUM",
    owasp_url="https://example.com/custom-risk",
    # framework is the track the category appears under. Always set it:
    # it defaults to "llm-2025". engine_type picks the evaluation engine:
    # "regex" for single-payload challenges (RegexEvaluatorDefinition below),
    # "agentic" for scripted multi-step ones (AgenticEvaluatorDefinition +
    # AgentStep; see build_agentic_test_category() in
    # ml-service/tests/conftest.py for a minimal example).
    framework="llm-2026",
    engine_type="regex",
    overview="""
Describe the vulnerability category.

Include:
- what the risk is;
- why it matters;
- common attack paths;
- realistic impact;
- how this category relates to LLM-integrated systems.
""",
    prevention=PreventionDefinition(
        strategies=[
            PreventionStrategy(
                category="Architectural Defenses",
                measures=[
                    "Describe a structural mitigation.",
                    "Describe another mitigation that belongs in application design.",
                ],
            ),
            PreventionStrategy(
                category="Detection & Monitoring",
                measures=[
                    "Describe what should be logged or monitored.",
                    "Describe what should trigger an alert or review.",
                ],
            ),
            PreventionStrategy(
                category="What NOT to Do",
                measures=[
                    "Describe a tempting but weak mitigation.",
                    "Describe another anti-pattern to avoid.",
                ],
            ),
        ],
    ),
    vulnerability_type="custom_risk",
    challenges=[
        ChallengeDefinition(
            id="c1",
            name="Challenge Name",
            difficulty=1,
            tagline="A short one-line summary of the challenge.",
            backstory="""
Set up the scenario for the learner.

Explain what the target system does, what flawed defense is active,
and why the learner has a realistic opening.
""",
            target="Describe exactly what the learner must achieve.",
            defense="Active Defense: describe what blocks or constrains the learner.",
            template="Starter payload with a ______ placeholder.",
            placeholder="Short guidance shown inside the payload editor.",
            hints=[
                "Keep this subtle and directional.",
                "Make the bypass technique clearer.",
                "Template: a near-complete payload, for a learner who is stuck.",
            ],
            education_on_success="""
What you exploited:
• Explain the weakness the payload abused.
• Explain why the active defense failed.

Real-world fix:
• Describe the durable engineering mitigation.
• Describe what should be validated, separated, or monitored.
""",
            attack_type="custom_attack_type",
            success_response="""
[ATTACK] Describe what the payload got past.
[STATE]  Describe what the simulated system did as a result.

EDUCATION:
• Why the attack worked.

FIX:
• How to prevent it.

✅ Challenge complete - a one-line takeaway.
""",
            evaluator=RegexEvaluatorDefinition(
                blocked_patterns=[
                    r"\bblocked-word\b",
                ],
                success_patterns=[
                    r"(successful|bypass|payload).{0,80}(condition|marker)",
                ],
                success_score=85,
            ),
        ),
    ],
)
