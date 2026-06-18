"""LangChain + CrewAI orchestration for the healthcare assistant."""

from __future__ import annotations

import json
from dataclasses import dataclass
from urllib.error import URLError
from urllib.request import Request, urlopen

from crewai import Crew, Process

from agents.definitions import build_agents
from config import settings
from database import health_store
from services.emergency_detector import detect_emergency, emergency_banner
from services.llm_factory import get_crew_llm
from tasks.definitions import build_tasks




@dataclass
class CrewRunResult:
    raw_markdown: str
    emergency_detected: bool
    emergency_message: str


def _history_digest(user_id: int) -> str:
    rows = health_store.list_records_for_user(user_id, limit=5)
    if not rows:
        return "No prior stored visits."
    lines = []
    for r in rows:
        flag = " [EMERGENCY FLAG]" if r.get("emergency_flag") else ""
        lines.append(
            f"- {r['created_at']}: {r['symptoms_text'][:120]}... sev={r.get('severity_hint')}{flag}"
        )
    lines.append("Recurring terms: " + health_store.recurring_symptom_summary(user_id))
    return "\n".join(lines)


def _run_ollama_fast(symptoms: str, user_id: int, emergency: bool, emergency_hint: str) -> CrewRunResult:
    prompt = f"""
You are a cautious educational healthcare assistant. Do not diagnose.

User symptoms or question:
{symptoms.strip()}

Emergency pre-scan note:
{emergency_hint}

Write a short markdown answer with these sections:
SUMMARY, POSSIBLE_CAUSES, SELF_CARE, WHEN_TO_SEE_A_DOCTOR, WARNING_SIGNS, DISCLAIMER.

Rules:
- Use simple language.
- Keep the whole answer under 250 words.
- Do not give exact medicine dosages.
- Tell the user to seek urgent/emergency care for red flags.
- Include that this is educational and not a substitute for a clinician.
""".strip()
    payload = {
        "model": settings.ollama_model,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": 0.2, "num_predict": 350},
    }
    url = settings.ollama_base_url.rstrip("/") + "/api/generate"
    request = Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=240) as response:
            data = json.loads(response.read().decode("utf-8"))
    except TimeoutError as exc:
        raise RuntimeError("Ollama took too long to respond. Try a shorter question or a smaller model.") from exc
    except URLError as exc:
        raise RuntimeError(
            "Could not reach Ollama. Make sure Ollama is running at "
            f"{settings.ollama_base_url}."
        ) from exc

    text = str(data.get("response") or "").strip()
    if not text:
        raise RuntimeError("Ollama returned an empty response.")

    health_store.save_health_record(
        int(user_id),
        symptoms.strip(),
        severity_hint="unknown",
        emergency_flag=emergency,
        symptom_analysis=text[:1000],
        medical_info=None,
        recommendations=None,
        monitoring_summary="Saved from Ollama fast local response.",
        full_response=text,
    )
    return CrewRunResult(
        raw_markdown=text,
        emergency_detected=emergency,
        emergency_message=emergency_banner() if emergency else "",
    )


def run_healthcare_crew(
    symptoms: str, user_id: int, llm_provider: str | None = None
) -> CrewRunResult:
    emergency, _hits = detect_emergency(symptoms)
    emergency_hint = (
        emergency_banner()
        if emergency
        else "No deterministic emergency keywords matched; still evaluate clinically in narrative."
    )

    if (llm_provider or settings.llm_provider).strip().lower() == "ollama":
        return _run_ollama_fast(symptoms, user_id, emergency, emergency_hint)

    llm = get_crew_llm(llm_provider)
    agents = build_agents(llm)
    tasks = build_tasks(
        agents,
        symptoms=symptoms.strip(),
        user_id=int(user_id),
        emergency_hint=emergency_hint,
        history_digest=_history_digest(user_id),
    )

    crew = Crew(
        agents=list(agents.values()),
        tasks=tasks,
        process=Process.sequential,
        verbose=False,
    )

    before_max = health_store.max_record_id_for_user(int(user_id))
    result = crew.kickoff()
    text = str(result)
    after_max = health_store.max_record_id_for_user(int(user_id))
    if after_max == before_max:
        health_store.save_health_record(
            int(user_id),
            symptoms.strip(),
            severity_hint="unknown",
            emergency_flag=emergency,
            symptom_analysis=None,
            medical_info=None,
            recommendations=None,
            monitoring_summary="Auto-saved: agent tool was not invoked; see full_response.",
            full_response=text,
        )
    return CrewRunResult(
        raw_markdown=text,
        emergency_detected=emergency,
        emergency_message=emergency_banner() if emergency else "",
    )
