"""Granular workflow steps invoked by n8n (one CrewAI agent task per HTTP call)."""

from __future__ import annotations

import re
from dataclasses import dataclass

from crewai import Crew, Task

from agents.definitions import build_agents
from database import health_store
from services.crew_service import _history_digest
from services.emergency_detector import detect_emergency, emergency_banner
from services.llm_factory import get_crew_llm


@dataclass
class EmergencyScanResult:
    emergency_detected: bool
    emergency_message: str
    emergency_hint: str


def scan_emergency(symptoms: str) -> EmergencyScanResult:
    emergency, _hits = detect_emergency(symptoms)
    hint = (
        emergency_banner()
        if emergency
        else "No deterministic emergency keywords matched; still evaluate clinically in narrative."
    )
    return EmergencyScanResult(
        emergency_detected=emergency,
        emergency_message=emergency_banner() if emergency else "",
        emergency_hint=hint,
    )


def get_history_digest(user_id: int) -> str:
    return _history_digest(user_id)


def _run_single_agent_step(
    agent_key: str,
    description: str,
    expected_output: str,
    llm_provider: str | None,
) -> str:
    llm = get_crew_llm(llm_provider)
    agents = build_agents(llm)
    agent = agents[agent_key]
    task = Task(
        description=description,
        expected_output=expected_output,
        agent=agent,
    )
    crew = Crew(agents=[agent], tasks=[task], verbose=False)
    return str(crew.kickoff()).strip()


def run_symptom_analyzer(
    symptoms: str,
    emergency_hint: str,
    llm_provider: str | None = None,
) -> str:
    description = (
        f"User symptoms (lay language):\n{symptoms.strip()}\n\n"
        f"Emergency pre-scan note: {emergency_hint}\n\n"
        "Deliver a useful but concise symptom analysis:\n"
        "- Restate the user's main symptoms in plain language.\n"
        "- Explain what each symptom can commonly mean, without claiming certainty.\n"
        "- List possible causes: common possibilities and concerning possibilities.\n"
        "- Classify severity level: mild | moderate | serious | emergency, with rationale.\n"
        "- List emergency warning signs.\n"
        "- Include 3 follow-up questions.\n"
        "- Explicit reminder: this is educational and not a substitute for professional evaluation.\n"
    )
    return _run_single_agent_step(
        "symptom_analyzer",
        description,
        "Concise structured symptom analysis with cautious, non-diagnostic wording.",
        llm_provider,
    )


def run_medical_knowledge(
    symptoms: str,
    symptom_analysis: str,
    llm_provider: str | None = None,
) -> str:
    description = (
        f"User symptoms:\n{symptoms.strip()}\n\n"
        f"Prior symptom analysis:\n{symptom_analysis}\n\n"
        "Using the symptom analysis, provide compact medical education:\n"
        "- Explain likely body systems involved in simple language.\n"
        "- Explain common causes/mechanisms when relevant.\n"
        "- Give safe home care ideas.\n"
        "- Provide medicine-related information as non-prescriptive education only. "
        "Do not provide exact dosing.\n"
        "- Explain reassuring vs concerning changes over time.\n"
    )
    return _run_single_agent_step(
        "medical_knowledge",
        description,
        "Compact educational explanation with self-care and safety caveats.",
        llm_provider,
    )


def run_recommendation(
    symptoms: str,
    symptom_analysis: str,
    medical_info: str,
    llm_provider: str | None = None,
) -> str:
    description = (
        f"User symptoms:\n{symptoms.strip()}\n\n"
        f"Symptom analysis:\n{symptom_analysis}\n\n"
        f"Medical education:\n{medical_info}\n\n"
        "Using prior outputs, advise:\n"
        "- Whether short-term self-care may be reasonable or whether medical care is advised.\n"
        "- If doctor consultation is advised: timing (emergency / same day / urgent / routine).\n"
        "- Specialist type suggestions when appropriate.\n"
        "- What to monitor over the next 24-48 hours.\n"
        "- Preventive advice.\n"
    )
    return _run_single_agent_step(
        "recommendation",
        description,
        "Actionable, safety-first recommendations with disclaimers.",
        llm_provider,
    )


def _guess_severity(symptom_analysis: str) -> str:
    text = symptom_analysis.lower()
    for level in ("emergency", "serious", "moderate", "mild"):
        if re.search(rf"\b{level}\b", text):
            return level
    return "unknown"


def run_monitoring_and_finalize(
    *,
    user_id: int,
    symptoms: str,
    symptom_analysis: str,
    medical_info: str,
    recommendations: str,
    history_digest: str,
    emergency_detected: bool,
    llm_provider: str | None = None,
) -> tuple[str, int]:
    description = (
        f"Authenticated user_id (integer): {user_id}\n"
        f"Original symptoms text:\n{symptoms.strip()}\n\n"
        f"Prior visit digest:\n{history_digest}\n\n"
        f"Symptom analysis:\n{symptom_analysis}\n\n"
        f"Medical education:\n{medical_info}\n\n"
        f"Recommendations:\n{recommendations}\n\n"
        "Produce a concise health tracking summary (trends, recurring themes as lay observations).\n"
        "Then output a single consolidated user-facing report with sections:\n"
        "SYMPTOM_SUMMARY, WHAT_THE_SYMPTOMS_MAY_MEAN, POSSIBLE_CAUSES, SEVERITY, "
        "MEDICAL_EXPLANATION, REMEDIES_AND_SELF_CARE, MEDICINE_INFO, WHAT_TO_MONITOR, "
        "DOCTOR_CONSULTATION, EMERGENCY_WARNING, FOLLOW_UP_QUESTIONS, "
        "HEALTH_TRACKING_SUMMARY, DISCLAIMER.\n"
        "Keep each section concise. Do not diagnose or give exact medicine dosages.\n"
    )
    output = _run_single_agent_step(
        "monitoring",
        description,
        "Informative but concise final markdown report for the user.",
        llm_provider,
    )
    severity = _guess_severity(symptom_analysis)
    record_id = health_store.save_health_record(
        int(user_id),
        symptoms.strip(),
        severity_hint=severity,
        emergency_flag=emergency_detected,
        symptom_analysis=symptom_analysis[:4000],
        medical_info=medical_info[:4000],
        recommendations=recommendations[:4000],
        monitoring_summary=output[:2000],
        full_response=output,
    )
    return output, record_id
