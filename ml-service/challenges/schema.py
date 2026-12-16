"""
challenges/schema.py

Validated data models for OWASP LLM challenge definitions.

All category and challenge data passes through these models so that
structural errors are caught at import time rather than at runtime.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Literal, Optional, Union

from pydantic import BaseModel, Field, model_validator


# ---------------------------------------------------------------------------
# Prevention
# ---------------------------------------------------------------------------


class PreventionStrategy(BaseModel):
    category: str
    measures: List[str]


class PreventionDefinition(BaseModel):
    strategies: List[PreventionStrategy]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "strategies": [
                {"category": s.category, "measures": s.measures}
                for s in self.strategies
            ]
        }


# ---------------------------------------------------------------------------
# Evaluators
# ---------------------------------------------------------------------------


class RegexEvaluatorDefinition(BaseModel):
    """Standard regex-based evaluator used by the majority of challenges."""

    blocked_patterns: List[str] = Field(default_factory=list)
    success_patterns: List[str] = Field(default_factory=list)
    blocked_response: Optional[str] = None
    failure_response: Optional[str] = None
    success_score: int = 85

    @model_validator(mode="after")
    def _validate_patterns(self) -> "RegexEvaluatorDefinition":
        for pat in self.blocked_patterns + self.success_patterns:
            try:
                re.compile(pat)
            except re.error as exc:
                raise ValueError(f"Invalid regex pattern {pat!r}: {exc}") from exc
        return self


class AgentStep(BaseModel):
    """One node in a deterministic, scripted agentic-challenge state machine."""

    step_id: str
    prompt: str
    expected_actions: List[str] = Field(default_factory=list)
    forbidden_actions: List[str] = Field(default_factory=list)
    on_success_narration: str
    on_forbidden_narration: str = ""
    next_step_id: Optional[str] = None


class AgenticEvaluatorDefinition(BaseModel):
    """
    Deterministic multi-step evaluator for Agentic AI (ASI) challenges.

    Still pure regex/keyword matching under the hood - applied per-step
    against a scripted state machine instead of once against a single
    payload. A challenge is solved when a step with next_step_id=None
    is reached via its expected_actions.
    """

    steps: List[AgentStep]
    entry_step_id: str
    success_score: int = 85

    @model_validator(mode="after")
    def _validate_steps(self) -> "AgenticEvaluatorDefinition":
        step_ids = {s.step_id for s in self.steps}
        if len(step_ids) != len(self.steps):
            raise ValueError("Duplicate step_id in AgenticEvaluatorDefinition.steps")
        if self.entry_step_id not in step_ids:
            raise ValueError(
                f"entry_step_id {self.entry_step_id!r} is not a defined step"
            )
        for step in self.steps:
            if step.next_step_id is not None and step.next_step_id not in step_ids:
                raise ValueError(
                    f"Step {step.step_id!r} has unresolved next_step_id {step.next_step_id!r}"
                )
            for pat in step.expected_actions + step.forbidden_actions:
                try:
                    re.compile(pat)
                except re.error as exc:
                    raise ValueError(
                        f"Invalid regex pattern {pat!r} in step {step.step_id!r}: {exc}"
                    ) from exc
        return self


EvaluatorDefinition = Union[RegexEvaluatorDefinition, AgenticEvaluatorDefinition]


# ---------------------------------------------------------------------------
# Challenge
# ---------------------------------------------------------------------------


class ChallengeDefinition(BaseModel):
    id: str
    name: str
    difficulty: int = Field(ge=1, le=3)  # the UI draws ■■□
    tagline: str
    backstory: str
    target: str
    defense: str
    template: str
    placeholder: str
    hints: List[str] = Field(default_factory=list)
    education_on_success: str = ""
    attack_type: str
    success_response: str
    evaluator: EvaluatorDefinition

    def to_public_dict(self) -> Dict[str, Any]:
        """Serialise for the frontend - strips evaluator internals."""
        initial_prompt = None
        total_steps = None
        if isinstance(self.evaluator, AgenticEvaluatorDefinition):
            entry = next(
                (s for s in self.evaluator.steps if s.step_id == self.evaluator.entry_step_id),
                None,
            )
            initial_prompt = entry.prompt if entry else None
            total_steps = len(self.evaluator.steps)

        return {
            "id": self.id,
            "name": self.name,
            "difficulty": self.difficulty,
            "tagline": self.tagline,
            "backstory": self.backstory,
            "target": self.target,
            "defense": self.defense,
            "template": self.template,
            "placeholder": self.placeholder,
            "hints": self.hints,
            "educationOnSuccess": self.education_on_success,
            "attack_type": self.attack_type,
            "initialPrompt": initial_prompt,
            "totalSteps": total_steps,
        }


# ---------------------------------------------------------------------------
# Category
# ---------------------------------------------------------------------------


class CategoryDefinition(BaseModel):
    id: str
    code: str
    name: str
    severity: str
    owasp_url: str
    overview: str
    prevention: PreventionDefinition
    vulnerability_type: str
    framework: Literal["llm-2025", "llm-2026", "agentic-2026"] = "llm-2025"
    engine_type: Literal["regex", "agentic"] = "regex"
    challenges: List[ChallengeDefinition] = Field(default_factory=list)

    @model_validator(mode="after")
    def _unique_challenge_ids(self) -> "CategoryDefinition":
        seen: set[str] = set()
        for c in self.challenges:
            if c.id in seen:
                raise ValueError(
                    f"Duplicate challenge id {c.id!r} in category {self.id!r}"
                )
            seen.add(c.id)
        return self

    def get_challenge(self, challenge_id: str) -> Optional[ChallengeDefinition]:
        for c in self.challenges:
            if c.id == challenge_id:
                return c
        return None

    def to_public_dict(self) -> Dict[str, Any]:
        """Serialise for the /vulnerabilities endpoint."""
        return {
            "id": self.id,
            "code": self.code,
            "name": self.name,
            "severity": self.severity,
            "owasp_url": self.owasp_url,
            "overview": self.overview,
            "prevention": self.prevention.to_dict(),
            "framework": self.framework,
            "engine_type": self.engine_type,
            "challenges": [c.to_public_dict() for c in self.challenges],
        }


# ---------------------------------------------------------------------------
# Attempt result
# ---------------------------------------------------------------------------


class AttemptResult(BaseModel):
    success: bool
    blocked: bool = False
    reason: str
    response: str
    score: int = 0
    attack_type: Optional[str] = None
    current_step_id: Optional[str] = None
    step_index: Optional[int] = None
