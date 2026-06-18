"""CrewAI task definitions — sequential handoff."""

from __future__ import annotations

from crewai import Task


def build_tasks(
    agents: dict[str, object],
    *,
    symptoms: str,
    user_id: int,
    emergency_hint: str,
    history_digest: str,
) -> list[Task]:
    t1 = Task(
        description=(
            f"User symptoms (lay language):\n{symptoms}\n\n"
            f"Emergency pre-scan note: {emergency_hint}\n\n"
            "Deliver a useful but concise symptom analysis:\n"
            "- Restate the user's main symptoms in plain language.\n"
            "- Explain what each symptom can commonly mean, without claiming certainty.\n"
            "- List possible causes: common possibilities and concerning possibilities.\n"
            "- Mention key factors that change interpretation: duration, fever, pain severity, "
            "dehydration, medicines, chronic illness, pregnancy, injury, and exposure history.\n"
            "- Classify severity level: mild | moderate | serious | emergency, with rationale.\n"
            "- List emergency warning signs.\n"
            "- Include 3 follow-up questions.\n"
            "- Explicit reminder: this is educational and not a substitute for professional evaluation.\n"
        ),
        expected_output="Concise structured symptom analysis with cautious, non-diagnostic wording.",
        agent=agents["symptom_analyzer"],
    )

    t2 = Task(
        description=(
            "Using the symptom analysis, provide compact medical education:\n"
            "- Explain likely body systems involved in simple language.\n"
            "- Explain common causes/mechanisms, such as infection, inflammation, allergy, "
            "strain, dehydration, stress, digestion, circulation, or nerve irritation when relevant.\n"
            "- Explain why symptoms can occur together when relevant.\n"
            "- Give safe home care ideas: rest, fluids, food, hygiene, monitoring, heat/cold, "
            "activity modification, and avoiding triggers.\n"
            "- Provide medicine-related information as non-prescriptive education only: broad OTC "
            "categories, cautions, and when to ask a pharmacist/clinician. Do not provide exact dosing.\n"
            "- Explain reassuring vs concerning changes over time.\n"
        ),
        expected_output="Compact educational explanation with symptom causes, mechanisms, self-care, and safety caveats.",
        agent=agents["medical_knowledge"],
        context=[t1],
    )

    t3 = Task(
        description=(
            "Using prior outputs, advise:\n"
            "- Whether short-term self-care may be reasonable or whether medical care is advised.\n"
            "- If doctor consultation is advised: timing (emergency / same day / urgent / routine).\n"
            "- Specialist type suggestions when appropriate.\n"
            "- What to monitor: temperature, pain level, breathing, hydration, "
            "rash spread, stool/urine changes, symptom duration, or other relevant signs.\n"
            "- Practical next steps for the next 24-48 hours when safe.\n"
            "- Preventive advice.\n"
        ),
        expected_output="Actionable, safety-first recommendations with disclaimers.",
        agent=agents["recommendation"],
        context=[t1, t2],
    )

    t4 = Task(
        description=(
            f"Authenticated user_id (integer): {user_id}\n"
            f"Original symptoms text:\n{symptoms}\n\n"
            f"Prior visit digest (may be empty):\n{history_digest}\n\n"
            "Produce a concise health tracking summary (trends, recurring themes as lay observations).\n"
            "Then call the tool `save_health_record` exactly once with:\n"
            "- user_id as given\n"
            "- symptoms_text = original symptoms\n"
            "- severity_hint extracted from analysis (mild|moderate|serious|unknown)\n"
            "- emergency_flag true if emergency pre-scan or analysis indicates emergency\n"
            "- symptom_analysis = distilled summary of Task 1\n"
            "- medical_info = distilled summary of Task 2\n"
            "- recommendations = distilled summary of Task 3\n"
            "- monitoring_summary = your longitudinal summary\n"
            "Finally, output a single consolidated user-facing report with sections:\n"
            "SYMPTOM_SUMMARY, WHAT_THE_SYMPTOMS_MAY_MEAN, POSSIBLE_CAUSES, SEVERITY, "
            "MEDICAL_EXPLANATION, REMEDIES_AND_SELF_CARE, MEDICINE_INFO, WHAT_TO_MONITOR, "
            "DOCTOR_CONSULTATION, EMERGENCY_WARNING, FOLLOW_UP_QUESTIONS, "
            "HEALTH_TRACKING_SUMMARY, DISCLAIMER.\n"
            "Keep each section concise: 2-4 bullets or short sentences. Do not diagnose, do not give "
            "exact medicine dosages, and do not claim certainty.\n"
        ),
        expected_output="Informative but concise final markdown report for the user + tool call completed.",
        agent=agents["monitoring"],
        context=[t1, t2, t3],
    )

    return [t1, t2, t3, t4]
