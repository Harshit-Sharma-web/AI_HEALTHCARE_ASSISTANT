"""Deterministic emergency keyword detection — complements LLM analysis."""

from __future__ import annotations

import re

_EMERGENCY_PATTERNS = [
    r"\bchest\s+pain\b",
    r"\bcan'?t\s+breathe\b|\bshortness\s+of\s+breath\b|\bsevere\s+breath\w*\b",
    r"\bstroke\b|\bface\s+drooping\b|\bslurred\s+speech\b",
    r"\bloss\s+of\s+consciousness\b|\bpassed\s+out\b|\bfainting\b",
    r"\bsevere\s+bleeding\b|\buncontrolled\s+bleeding\b",
    r"\bsevere\s+abdominal\s+pain\b",
    r"\bsuicid\w*\b|\bself[- ]harm\b",
    r"\bblue\s+lips\b|\bturning\s+blue\b",
    r"\bhigh\s+fever\b.*\bseizure\b|\bfebrile\s+seizure\b",
]


def detect_emergency(symptoms_text: str) -> tuple[bool, list[str]]:
    text = symptoms_text.lower()
    hits: list[str] = []
    for pat in _EMERGENCY_PATTERNS:
        if re.search(pat, text, re.IGNORECASE):
            hits.append(pat)
    return bool(hits), hits


def emergency_banner() -> str:
    return (
        "**Possible medical emergency detected.** "
        "Call your local emergency number immediately (for example, 911 in the US) "
        "or go to the nearest emergency department. "
        "This assistant cannot diagnose or triage emergencies."
    )
