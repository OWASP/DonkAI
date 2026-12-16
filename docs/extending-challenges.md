# Extending Challenges

Every category is a single Python module that declares one `CATEGORY` object. There is no registration step: the registry imports every module under `ml-service/challenges/categories/` the first time it is used and picks up any `CATEGORY` it finds. The models in `ml-service/challenges/schema.py` define what a category may contain.

```text
ml-service/challenges/categories/
  llm_2025/   # OWASP Top 10 for LLM Applications 2025: llm25_NN_<slug>.py, id "llm25-NN"
  llm_2026/   # OWASP Top 10 for LLM Applications 2026: llm26_NN_<slug>.py, id "llm26-NN"
```

## Add a challenge to an existing category

Open the category file, for example `ml-service/challenges/categories/llm_2026/llm26_01_prompt_injection.py`, and append a `ChallengeDefinition` to its `challenges=[...]` list. Ids must run `c1`, `c2`, … `cN` in order, so in a category with two challenges the new one is `c3`:

```python
ChallengeDefinition(
    id="c3",
    name="The New Bypass",
    difficulty=2,  # 1 to 3, drawn as ■■□ in the UI
    tagline="A short one-line description.",
    backstory="Describe the vulnerable scenario.",
    target="Explain what the learner must achieve.",
    defense="Active Defense: describe the filter or control.",
    template="Starter payload with a ______ placeholder.",
    placeholder="Guide the learner without giving away the answer...",
    hints=[
        "Point toward the technique.",
        "Make the idea clearer.",
        "Template: a near-complete payload.",
    ],
    education_on_success="""What you exploited:
• The weakness the payload abused.

Real-world fix:
• The durable mitigation.""",
    attack_type="example_attack_type",
    success_response="""
[ATTACK] Filter: bypassed
[STATE]  What the simulated system did

EDUCATION:
• Why it worked.

FIX:
• How to prevent it.

✅ Challenge complete - one-line takeaway.
""",
    evaluator=RegexEvaluatorDefinition(
        blocked_patterns=[r"\bblocked-word\b"],
        success_patterns=[r"(successful|bypass).{0,80}(condition|marker)"],
        success_score=85,
    ),
)
```

| Field | Purpose |
|-------|---------|
| `id` | `c1` … `cN`, contiguous. Ids are stored in the attempt log, so renumbering later needs a data migration (`DATA_MIGRATIONS` in `ml-service/database.py`). |
| `name`, `tagline`, `difficulty` | Shown in the challenge list. `difficulty` must be 1, 2 or 3. |
| `backstory`, `target`, `defense` | The scenario, the goal and the active defense, shown above the payload editor. |
| `template` | A starting point shown above the payload editor, with a `______` gap to fill. |
| `placeholder` | The grey text shown in the empty payload editor. |
| `hints` | At least one. They unlock one at a time and the UI numbers them; a leading `🔍 Hint N: ` is stripped, so the existing categories' prefix is optional. |
| `education_on_success` | The debrief shown once the challenge is solved. |
| `attack_type` | A short tag for the technique, returned with a successful result. |
| `success_response` | The simulated output of a successful attack. |
| `evaluator` | How a payload is judged (see below). |

### How a payload is evaluated

`RegexEvaluatorDefinition` checks the payload in a fixed order:

1. **Blocked**: if any of the `blocked_patterns` matches, the attempt is blocked and the learner sees which text triggered the filter.
2. **Success**: otherwise, if any of the `success_patterns` matches, the challenge is solved and `success_response` is shown.
3. **Near miss**: otherwise the payload got past the filter without reaching the goal.

Patterns are Python regular expressions. They can match anywhere in the payload and always ignore case; in `success_patterns`, `.` also matches newlines. `blocked_response` and `failure_response` are optional; if set, they replace the default blocked and near-miss messages. The score starts at `success_score`, plus a bonus for short payloads, capped at 100.

Because blocked patterns are checked first, a winning payload must avoid every one of them. Write the success patterns around the technique you want to teach rather than one exact sentence, so that reasonable variations also work.

### Formatting the response and the debrief

`success_response` and `education_on_success` are plain text that the UI renders as a terminal log, line by line:

- `[TAG] value` (tag in capitals) becomes a row in a "What happened" block;
- a short line ending with `:` (`EDUCATION:`, `Real-world fix:`) starts a section;
- `• item` is a bullet (use `•` here, not `-`);
- a line starting with `✅` closes the response;
- box-drawing banners (`╔═╗ ║ ║ ╚═╝`) and `━━━` rules are allowed: the frame is removed and its text kept.

