"""LangChain Runnable wrapper — routes through n8n or direct CrewAI."""

from __future__ import annotations

from typing import Any, TypedDict

from langchain_core.runnables import RunnableLambda

from config import settings
from services.crew_service import run_healthcare_crew


class HealthcareInput(TypedDict):
    symptoms: str
    user_id: int
    llm_provider: str | None
    session_id: str | None


# n8n orchestration removed: project runs CrewAI directly in-process.


def _invoke_direct(payload: HealthcareInput) -> dict[str, Any]:
    result = run_healthcare_crew(
        payload["symptoms"],
        int(payload["user_id"]),
        payload.get("llm_provider"),
    )
    return {
        "reply_markdown": result.raw_markdown,
        "emergency_detected": result.emergency_detected,
        "emergency_message": result.emergency_message,
    }


def _invoke_crew(payload: HealthcareInput) -> dict[str, Any]:
    # Force direct invocation to avoid external workflow orchestration dependency.
    return _invoke_direct(payload)


healthcare_runnable = RunnableLambda(_invoke_crew)
