from datetime import date, datetime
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


class RegisterRequest(BaseModel):
    """用户注册请求。"""

    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=6, max_length=128)
    real_name: Optional[str] = Field(default=None, max_length=50)


class LoginRequest(BaseModel):
    """用户登录请求。"""

    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=6, max_length=128)


class AuthUser(BaseModel):
    """认证用户响应模型。"""

    id: int
    username: str
    real_name: Optional[str] = None
    role: str
    status: int
    created_at: datetime


class LoginResponse(BaseModel):
    """登录成功响应。"""

    access_token: str
    token_type: str = "bearer"
    expires_at: datetime
    user: AuthUser


class LogoutResponse(BaseModel):
    """登出响应。"""

    logged_out: bool


class UserCreateRequest(BaseModel):
    """管理员创建用户请求。"""

    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=6, max_length=128)
    real_name: Optional[str] = Field(default=None, max_length=50)
    role: str = Field(default="patient", min_length=3, max_length=20)
    status: int = Field(default=1, ge=0, le=1)


class UserUpdateRequest(BaseModel):
    """管理员更新用户请求。"""

    username: Optional[str] = Field(default=None, min_length=3, max_length=50)
    password: Optional[str] = Field(default=None, min_length=6, max_length=128)
    real_name: Optional[str] = Field(default=None, max_length=50)
    role: Optional[str] = Field(default=None, min_length=3, max_length=20)
    status: Optional[int] = Field(default=None, ge=0, le=1)


class UserInfo(BaseModel):
    """用户信息响应模型。"""

    id: int
    username: str
    real_name: Optional[str] = None
    role: str
    status: int
    last_login_time: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class MedicalRecordCreateRequest(BaseModel):
    """结构化病历创建请求。"""

    session_id: int
    chief_complaint: Optional[str] = Field(default=None, max_length=500)
    present_illness: Optional[str] = None
    past_history: Optional[str] = None
    allergy_history: Optional[str] = None
    medication_history: Optional[str] = None
    family_history: Optional[str] = None
    personal_history: Optional[str] = None
    marital_history: Optional[str] = Field(default=None, max_length=100)
    menstrual_history: Optional[str] = Field(default=None, max_length=255)
    physical_signs: Optional[str] = None
    symptom_summary: Optional[str] = None
    structured_json: dict[str, Any] = Field(default_factory=dict)
    data_source: Optional[str] = Field(default=None, max_length=50)
    record_status: str = Field(default="final", min_length=1, max_length=20)


class MedicalRecordUpdateRequest(BaseModel):
    """结构化病历更新请求。"""

    session_id: Optional[int] = None
    chief_complaint: Optional[str] = Field(default=None, max_length=500)
    present_illness: Optional[str] = None
    past_history: Optional[str] = None
    allergy_history: Optional[str] = None
    medication_history: Optional[str] = None
    family_history: Optional[str] = None
    personal_history: Optional[str] = None
    marital_history: Optional[str] = Field(default=None, max_length=100)
    menstrual_history: Optional[str] = Field(default=None, max_length=255)
    physical_signs: Optional[str] = None
    symptom_summary: Optional[str] = None
    structured_json: Optional[dict[str, Any]] = None
    data_source: Optional[str] = Field(default=None, max_length=50)
    record_status: Optional[str] = Field(default=None, min_length=1, max_length=20)


class MedicalRecordResponse(BaseModel):
    """结构化病历响应模型。"""

    id: int
    session_id: int
    user_id: int
    chief_complaint: Optional[str] = None
    present_illness: Optional[str] = None
    past_history: Optional[str] = None
    allergy_history: Optional[str] = None
    medication_history: Optional[str] = None
    family_history: Optional[str] = None
    personal_history: Optional[str] = None
    marital_history: Optional[str] = None
    menstrual_history: Optional[str] = None
    physical_signs: Optional[str] = None
    symptom_summary: Optional[str] = None
    structured_json: dict[str, Any] = Field(default_factory=dict)
    data_source: Optional[str] = None
    record_status: str
    created_at: datetime
    updated_at: datetime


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


