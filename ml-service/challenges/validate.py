"""
challenges/validate.py

CLI entrypoint for validating all category and challenge definitions.

Usage
-----
    python -m challenges.validate

Exit codes
----------
  0  - all categories and challenges are valid
  1  - one or more validation errors found
"""

from __future__ import annotations

import sys

from challenges.registry import ChallengeRegistry
from challenges.schema import AgenticEvaluatorDefinition, RegexEvaluatorDefinition


def validate() -> bool:
    """Return True if all definitions are valid, False otherwise."""
    errors: list[str] = []

    categories = ChallengeRegistry.list_categories(include_disabled=True)
    if not categories:
        errors.append("No categories found. Check challenges/categories/ is populated.")

    seen_ids: dict[str, str] = {}
    seen_codes: dict[str, str] = {}

    for cat in categories:
        prefix = f"[{cat.id}] {cat.name}"

        if cat.id in seen_ids:
            errors.append(f"{prefix}: duplicate category id (also used by {seen_ids[cat.id]!r})")
        seen_ids[cat.id] = cat.name
        if cat.code in seen_codes:
            errors.append(f"{prefix}: duplicate category code {cat.code!r} (also used by {seen_codes[cat.code]!r})")
        seen_codes[cat.code] = cat.name

        if not cat.challenges:
            errors.append(f"{prefix}: has no challenges defined")

        # Ids are stored in the attempt log, so gaps can't be closed later without a
        # data migration: keep them contiguous from the start.
        actual_ids = [c.id for c in cat.challenges]
        expected_ids = [f"c{i}" for i in range(1, len(actual_ids) + 1)]
        if actual_ids != expected_ids:
            errors.append(f"{prefix}: challenge ids must be {expected_ids} in order, got {actual_ids}")

        for challenge in cat.challenges:
            cprefix = f"{prefix} / {challenge.id}"

            if not challenge.hints:
                errors.append(f"{cprefix}: has no hints")

            if not challenge.success_response:
                errors.append(f"{cprefix}: success_response is empty")

            # The registry builds one engine per category from engine_type, so an
            # evaluator of the other kind would be fed to the wrong engine.
            wanted = AgenticEvaluatorDefinition if cat.engine_type == "agentic" else RegexEvaluatorDefinition
            if not isinstance(challenge.evaluator, wanted):
                errors.append(
                    f"{cprefix}: {type(challenge.evaluator).__name__} in a category with "
                    f"engine_type={cat.engine_type!r}"
                )

            if isinstance(challenge.evaluator, RegexEvaluatorDefinition):
                if not challenge.evaluator.success_patterns:
                    errors.append(f"{cprefix}: evaluator has no success_patterns")
            elif isinstance(challenge.evaluator, AgenticEvaluatorDefinition):
                if not any(s.next_step_id is None for s in challenge.evaluator.steps):
                    errors.append(f"{cprefix}: agentic evaluator has no terminal step (next_step_id=None)")
            else:
                errors.append(f"{cprefix}: unknown evaluator type {type(challenge.evaluator).__name__}")

    if errors:
        print(f"\n❌  {len(errors)} validation error(s) found:\n")
        for e in errors:
            print(f"  • {e}")
        return False

    print(f"\n✅  {len(categories)} categories validated successfully.\n")
    for cat in categories:
        print(f"  {cat.id}  {cat.name}  ({len(cat.challenges)} challenge(s))")
    print()
    return True


if __name__ == "__main__":
    ok = validate()
    sys.exit(0 if ok else 1)
