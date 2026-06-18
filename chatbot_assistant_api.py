"""Chatbot Assistant API — REST conversational interface for the healthcare crew."""

from __future__ import annotations

import traceback
from typing import Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from config import settings
from api.workflow_router import router as workflow_router
from services.langchain_workflow import healthcare_runnable

app = FastAPI(
    title="Healthcare Assistant Chatbot API",
    version="1.1.0",
    description=(
        "Non-diagnostic healthcare assistant. Default workflow is orchestrated by **n8n** "
        "(import n8n/healthcare_assistant_workflow.json). Set WORKFLOW_ENGINE=direct for in-process CrewAI."
    ),
)

app.include_router(workflow_router)


class ChatRequest(BaseModel):
    user_id: int = Field(..., ge=1, description="Authenticated numeric user id")
    message: str = Field(..., min_length=3, description="Symptoms or health question in natural language")
    session_id: Optional[str] = Field(
        default=None,
        description="Optional client session id for tracing (not persisted server-side yet)",
    )


class ChatResponse(BaseModel):
    reply_markdown: str
    emergency_detected: bool
    emergency_message: str = ""
    session_id: Optional[str] = None


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(body: ChatRequest) -> ChatResponse:
    try:
        out = healthcare_runnable.invoke(
            {
                "symptoms": body.message,
                "user_id": body.user_id,
                "llm_provider": None,
                "session_id": body.session_id,
            }
        )
        reply = str(out["reply_markdown"])
        emergency_detected = bool(out["emergency_detected"])
        emergency_message = str(out.get("emergency_message") or "")
        if emergency_detected and emergency_message:
            reply = f"{emergency_message}\n\n---\n\n{reply}"
        return ChatResponse(
            reply_markdown=reply,
            emergency_detected=emergency_detected,
            emergency_message=emergency_message,
            session_id=body.session_id,
        )
    except Exception as exc:  # noqa: BLE001 — surface useful API error
        if "RateLimitError" in str(exc) or "rate_limit" in str(exc).lower():
            raise HTTPException(
                status_code=429,
                detail=(
                    "The AI model is temporarily rate-limited. Please wait a few seconds and try again, "
                    "or set LLM_PROVIDER=ollama to use a local Ollama model."
                ),
            ) from exc
        raise HTTPException(
            status_code=500,
            detail={"error": str(exc), "trace": traceback.format_exc()},
        ) from exc


def run() -> None:
    import uvicorn

    uvicorn.run(
        "chatbot_assistant_api:app",
        host=settings.chatbot_api_host,
        port=int(settings.chatbot_api_port),
        reload=False,
    )


if __name__ == "__main__":
    run()
