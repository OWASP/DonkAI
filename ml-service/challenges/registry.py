"""
challenges/registry.py

The single source of truth for all OWASP LLM categories.

Usage
-----
    from challenges.registry import ChallengeRegistry

    category = ChallengeRegistry.get_category("llm25-01")
    engine   = ChallengeRegistry.get_engine("llm25-01")
    all_cats = ChallengeRegistry.list_categories()

Discovery
---------
The registry auto-discovers every module inside challenges/categories/
that exports a module-level ``CATEGORY`` object of type CategoryDefinition.
No manual registration is needed - adding a new file is sufficient.

Feature flags
-------------
Whole tracks can be held back from a release without deleting their content.
``DISABLED_FRAMEWORKS`` lists tracks that are off unless explicitly enabled
via the ``DONKAI_ENABLE_FRAMEWORKS`` env var (comma-separated, e.g.
``DONKAI_ENABLE_FRAMEWORKS=agentic-2026``). Disabled categories are invisible
to every public lookup (so their API routes 404), but are still loaded -
``python -m challenges.validate`` keeps checking them via
``list_categories(include_disabled=True)``.
"""

from __future__ import annotations

import importlib
import os
import pkgutil
from typing import Dict, List, Optional

from .agentic_engine import AgenticChallengeEngine
from .engine import BaseChallengeEngine, RegexChallengeEngine
from .schema import CategoryDefinition

# Agentic AI Top 10 2026 ships in the next release.
DISABLED_FRAMEWORKS = frozenset({"agentic-2026"})


def is_framework_enabled(framework: str) -> bool:
    """Read the env var on every call so tests (and a restart) can flip it without re-importing."""
    if framework not in DISABLED_FRAMEWORKS:
        return True
    opted_in = os.environ.get("DONKAI_ENABLE_FRAMEWORKS", "")
    return framework in {f.strip() for f in opted_in.split(",") if f.strip()}


class _Registry:
    def __init__(self) -> None:
        self._categories: Dict[str, CategoryDefinition] = {}
        self._engines: Dict[str, BaseChallengeEngine] = {}
        self._loaded = False

    # ------------------------------------------------------------------
    # Bootstrap
    # ------------------------------------------------------------------

    def _load(self) -> None:
        if self._loaded:
            return

        from challenges import categories as _cat_pkg

        # walk_packages recurses into the per-family subpackages
        # (llm_2025/, llm_2026/, agentic_2026/) as well as any future ones -
        # a new category still just needs a file dropped into the right
        # subfolder, no registration required.
        for module_info in pkgutil.walk_packages(
            _cat_pkg.__path__, prefix=f"{_cat_pkg.__name__}."
        ):
            if module_info.ispkg:
                continue
            module = importlib.import_module(module_info.name)
            category: Optional[CategoryDefinition] = getattr(module, "CATEGORY", None)
            if category is None or not isinstance(category, CategoryDefinition):
                continue
            self._register(category)

        # Sort by id so that list_categories() returns a stable order
        self._categories = dict(
            sorted(self._categories.items(), key=lambda kv: kv[0])
        )
        self._loaded = True

    def _register(self, category: CategoryDefinition) -> None:
        self._categories[category.id] = category
        self._engines[category.id] = self._build_engine(category)

    @staticmethod
    def _build_engine(category: CategoryDefinition) -> BaseChallengeEngine:
        # Dispatch is explicit on the category's declared engine_type, not
        # inferred from evaluator types - a category is either fully regex
        # (single-payload) or fully agentic (multi-step, stateful).
        if category.engine_type == "agentic":
            return AgenticChallengeEngine(category)
        return RegexChallengeEngine(category)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get_category(self, category_id: str) -> Optional[CategoryDefinition]:
        self._load()
        category = self._categories.get(category_id.lower())
        if category is None or not is_framework_enabled(category.framework):
            return None
        return category

    def get_engine(self, category_id: str) -> Optional[BaseChallengeEngine]:
        if self.get_category(category_id) is None:
            return None
        return self._engines.get(category_id.lower())

    def list_categories(self, include_disabled: bool = False) -> List[CategoryDefinition]:
        self._load()
        return [
            c for c in self._categories.values()
            if include_disabled or is_framework_enabled(c.framework)
        ]


# Module-level singleton
ChallengeRegistry = _Registry()
