from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field

try:
    # Pydantic v2
    from pydantic import ConfigDict  # type: ignore
except Exception:  # pragma: no cover
    ConfigDict = None  # type: ignore


class CaseBase(BaseModel):
    title: str
    description: Optional[str] = None
    user_id: Optional[int] = None


class CaseCreate(CaseBase):
    """Payload for creating or updating a case."""


class Case(CaseBase):
    id: int

    # Pydantic v2 uses `from_attributes`; v1 used `orm_mode`.
    if ConfigDict is not None:
        model_config = ConfigDict(from_attributes=True)
    else:  # pragma: no cover
        class Config:
            orm_mode = True


class MessageCreate(BaseModel):
    role: str  # e.g. "user" or "assistant"
    content: str


class Message(MessageCreate):
    id: int
    created_at: datetime


class RunResult(BaseModel):
    intake: list[str]
    differentials: list[str]
    next_steps: list[str]
    risk_flags: list[str]
    disclaimer: str


class RunStatus(str, Enum):
    queued = "queued"
    running = "running"
    succeeded = "succeeded"
    failed = "failed"


class RunCreateRequest(BaseModel):
    # Placeholder for future extensibility (e.g., mode, language, parameters).
    # Keep optional so the client can omit the body for now.
    note: Optional[str] = None


class RunCreated(BaseModel):
    run_id: str


class RunRecord(BaseModel):
    run_id: str
    status: RunStatus
    created_at: datetime
    finished_at: Optional[datetime] = None
    error: Optional[str] = None
    output: Optional[RunResult] = None


class RunSummary(BaseModel):
    run_id: str
    status: RunStatus
    created_at: datetime
    finished_at: Optional[datetime] = None


class TriageRequest(BaseModel):
    patient_input: str = Field(min_length=1, description="Raw patient natural language input.")
    language: str = "zh-CN"
    case_id: int


class TriageSymptom(BaseModel):
    name: str
    duration: Optional[str] = None
    severity: Optional[str] = None


class TriageResult(BaseModel):
    chief_complaint: str
    symptoms: list[TriageSymptom] = Field(default_factory=list)
    risk_level: str = Field(description="low|medium|high|emergency")
    recommended_department: Optional[str] = None
    missing_information: list[str] = Field(default_factory=list)
    triage_notes: str


class TriageResponse(BaseModel):
    framework: str
    agent_name: str
    result: TriageResult


class TriageRunResponse(BaseModel):
    case_id: int
    consultation_record_id: int
    medical_record_id: int
    agent_execution_log_id: int
    triage: TriageResponse
    created_at: datetime


class DiagnosisRequest(BaseModel):
    case_id: int
    patient_input: str = Field(min_length=1, description="Patient text for diagnosis context.")
    language: str = "zh-CN"


class DiagnosisDisease(BaseModel):
    name: str
    probability: str
    reason: str


class DiagnosisResult(BaseModel):
    preliminary_diagnosis: str
    possible_diseases: list[DiagnosisDisease] = Field(default_factory=list)
    diagnosis_basis: list[str] = Field(default_factory=list)
    risk_level: str = Field(description="low|medium|high|emergency")
    next_steps: list[str] = Field(default_factory=list)
    medical_advice: str


class DiagnosisResponse(BaseModel):
    framework: str
    agent_name: str
    result: DiagnosisResult


class DiagnosisRunResponse(BaseModel):
    case_id: int
    diagnosis_result_id: int
    consultation_record_id: int
    agent_execution_log_id: int
    diagnosis: DiagnosisResponse
    created_at: datetime


class ReviewRequest(BaseModel):
    case_id: int
    review_input: str = Field(min_length=1, description="Review requirement or focus from user.")
    language: str = "zh-CN"


class ReviewResult(BaseModel):
    risk_level: str = Field(description="low|medium|high|emergency")
    logic_consistency: str = Field(description="pass|warn|fail")
    safety_flags: list[str] = Field(default_factory=list)
    hallucination_flags: list[str] = Field(default_factory=list)
    review_comments: str
    revised_advice: str


class ReviewResponse(BaseModel):
    framework: str
    agent_name: str
    result: ReviewResult


class ReviewRunResponse(BaseModel):
    case_id: int
    diagnosis_result_id: int
    consultation_record_id: int
    agent_execution_log_id: int
    review: ReviewResponse
    created_at: datetime


class ReportRequest(BaseModel):
    case_id: int
    report_input: str = Field(min_length=1, description="Report generation requirement from user.")
    language: str = "zh-CN"


class ReportResult(BaseModel):
    summary: str
    key_findings: list[str] = Field(default_factory=list)
    risk_alerts: list[str] = Field(default_factory=list)
    recommended_plan: list[str] = Field(default_factory=list)
    follow_up: str
    markdown_report: str
    structured_record: dict[str, Any] = Field(default_factory=dict)


class ReportResponse(BaseModel):
    framework: str
    agent_name: str
    result: ReportResult


class ReportRunResponse(BaseModel):
    case_id: int
    diagnosis_result_id: int
    medical_record_id: int
    consultation_record_id: int
    agent_execution_log_id: int
    report: ReportResponse
    created_at: datetime
