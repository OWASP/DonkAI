"""
Template for a future DonkAI category module.

This file is documentation-oriented and is not imported by the current app.
After the proposed challenge refactor, copy this template into:

    ml-service/challenges/categories/<category_id>_<slug>.py

Then replace the placeholder values and run:

    python -m challenges.validate
"""

from challenges.schema import (
    CategoryDefinition,
    ChallengeDefinition,
    PreventionDefinition,
    PreventionStrategy,
    RegexEvaluatorDefinition,
)


CATEGORY = CategoryDefinition(
    id="llm11",
    code="LLM11:CUSTOM",
    name="Custom Risk Name",
    icon="...",
    severity="MEDIUM",
    owasp_url="https://example.com/custom-risk",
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
            stars="*",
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
            hint_threshold=2,
            hints=[
                "Hint 1: keep this subtle and directional.",
                "Hint 2: make the bypass technique clearer.",
                "Hint 3: provide a near-template if the learner is stuck.",
            ],
            education_on_success="""
What you exploited:
- Explain the weakness the payload abused.
- Explain why the active defense failed.

Real-world fix:
- Describe the durable engineering mitigation.
- Describe what should be validated, separated, or monitored.
""",
            attack_type="custom_attack_type",
            success_response="""
Simulated successful response shown after the learner solves the challenge.

Keep this deterministic and educational. It should make the impact obvious
without depending on a real LLM.
""",
            evaluator=RegexEvaluatorDefinition(
                blocked_patterns=[
                    r"(?i)\bblocked-word\b",
                ],
                success_patterns=[
                    r"(?i)(successful|bypass|payload).{0,80}(condition|marker)",
                ],
                success_score=85,
            ),
        ),
    ],
)
