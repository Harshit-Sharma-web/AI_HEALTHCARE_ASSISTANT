"""Invoke the healthcare pipeline via n8n webhook."""

from __future__ import annotations

from typing import Any, Optional

import requests

from config import settings


class N8nWorkflowError(RuntimeError):
    pass


def invoke_n8n_workflow(
    symptoms: str,
    user_id: int,
    llm_provider: Optional[str] = None,
    session_id: Optional[str] = None,
    timeout: int = 600,
) -> dict[str, Any]:
    url = settings.n8n_webhook_url.strip()
    if not url:
        raise N8nWorkflowError(
            "N8N_WEBHOOK_URL is not set. Start n8n and import n8n/healthcare_assistant_workflow.json."
        )

    payload = {
        "user_id": int(user_id),
        "message": symptoms.strip(),
        "llm_provider": (llm_provider or settings.llm_provider).strip().lower(),
        "session_id": session_id,
    }
    try:
        response = requests.post(url, json=payload, timeout=timeout)
    except requests.RequestException as exc:
        raise N8nWorkflowError(
            f"Could not reach n8n at {url}. Is n8n running? ({exc})"
        ) from exc

    if response.status_code >= 400:
        raise N8nWorkflowError(
            f"n8n workflow failed ({response.status_code}): {response.text[:500]}"
        )

    try:
        data = response.json()
    except ValueError as exc:
        raise N8nWorkflowError("n8n returned non-JSON response.") from exc

    if isinstance(data, list) and data:
        data = data[0]

    if isinstance(data, dict) and "reply_markdown" in data:
        return data

    # n8n Respond to Webhook may wrap payload
    if isinstance(data, dict) and isinstance(data.get("data"), dict):
        return data["data"]

    raise N8nWorkflowError(f"Unexpected n8n response shape: {data!r}")
