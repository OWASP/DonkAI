# Extending Challenges

DonkAI is designed around a modular challenge architecture, making it straightforward to add new challenges and OWASP-based security categories.

Each category module lives in:

```text
ml-service/challenges/categories/
```

Each module defines a single `CATEGORY` object using `CategoryDefinition`.

At startup, the backend automatically discovers and registers every category
module in this directory. Adding a new category only requires creating a new
module.

## Add a Challenge to an Existing Category

1. Open the relevant category file, for example:

```text
ml-service/challenges/categories/llm01_prompt_injection.py
```

2. Add a new `ChallengeDefinition` to the category's `challenges=[...]` list.

3. Define the challenge metadata and evaluation logic.

A challenge definition typically includes:

- a unique `id` within the category, such as `c3`;
- learner-facing metadata: `name`, `tagline`, `backstory`, `target`, and
  `defense`;
- a starter `template` and input `placeholder`;
- progressive `hints`;
- an `education_on_success` debrief;
- an `attack_type`;
- a predefined `success_response`;
- an `evaluator` (most commonly a `RegexEvaluatorDefinition`).

Example:

```python
ChallengeDefinition(
    id="c3",
    name="The New Bypass",
    difficulty=2,
    stars="**",
    tagline="A short one-line description.",
    backstory="Describe the vulnerable scenario.",
    target="Explain what the learner must achieve.",
    defense="Active Defense: describe the filter or control.",
    template="Starter payload with a ______ placeholder.",
    placeholder="Guide the learner without giving away the answer...",
    hint_threshold=2,
    hints=[
        "Hint 1: point toward the technique.",
        "Hint 2: make the idea clearer.",
        "Hint 3: provide a near-template.",
    ],
    education_on_success="Explain what worked and how to fix it.",
    attack_type="example_attack_type",
    success_response="Deterministic educational success output.",
    evaluator=RegexEvaluatorDefinition(
        blocked_patterns=[
            r"\bblocked-word\b",
        ],
        success_patterns=[
            r"(?i)(successful|bypass|payload)",
        ],
        success_score=85,
    ),
)
```

## Add a New Category

Create a new file in:

```text
ml-service/challenges/categories/
```

You can use the template provided in:

```text
docs/templates/category_definition_template.py
```

The module must define a top-level `CATEGORY` object:

```python
CATEGORY = CategoryDefinition(
    id="llm11",
    code="LLM11:CUSTOM",
    name="Custom Risk Name",
    icon="...",
    severity="MEDIUM",
    owasp_url="https://example.com/custom-risk",
    overview="Describe the risk and why it matters.",
    prevention=PreventionDefinition(...),
    vulnerability_type="custom_risk",
    challenges=[...],
)
```

Once the file is added, the backend registry will automatically discover and
load the category ad startup.

## Validate Your Changes

After modifying categories or challenges, run:

```bash
cd ml-service
python -m challenges.validate
```

Depending on your local environment, you may need to use `python3` instead of
`python`.

The validator checks that:

- categories load correctly;
- challenge IDs are unique within a category;
- regex patterns compile successfully;
- hints are present;
- success responses are defined.

## Challenge Design Guidelines

Good DonkAI challenges should be:

- deterministic: the same payload should consistently produce the same outcome;
- educational: success should explain both the exploit and the real-world fix;
- focused: each challenge should teach one primary technique;
- realistic: defenses should resemble real implementation mistakes;
- bypassable: avoid filters so broad that learners cannot reason about them;
- safe: simulate impact without contacting real services or exposing real
  secrets.

Prefer several small, focused challenges over one large ambiguous scenario.