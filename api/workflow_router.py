"""Step endpoints orchestrated by n8n."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter
from pydantic import BaseModel, Field

from services.workflow_steps import (
    get_history_digest,
    run_medical_knowledge,
    run_monitoring_and_finalize,
    run_recommendation,
    run_symptom_analyzer,
    scan_emergency,
)

router = APIRouter(prefix="/workflow", tags=["n8n-workflow"])


class SymptomsBody(BaseModel):
    symptoms: str = Field(..., min_length=1)


class UserBody(BaseModel):
    user_id: int = Field(..., ge=1)


class SymptomAnalyzerBody(BaseModel):
    symptoms: str = Field(..., min_length=1)
    emergency_hint: str = ""
    user_id: int = Field(..., ge=1)
    llm_provider: Optional[str] = None


class MedicalKnowledgeBody(BaseModel):
    symptoms: str = Field(..., min_length=1)
    symptom_analysis: str = Field(..., min_length=1)
    llm_provider: Optional[str] = None


class RecommendationBody(BaseModel):
    symptoms: str = Field(..., min_length=1)
    symptom_analysis: str = Field(..., min_length=1)
    medical_info: str = Field(..., min_length=1)
    llm_provider: Optional[str] = None


class MonitoringBody(BaseModel):
    user_id: int = Field(..., ge=1)
    symptoms: str = Field(..., min_length=1)
    symptom_analysis: str = Field(..., min_length=1)
    medical_info: str = Field(..., min_length=1)
    recommendations: str = Field(..., min_length=1)
    history_digest: str = ""
    emergency_detected: bool = False
    llm_provider: Optional[str] = None


@router.post("/emergency-scan")
def workflow_emergency_scan(body: SymptomsBody) -> dict:
    result = scan_emergency(body.symptoms)
    return {
        "emergency_detected": result.emergency_detected,
        "emergency_message": result.emergency_message,
        "emergency_hint": result.emergency_hint,
    }


@router.post("/history-digest")
def workflow_history_digest(body: UserBody) -> dict:
    return {"history_digest": get_history_digest(body.user_id)}


@router.post("/step/symptom-analyzer")
def workflow_symptom_analyzer(body: SymptomAnalyzerBody) -> dict:
    output = run_symptom_analyzer(
        body.symptoms,
        body.emergency_hint,
        body.llm_provider,
    )
    return {"step": "symptom_analyzer", "output": output}


@router.post("/step/medical-knowledge")
def workflow_medical_knowledge(body: MedicalKnowledgeBody) -> dict:
    output = run_medical_knowledge(
        body.symptoms,
        body.symptom_analysis,
        body.llm_provider,
    )
    return {"step": "medical_knowledge", "output": output}


@router.post("/step/recommendation")
def workflow_recommendation(body: RecommendationBody) -> dict:
    output = run_recommendation(
        body.symptoms,
        body.symptom_analysis,
        body.medical_info,
        body.llm_provider,
    )
    return {"step": "recommendation", "output": output}


@router.post("/step/monitoring")
def workflow_monitoring(body: MonitoringBody) -> dict:
    output, record_id = run_monitoring_and_finalize(
        user_id=body.user_id,
        symptoms=body.symptoms,
        symptom_analysis=body.symptom_analysis,
        medical_info=body.medical_info,
        recommendations=body.recommendations,
        history_digest=body.history_digest,
        emergency_detected=body.emergency_detected,
        llm_provider=body.llm_provider,
    )
    return {
        "step": "monitoring",
        "output": output,
        "record_id": record_id,
        "reply_markdown": output,
    }