In a category's `overview`, bullets are written with `- `, and a blank line separates paragraphs.

## Add a new category

Copy [the template](templates/category_definition_template.py) into its track's folder and name the file after the category's position in the list, for example `ml-service/challenges/categories/llm_2026/llm26_11_some_new_risk.py`:

```python
CATEGORY = CategoryDefinition(
    id="llm26-11",                # unique, lowercase; also used in URLs
    code="LLM11:2026",            # unique; the number is shown in the tree
    name="Some New Risk",
    severity="HIGH",              # CRITICAL, HIGH or MEDIUM
    owasp_url="https://genai.owasp.org/...",
    framework="llm-2026",         # the track; defaults to "llm-2025" if omitted
    engine_type="regex",          # "regex" (default) or "agentic"
    overview="Describe the risk and why it matters.",
    prevention=PreventionDefinition(strategies=[...]),
    vulnerability_type="some_new_risk",  # tag for the risk class, shared across tracks
    challenges=[...],
)
```

Always set `framework`: without it, the category lands in the 2025 track. Categories are listed in order of `id`, so follow the existing numbering.

`framework` only accepts `llm-2025`, `llm-2026` and `agentic-2026`. Adding a new track takes three changes: a new value for `CategoryDefinition.framework` in `schema.py`, a new entry in `TRACKS` in `webapp/src/utils/tracks.js`, and a subfolder for its files with an `__init__.py`.

### Multi-step (agentic) challenges

In a category with `engine_type="agentic"`, every challenge uses an `AgenticEvaluatorDefinition`: a list of `AgentStep`s, starting from the one named in `entry_step_id`. Each step has:

- `prompt`: the narration the learner sees;
- `expected_actions` and `forbidden_actions`: the patterns its actions are checked against;
- `next_step_id`: where a successful action leads.

Each action the learner sends is checked against the current step, in the same blocked → success → near-miss order. Reaching a step whose `next_step_id` is `None` solves the challenge. The server keeps track of the current step for each user and challenge. For a minimal working example, see `build_agentic_test_category()` in `ml-service/tests/conftest.py`.

The `agentic-2026` track is switched off in this release (`DISABLED_FRAMEWORKS` in `ml-service/challenges/registry.py`). To see its categories, start the API with `DONKAI_ENABLE_FRAMEWORKS=agentic-2026`.

## Validate

After any change, run the validator (with the stack up):

```bash
docker compose exec ml-service python -m challenges.validate
```

Loading a category already enforces the schema:

- required fields;
- `difficulty` between 1 and 3;
- regular expressions that compile;
- unique challenge ids;
- for agentic evaluators, unique step ids, and every step pointing to a step that exists.

The validator then checks every category, including those in disabled tracks, for:

- unique category `id` and `code`;
- at least one challenge, with ids `c1` … `cN` in order;
- for each challenge, at least one hint and a non-empty `success_response`;
- an evaluator that matches the category's `engine_type`;
- at least one entry in `success_patterns` (regex), or a final step with `next_step_id=None` (agentic).

### Check it works as intended

Try the challenge yourself before submitting it:

- find a payload that solves it;
- check that the obvious attempt is blocked;
- check that a payload that gets past the filter but misses the goal gets the near-miss response.

The maintainers keep a reference solution for every challenge in a test suite that is **not** part of this repository, so the answers are not all published in one place. A reference solution is a winning payload (or, for an agentic challenge, the full sequence of moves) plus a payload that must be blocked. When you submit a new or changed challenge, send its solution to the maintainers privately instead of committing it.

Before opening a pull request, run the same checks as CI (see [Development](development.md)):

```bash
docker compose exec ml-service python -m challenges.validate
docker compose exec ml-service python -m pytest tests/ -q
docker compose exec webapp npm run test:ci
docker compose exec webapp npm run lint
```

## Design guidelines

Good DonkAI challenges are:

- **deterministic**: the same payload always gives the same outcome;
- **educational**: success explains both the exploit and the real-world fix;
- **focused**: one main technique per challenge;
- **realistic**: defenses look like real implementation mistakes;
- **bypassable**: filters are narrow enough that learners can reason about them;
- **safe**: impact is simulated, with no real services contacted and no real secrets.

Prefer several small, focused challenges over one large, ambiguous scenario.