class DiagnosisRecordCreateRequest(BaseModel):
    """诊断结果创建请求。"""

    session_id: int
    triage_summary: Optional[str] = None
    preliminary_diagnosis: Optional[str] = None
    possible_diseases: Optional[dict[str, Any]] = None
    diagnosis_basis: Optional[str] = None
    risk_level: Optional[str] = Field(default=None, max_length=20)
    review_comments: Optional[str] = None
    final_advice: Optional[str] = None
    markdown_report: Optional[str] = None
    structured_report: Optional[dict[str, Any]] = None
    reviewed_flag: int = Field(default=0, ge=0, le=1)


class DiagnosisRecordUpdateRequest(BaseModel):
    """诊断结果更新请求。"""

    session_id: Optional[int] = None
    triage_summary: Optional[str] = None
    preliminary_diagnosis: Optional[str] = None
    possible_diseases: Optional[dict[str, Any]] = None
    diagnosis_basis: Optional[str] = None
    risk_level: Optional[str] = Field(default=None, max_length=20)
    review_comments: Optional[str] = None
    final_advice: Optional[str] = None
    markdown_report: Optional[str] = None
    structured_report: Optional[dict[str, Any]] = None
    reviewed_flag: Optional[int] = Field(default=None, ge=0, le=1)


class DiagnosisRecordResponse(BaseModel):
    """诊断结果响应模型。"""

    id: int
    session_id: int
    triage_summary: Optional[str] = None
    preliminary_diagnosis: Optional[str] = None
    possible_diseases: Optional[dict[str, Any]] = None
    diagnosis_basis: Optional[str] = None
    risk_level: Optional[str] = None
    review_comments: Optional[str] = None
    final_advice: Optional[str] = None
    markdown_report: Optional[str] = None
    structured_report: Optional[dict[str, Any]] = None
    reviewed_flag: int
    created_at: datetime
    updated_at: datetime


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


class ReviewRecordCreateRequest(BaseModel):
    """审核结果创建请求。"""

    session_id: int
    risk_level: Optional[str] = Field(default=None, max_length=20)
    logic_consistency: Optional[str] = Field(default=None, max_length=20)
    safety_flags: list[str] = Field(default_factory=list)
    hallucination_flags: list[str] = Field(default_factory=list)
    review_comments: Optional[str] = None
    revised_advice: Optional[str] = None
    structured_payload: Optional[dict[str, Any]] = None


class ReviewRecordUpdateRequest(BaseModel):
    """审核结果更新请求。"""

    session_id: Optional[int] = None
    risk_level: Optional[str] = Field(default=None, max_length=20)
    logic_consistency: Optional[str] = Field(default=None, max_length=20)
    safety_flags: Optional[list[str]] = None
    hallucination_flags: Optional[list[str]] = None
    review_comments: Optional[str] = None
    revised_advice: Optional[str] = None
    structured_payload: Optional[dict[str, Any]] = None


class ReviewRecordResponse(BaseModel):
    """审核结果响应模型。"""

    id: int
    session_id: int
    risk_level: Optional[str] = None
    logic_consistency: Optional[str] = None
    safety_flags: list[str] = Field(default_factory=list)
    hallucination_flags: list[str] = Field(default_factory=list)
    review_comments: Optional[str] = None
    revised_advice: Optional[str] = None
    structured_payload: Optional[dict[str, Any]] = None
    created_at: datetime
    updated_at: datetime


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


class ReportRecordCreateRequest(BaseModel):
    """报告结果创建请求。"""

    session_id: int
    summary: Optional[str] = None
    key_findings: list[str] = Field(default_factory=list)
    risk_alerts: list[str] = Field(default_factory=list)
    recommended_plan: list[str] = Field(default_factory=list)
    follow_up: Optional[str] = None
    markdown_report: Optional[str] = None
    structured_record: Optional[dict[str, Any]] = None
    structured_payload: Optional[dict[str, Any]] = None


class ReportRecordUpdateRequest(BaseModel):
    """报告结果更新请求。"""

    session_id: Optional[int] = None
    summary: Optional[str] = None
    key_findings: Optional[list[str]] = None
    risk_alerts: Optional[list[str]] = None
    recommended_plan: Optional[list[str]] = None
    follow_up: Optional[str] = None
    markdown_report: Optional[str] = None
    structured_record: Optional[dict[str, Any]] = None
    structured_payload: Optional[dict[str, Any]] = None


