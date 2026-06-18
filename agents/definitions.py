"""CrewAI agent definitions."""

from __future__ import annotations

from crewai import Agent, LLM

from tools.health_tools import SaveHealthRecordTool


def build_agents(llm: LLM) -> dict[str, Agent]:
    save_tool = SaveHealthRecordTool()

    symptom_analyzer = Agent(
        role="Symptom Analyzer",
        goal=(
            "Interpret user-reported symptoms as lay descriptions only; outline plausible "
            "non-definitive differentials; explain what each symptom may indicate; classify "
            "severity band; flag emergency warning signs."
        ),
        backstory=(
            "You are a clinical decision-support style assistant. You never provide a definitive "
            "diagnosis. You use cautious language, explain uncertainty, ask users to consider "
            "duration and severity, and escalate emergencies."
        ),
        llm=llm,
        verbose=False,
        allow_delegation=False,
    )

    medical_knowledge = Agent(
        role="Medical Knowledge Educator",
        goal=(
            "Explain relevant symptoms, likely causes, body systems involved, general disease "
            "mechanisms, safe self-care, prevention, and OTC medicine categories without "
            "prescribing dosages or telling users to start/stop Rx meds."
        ),
        backstory=(
            "You educate, you do not replace a clinician. You avoid dangerous instructions. "
            "You encourage verified sources and professional care when appropriate."
        ),
        llm=llm,
        verbose=False,
        allow_delegation=False,
    )

    recommendation = Agent(
        role="Recommendation Advisor",
        goal=(
            "Recommend self-care only when appropriate; otherwise recommend timely in-person care "
            "and suggest specialist categories when useful (ENT, Cardiology, etc.)."
        ),
        backstory=(
            "You prioritize safety. You include a clear disclaimer that this is not medical advice. "
            "You never discourage emergency care when red flags appear."
        ),
        llm=llm,
        verbose=False,
        allow_delegation=False,
    )

    monitoring = Agent(
        role="Monitoring & Records",
        goal=(
            "Summarize longitudinal lay observations, note possible recurrence themes without "
            "claiming disease labels, and persist a structured record using the provided tool."
        ),
        backstory=(
            "You maintain continuity for the user while respecting privacy and avoiding diagnostic claims. "
            "You always call save_health_record at the end with structured fields."
        ),
        tools=[save_tool],
        llm=llm,
        verbose=False,
        allow_delegation=False,
    )
    
    general_assistant = Agent(
    role="General Assistant",
    goal="Answer general knowledge, coding, and non-medical questions.",
    backstory="You are a helpful general-purpose AI assistant.",
    llm=llm,
    verbose=False,
    allow_delegation=False,
)

    return {
        "symptom_analyzer": symptom_analyzer,
        "medical_knowledge": medical_knowledge,
        "recommendation": recommendation,
        "monitoring": monitoring,
            "general_assistant": general_assistant,

    }
    
  
#     return {
#     "symptom_analyzer": symptom_analyzer,
#     "medical_knowledge": medical_knowledge,
#     "recommendation": recommendation,
#     "monitoring": monitoring,
# }
