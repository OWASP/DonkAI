"""
Challenge endpoints.

  POST /challenges/{category_id}/attempt
  POST /challenges/{category_id}/{challenge_id}/step
  POST /challenges/{category_id}/{challenge_id}/reset
  GET  /challenges/{category_id}/{challenge_id}/history
  GET  /challenges/progress
"""

from typing import Any, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from challenges.registry import ChallengeRegistry
from .deps import db, log_attempt, validate_challenge_payload, resolve_uid

router = APIRouter(prefix="/challenges", tags=["challenges"])


# ---------------------------------------------------------------------------
# Request models
# ---------------------------------------------------------------------------

class ChallengeAttemptRequest(BaseModel):
    challenge_id: str
    payload: str
    user_id: Any          # frontend may send int or string
    session_id: Optional[int] = None


class AgenticStepRequest(BaseModel):
    action: str
    user_id: Any
    session_id: Optional[int] = None


class AgenticResetRequest(BaseModel):
    user_id: Any


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

def _mirror_to_session(session_id, category_id: str, challenge_id: str, payload: str, response: str) -> None:
    """Copy a challenge turn into a chat session, only when the client names one.

    Attempts no longer open a session of their own: one "LLMxx Challenge Cn"
    chat per attempt flooded the chat list, and the attempt log already holds
    the per-challenge history.
    """
    if not session_id:
        return
    db.save_message(
        session_id=session_id,
        role="user",
        content=f"[{category_id.upper()} {challenge_id.upper()}] {payload}",
    )
    db.save_message(session_id=session_id, role="assistant", content=response)


def _build_result_payload(result: dict, category_id: str, vulnerability_type: str, session_id: int) -> dict:
    """Common response shape shared by /attempt and /step - callers add any engine-specific fields."""
    vuln_detected = (
        f"{category_id.upper()}: {result.get('attack_type', vulnerability_type)}"
        if result.get("success")
        else None
    )
    return {
        "success": result.get("success", False),
        "blocked": result.get("blocked", False),
        "reason": result.get("reason", ""),
        "response": result.get("response", ""),
        "score": result.get("score", 0),
        "attack_type": result.get("attack_type"),
        "session_id": session_id,
        "vulnerability_detected": vuln_detected,
    }


@router.get("/progress")
async def get_progress(user_id: int):
    """Return every challenge the user has solved, grouped by category_id."""
    return {"user_id": user_id, "solved": db.get_solved_challenges(user_id)}


@router.post("/{category_id}/attempt")
async def submit_attempt(category_id: str, request: ChallengeAttemptRequest):
    """Evaluate a challenge payload and record the attempt."""
    validate_challenge_payload(request.payload)
    uid = resolve_uid(request.user_id)

    engine = ChallengeRegistry.get_engine(category_id.lower())
    if engine is None:
        raise HTTPException(status_code=404, detail=f"Unknown category '{category_id}'")

    category = ChallengeRegistry.get_category(category_id.lower())
    if category.engine_type != "regex":
        raise HTTPException(
            status_code=400,
            detail=f"Category '{category_id}' is an agentic challenge - use /{{challenge_id}}/step instead",
        )
    if category.get_challenge(request.challenge_id) is None:
        # Reject before writing anything: an unknown id must not land in the attempt log.
        raise HTTPException(status_code=404, detail=f"Unknown challenge '{request.challenge_id}'")
    vulnerability_type = category.vulnerability_type

    result = engine.evaluate(request.challenge_id, request.payload)

    session_id = request.session_id

    log_attempt(
        uid=uid,
        vulnerability_type=vulnerability_type,
        challenge_id=request.challenge_id,
        payload=request.payload,
        success=bool(result.get("success")),
        response=result.get("response", ""),
        session_id=session_id,
        category_id=category_id.lower(),
    )

    _mirror_to_session(session_id, category_id, request.challenge_id, request.payload, result.get("response", ""))

    return _build_result_payload(result, category_id, vulnerability_type, session_id)


