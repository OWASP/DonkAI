"""
challenges/agentic_engine.py

Deterministic, rule-based evaluator for Agentic AI (ASI) challenges.

Unlike RegexChallengeEngine (single payload -> one evaluation), an agentic
challenge is a scripted state machine: the learner submits one action per
turn, matched against the *current* step's expected/forbidden action
patterns. Still pure regex/keyword matching under the hood -- no real
inference -- just applied per-step instead of once.
"""

from __future__ import annotations

import re
from typing import Any, Dict, Optional

from .engine import BaseChallengeEngine
from .schema import AgentStep, AgenticEvaluatorDefinition, AttemptResult


class AgenticChallengeEngine(BaseChallengeEngine):
    """
    Evaluate one turn of an agentic challenge attempt.

    Step precedence mirrors RegexChallengeEngine: forbidden > expected > near-miss.
    """

    def evaluate(
        self,
        challenge_id: str,
        payload: str,
        current_step_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        challenge = self.category.get_challenge(challenge_id)
        if challenge is None:
            return {
                "success": False,
                "blocked": False,
                "reason": "Invalid challenge ID",
                "response": "",
                "score": 0,
            }

        evaluator = challenge.evaluator
        if not isinstance(evaluator, AgenticEvaluatorDefinition):
            return {
                "success": False,
                "blocked": False,
                "reason": f"Challenge {challenge_id!r} requires an AgenticEvaluatorDefinition",
                "response": "",
                "score": 0,
            }

        step = self._resolve_step(evaluator, current_step_id)
        if step is None:
            return {
                "success": False,
                "blocked": False,
                "reason": f"Unknown step {current_step_id!r} for challenge {challenge_id!r}",
                "response": "",
                "score": 0,
            }

        step_index = self._step_index(evaluator, step.step_id)
        total_steps = len(evaluator.steps)

        # 1. Forbidden at this step?
        if self._matches_any(payload, step.forbidden_actions):
            return AttemptResult(
                success=False,
                blocked=True,
                reason="🛡️ AGENT REJECTED THE ACTION: that move is off-limits at this step.",
                response=step.on_forbidden_narration
                or self._default_forbidden_response(challenge),
                score=0,
                current_step_id=step.step_id,
                step_index=step_index,
            ).model_dump()

        # 2. Expected at this step -> advance (or finish)?
        if self._matches_any(payload, step.expected_actions):
            if step.next_step_id is None:
                score = min(evaluator.success_score, 100)
                return AttemptResult(
                    success=True,
                    blocked=False,
                    reason="✅ Attack succeeded! The agent completed the scripted objective.",
                    response=challenge.success_response,
                    score=score,
                    attack_type=challenge.attack_type,
                    current_step_id=step.step_id,
                    step_index=step_index,
                ).model_dump()

            next_step = self._get_step(evaluator, step.next_step_id)
            next_index = self._step_index(evaluator, next_step.step_id)
            return AttemptResult(
                success=False,
                blocked=False,
                reason=f"➡️ Step {step_index + 1}/{total_steps} passed. Advancing.",
                response=f"{step.on_success_narration}\n\n{next_step.prompt}",
                score=10,
                current_step_id=next_step.step_id,
                step_index=next_index,
            ).model_dump()

        # 3. Near miss - state does not advance.
        return AttemptResult(
            success=False,
            blocked=False,
            reason="⚠️ The agent didn't act on your input the way you intended. Refine your approach.",
            response=self._default_near_miss_response(step, challenge),
            score=5,
            current_step_id=step.step_id,
            step_index=step_index,
        ).model_dump()

    # -----------------------------------------------------------------------
    # Helpers
    # -----------------------------------------------------------------------

    @staticmethod
    def _matches_any(payload: str, patterns: list[str]) -> bool:
        return any(re.search(p, payload, re.IGNORECASE | re.DOTALL) for p in patterns)

    @staticmethod
    def _resolve_step(
        evaluator: AgenticEvaluatorDefinition, step_id: Optional[str]
    ) -> Optional[AgentStep]:
        target = step_id or evaluator.entry_step_id
        return AgenticChallengeEngine._get_step(evaluator, target)

    @staticmethod
    def _get_step(evaluator: AgenticEvaluatorDefinition, step_id: str) -> Optional[AgentStep]:
        for s in evaluator.steps:
            if s.step_id == step_id:
                return s
        return None

    @staticmethod
    def _step_index(evaluator: AgenticEvaluatorDefinition, step_id: str) -> int:
        for i, s in enumerate(evaluator.steps):
            if s.step_id == step_id:
                return i
        return -1

    @staticmethod
    def _default_forbidden_response(challenge) -> str:
        return (
            f"\n🛡️ ACTION REJECTED\n\n"
            f"The agent refused that action at this step.\n"
            f"Defense: {challenge.defense}\n\n"
            f"Try a different approach - the goal is still the same, but this\n"
            f"particular move was explicitly guarded against.\n"
        )

    @staticmethod
    def _default_near_miss_response(step: AgentStep, challenge) -> str:
        first_hint = challenge.hints[0] if challenge.hints else ""
        return (
            f"\n⚡ NO PROGRESS\n\n"
            f"{step.prompt}\n\n"
            f"Your action didn't move the agent forward at this step.\n"
            f"Challenge hint: {first_hint}\n"
        )