class ReportRecordResponse(BaseModel):
    """报告结果响应模型。"""

    id: int
    session_id: int
    summary: Optional[str] = None
    key_findings: list[str] = Field(default_factory=list)
    risk_alerts: list[str] = Field(default_factory=list)
    recommended_plan: list[str] = Field(default_factory=list)
    follow_up: Optional[str] = None
    markdown_report: Optional[str] = None
    structured_record: Optional[dict[str, Any]] = None
    structured_payload: Optional[dict[str, Any]] = None
    created_at: datetime
    updated_at: datetime


class KnowledgeDocumentCreateRequest(BaseModel):
    """知识库文档创建请求。"""

    doc_no: Optional[str] = Field(default=None, min_length=1, max_length=64)
    title: str = Field(min_length=1, max_length=255)
    doc_type: str = Field(min_length=1, max_length=50)
    source_name: Optional[str] = Field(default=None, max_length=255)
    source_url: Optional[str] = Field(default=None, max_length=500)
    author_org: Optional[str] = Field(default=None, max_length=255)
    content_text: Optional[str] = None
    summary: Optional[str] = None
    version: Optional[str] = Field(default=None, max_length=50)
    effective_date: Optional[date] = None
    is_active: int = Field(default=1, ge=0, le=1)


class KnowledgeDocumentUpdateRequest(BaseModel):
    """知识库文档更新请求。"""

    doc_no: Optional[str] = Field(default=None, min_length=1, max_length=64)
    title: Optional[str] = Field(default=None, min_length=1, max_length=255)
    doc_type: Optional[str] = Field(default=None, min_length=1, max_length=50)
    source_name: Optional[str] = Field(default=None, max_length=255)
    source_url: Optional[str] = Field(default=None, max_length=500)
    author_org: Optional[str] = Field(default=None, max_length=255)
    content_text: Optional[str] = None
    summary: Optional[str] = None
    version: Optional[str] = Field(default=None, max_length=50)
    effective_date: Optional[date] = None
    is_active: Optional[int] = Field(default=None, ge=0, le=1)


class KnowledgeDocumentResponse(BaseModel):
    """知识库文档响应模型。"""

    id: int
    doc_no: str
    title: str
    doc_type: str
    source_name: Optional[str] = None
    source_url: Optional[str] = None
    author_org: Optional[str] = None
    content_text: Optional[str] = None
    summary: Optional[str] = None
    version: Optional[str] = None
    effective_date: Optional[date] = None
    vector_status: str
    chunk_count: int
    is_active: int
    created_at: datetime
    updated_at: datetime


class KnowledgeDocumentUploadResponse(BaseModel):
    """知识库文档上传并索引响应模型。"""

    job_id: str
    accepted_count: int
    document: KnowledgeDocumentResponse


class RagFilter(BaseModel):
    source_type: Optional[str] = None
    department: Optional[str] = None
    language: Optional[str] = None


class RagRetrieveRequest(BaseModel):
    query: str = Field(min_length=1, description="检索查询文本。")
    top_k: int = Field(default=5, ge=1, le=20, description="返回条数。")
    filters: Optional[RagFilter] = None


class RagChunkResult(BaseModel):
    source_id: str
    title: str
    section: str
    snippet: str
    score: float
    source_type: str
    published_at: Optional[str] = None


class RagRetrieveResponse(BaseModel):
    chunks: list[RagChunkResult] = Field(default_factory=list)


class RagDocumentCreate(BaseModel):
    source_id: Optional[str] = Field(default=None, description="外部文档唯一标识。")
    title: str = Field(min_length=1)
    content: str = Field(min_length=1)
    source_type: str = Field(min_length=1, description="文档类型，例如 guide/drug/manual/case。")
    department: Optional[str] = None
    language: Optional[str] = None
    source_name: Optional[str] = None
    source_url: Optional[str] = None
    author_org: Optional[str] = None
    version: Optional[str] = None
    effective_date: Optional[date] = None
    keywords: list[str] = Field(default_factory=list)


class RagIndexRequest(BaseModel):
    documents: list[RagDocumentCreate] = Field(min_length=1)
    embedding_model: Optional[str] = None
    namespace: Optional[str] = None
    chunk_size: int = Field(default=500, ge=100, le=2000)


class RagIndexResponse(BaseModel):
    job_id: str
    accepted_count: int