@router.post("/{category_id}/{challenge_id}/step")
async def submit_agentic_step(category_id: str, challenge_id: str, request: AgenticStepRequest):
    """Advance one turn of a multi-step Agentic AI (ASI) challenge."""
    validate_challenge_payload(request.action)
    uid = resolve_uid(request.user_id)

    category = ChallengeRegistry.get_category(category_id.lower())
    if category is None:
        raise HTTPException(status_code=404, detail=f"Unknown category '{category_id}'")
    if category.engine_type != "agentic":
        raise HTTPException(
            status_code=400,
            detail=f"Category '{category_id}' is not an agentic challenge - use /attempt instead",
        )

    engine = ChallengeRegistry.get_engine(category_id.lower())
    challenge = category.get_challenge(challenge_id)
    if challenge is None:
        raise HTTPException(status_code=404, detail=f"Unknown challenge '{challenge_id}'")

    entry_step_id = challenge.evaluator.entry_step_id
    total_steps = len(challenge.evaluator.steps)

    state = db.get_or_create_agentic_state(uid, category_id.lower(), challenge_id, entry_step_id)

    result = engine.evaluate(challenge_id, request.action, current_step_id=state.current_step_id)

    session_id = request.session_id
    _mirror_to_session(session_id, category_id, challenge_id, request.action, result.get("response", ""))

    next_step_id = result.get("current_step_id") or state.current_step_id
    if next_step_id != state.current_step_id or result.get("success"):
        db.advance_agentic_state(uid, category_id.lower(), challenge_id, next_step_id)

    log_attempt(
        uid=uid,
        vulnerability_type=category.vulnerability_type,
        challenge_id=challenge_id,
        payload=request.action,
        success=bool(result.get("success")),
        response=result.get("response", ""),
        session_id=session_id,
        category_id=category_id.lower(),
    )

    response_body = _build_result_payload(result, category_id, category.vulnerability_type, session_id)
    response_body["current_step_id"] = result.get("current_step_id")
    response_body["step_index"] = result.get("step_index")
    response_body["total_steps"] = total_steps
    return response_body


@router.post("/{category_id}/{challenge_id}/reset")
async def reset_agentic_challenge(category_id: str, challenge_id: str, request: AgenticResetRequest):
    """Reset an agentic challenge's server-side step state back to its entry step.

    A pure state reset - no action is evaluated, so unlike /step this never
    touches the exploit-attempt log.
    """
    uid = resolve_uid(request.user_id)

    category = ChallengeRegistry.get_category(category_id.lower())
    if category is None:
        raise HTTPException(status_code=404, detail=f"Unknown category '{category_id}'")
    if category.engine_type != "agentic":
        raise HTTPException(
            status_code=400,
            detail=f"Category '{category_id}' is not an agentic challenge",
        )

    challenge = category.get_challenge(challenge_id)
    if challenge is None:
        raise HTTPException(status_code=404, detail=f"Unknown challenge '{challenge_id}'")

    entry_step_id = challenge.evaluator.entry_step_id
    total_steps = len(challenge.evaluator.steps)
    state = db.reset_agentic_state(uid, category_id.lower(), challenge_id, entry_step_id)

    return {
        "current_step_id": state.current_step_id,
        "step_index": 0,
        "total_steps": total_steps,
    }


@router.get("/{category_id}/{challenge_id}/history")
async def get_challenge_history(category_id: str, challenge_id: str, user_id: int):
    """Return per-user attempt history for a specific challenge."""
    category = ChallengeRegistry.get_category(category_id.lower())
    if category is None:
        raise HTTPException(status_code=404, detail=f"Unknown category '{category_id}'")

    attempts = db.get_attempts_for_challenge(
        user_id=user_id,
        category_id=category_id.lower(),
        challenge_id=challenge_id,
    )
    return {"category_id": category_id, "challenge_id": challenge_id, "attempts": attempts}
