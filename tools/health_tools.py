"""CrewAI tools for health history persistence."""

from __future__ import annotations

import json
from typing import Type

from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from database import health_store


class SaveHealthRecordInput(BaseModel):
    user_id: int = Field(..., description="Authenticated user id as integer")
    symptoms_text: str = Field(..., description="Original symptoms text from the user")
    severity_hint: str = Field("", description="Severity: mild | moderate | serious | unknown")
    emergency_flag: bool = Field(False, description="True if emergency escalation applies")
    symptom_analysis: str = Field("", description="Concise symptom analysis from prior agent output")
    medical_info: str = Field("", description="Education-only medical context from prior agent")
    recommendations: str = Field("", description="Self-care vs doctor guidance from prior agent")
    monitoring_summary: str = Field(
        "",
        description="Progress / recurrence notes for the user (no diagnosis claims)",
    )


class SaveHealthRecordTool(BaseTool):
    name: str = "save_health_record"
    description: str = (
        "Persist a structured health interaction for the user. "
        "Call once per completed workflow with the fields you synthesized."
    )
    args_schema: Type[BaseModel] = SaveHealthRecordInput

    def _run(
        self,
        user_id: int,
        symptoms_text: str,
        severity_hint: str = "",
        emergency_flag: bool = False,
        symptom_analysis: str = "",
        medical_info: str = "",
        recommendations: str = "",
        monitoring_summary: str = "",
    ) -> str:
        rid = health_store.save_health_record(
            int(user_id),
            symptoms_text,
            severity_hint=severity_hint or None,
            emergency_flag=bool(emergency_flag),
            symptom_analysis=symptom_analysis or None,
            medical_info=medical_info or None,
            recommendations=recommendations or None,
            monitoring_summary=monitoring_summary or None,
            full_response=json.dumps(
                {
                    "symptom_analysis": symptom_analysis,
                    "medical_info": medical_info,
                    "recommendations": recommendations,
                    "monitoring_summary": monitoring_summary,
                }
            ),
        )
        return f"Saved health record id={rid} for user_id={user_id}."
