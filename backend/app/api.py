from datetime import date, datetime
from typing import Optional
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile

from .auth import get_admin_user, get_current_user
from .contracts import ApiEnvelope, ApiError, ApiFieldViolation, ApiMeta
from .medical_record import StructuredMedicalRecord, build_medical_record_example
from .schemas import (
    AuthUser,
    Case,
    CaseCreate,
    DiagnosisRecordCreateRequest,
    DiagnosisRecordResponse,
    DiagnosisRecordUpdateRequest,
    DiagnosisRequest,
    DiagnosisRunResponse,
    LoginRequest,
    LoginResponse,
    LogoutResponse,
    KnowledgeDocumentCreateRequest,
    KnowledgeDocumentResponse,
    KnowledgeDocumentUploadResponse,
    KnowledgeDocumentUpdateRequest,
    Message,
    MessageCreate,
    MedicalRecordCreateRequest,
    MedicalRecordResponse,
    MedicalRecordUpdateRequest,
    RagIndexRequest,
    RagIndexResponse,
    RagRetrieveRequest,
    RagRetrieveResponse,
    RunCreateRequest,
    RunCreated,
    RunRecord,
    RunSummary,
    ReportRecordCreateRequest,
    ReportRecordResponse,
    ReportRecordUpdateRequest,
    ReportRequest,
    ReportRunResponse,
    RegisterRequest,
    ReviewRecordCreateRequest,
    ReviewRecordResponse,
    ReviewRecordUpdateRequest,
    ReviewRequest,
    ReviewRunResponse,
    TriageRequest,
    TriageRunResponse,
    UserCreateRequest,
    UserInfo,
    UserUpdateRequest,
)
from .services.auth_service import AuthService, AuthenticatedUser
from .services.diagnosis_record_service import DiagnosisRecordService
from .services.diagnosis_service import DiagnosisService
from .services.knowledge_document_service import KnowledgeDocumentService
from .services.medical_record_service import MedicalRecordService
from .services.rag_service import RagService
from .services.report_record_service import ReportRecordService
from .services.report_service import ReportService
from .services.review_record_service import ReviewRecordService
from .services.review_service import ReviewService
from .services.run_service import RunService
from .services.triage_service import TriageService
from .services.user_service import UserService
from .store import store

router = APIRouter()


def get_auth_service() -> AuthService:
    return AuthService()


def get_triage_service() -> TriageService:
    return TriageService(deepseek_repository=None, triage_repository=None)


def get_diagnosis_service() -> DiagnosisService:
    return DiagnosisService(
        diagnosis_model_repository=None,
        diagnosis_repository=None,
        triage_repository=None,
    )


def get_diagnosis_record_service() -> DiagnosisRecordService:
    return DiagnosisRecordService()


def get_review_service() -> ReviewService:
    return ReviewService(
        review_model_repository=None,
        review_repository=None,
        diagnosis_repository=None,
    )


def get_review_record_service() -> ReviewRecordService:
    return ReviewRecordService()


def get_report_service() -> ReportService:
    return ReportService(
        report_model_repository=None,
        report_repository=None,
        triage_repository=None,
        diagnosis_repository=None,
        review_repository=None,
    )


def get_report_record_service() -> ReportRecordService:
    return ReportRecordService()


def get_run_service() -> RunService:
    return RunService(case_store=store)


def get_rag_service() -> RagService:
    return RagService(rag_repository=None)


def get_user_service() -> UserService:
    return UserService()


def get_medical_record_service() -> MedicalRecordService:
    return MedicalRecordService()


def get_knowledge_document_service() -> KnowledgeDocumentService:
    return KnowledgeDocumentService()


@router.post("/auth/register", response_model=AuthUser, status_code=201)
def register(payload: RegisterRequest) -> AuthUser:
    """用户注册接口。"""
    service = get_auth_service()
    try:
        return service.register(payload)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/auth/login", response_model=LoginResponse)
def login(payload: LoginRequest) -> LoginResponse:
    """用户登录接口。"""
    service = get_auth_service()
    try:
        return service.login(payload)
    except PermissionError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc


@router.post("/auth/logout", response_model=LogoutResponse)
def logout(
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> LogoutResponse:
    """用户登出接口。"""
    service = get_auth_service()
    return service.logout(token_jti=current_user.token_jti)


@router.get("/auth/me", response_model=AuthUser)
def get_me(current_user: AuthenticatedUser = Depends(get_current_user)) -> AuthUser:
    """获取当前登录用户信息。"""
    service = get_auth_service()
    return service.get_current_user(user_id=current_user.id)


@router.post("/users", response_model=UserInfo, status_code=201)
def create_user(
    payload: UserCreateRequest,
    _: AuthenticatedUser = Depends(get_admin_user),
) -> UserInfo:
    """管理员创建用户。"""
    service = get_user_service()
    try:
        return service.create_user(payload)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/users", response_model=list[UserInfo])
def list_users(_: AuthenticatedUser = Depends(get_admin_user)) -> list[UserInfo]:
    """管理员查询用户列表。"""
    service = get_user_service()
    return service.list_users()


@router.get("/users/{user_id}", response_model=UserInfo)
def get_user_by_id(user_id: int, _: AuthenticatedUser = Depends(get_admin_user)) -> UserInfo:
    """管理员按 ID 查询用户。"""
    service = get_user_service()
    user = service.get_user(user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.put("/users/{user_id}", response_model=UserInfo)
def update_user(
    user_id: int,
    payload: UserUpdateRequest,
    _: AuthenticatedUser = Depends(get_admin_user),
) -> UserInfo:
    """管理员按 ID 更新用户。"""
    service = get_user_service()
    try:
        user = service.update_user(user_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.delete("/users/{user_id}")
def delete_user(user_id: int, _: AuthenticatedUser = Depends(get_admin_user)) -> dict[str, bool]:
    """管理员按 ID 删除用户。"""
    service = get_user_service()
    deleted = service.delete_user(user_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="User not found")
    return {"deleted": True}


@router.post("/knowledge/documents", response_model=KnowledgeDocumentResponse, status_code=201)
def create_knowledge_document(
    payload: KnowledgeDocumentCreateRequest,
    _: AuthenticatedUser = Depends(get_current_user),
) -> KnowledgeDocumentResponse:
    """创建知识库文档。"""
    service = get_knowledge_document_service()
    try:
        return service.create_document(payload)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post(
    "/knowledge/documents/upload",
    response_model=KnowledgeDocumentUploadResponse,
    status_code=201,
)
async def upload_knowledge_document(
    file: UploadFile = File(...),
    doc_no: Optional[str] = Form(default=None),
    title: Optional[str] = Form(default=None),
    doc_type: Optional[str] = Form(default=None),
    department: Optional[str] = Form(default=None),
    language: Optional[str] = Form(default=None),
    source_name: Optional[str] = Form(default=None),
    source_url: Optional[str] = Form(default=None),
    author_org: Optional[str] = Form(default=None),
    version: Optional[str] = Form(default=None),
    effective_date: Optional[date] = Form(default=None),
    keywords: Optional[str] = Form(default=None),
    namespace: Optional[str] = Form(default=None),
    chunk_size: int = Form(default=500, ge=100, le=2000),
    embedding_model: Optional[str] = Form(default=None),
    _: AuthenticatedUser = Depends(get_current_user),
) -> KnowledgeDocumentUploadResponse:
    """上传文本文件并自动入库向量索引。"""
    content = await file.read()
    parsed_keywords: list[str] = []
    if keywords:
        parsed_keywords = [item.strip() for item in keywords.split(",") if item.strip()]

    service = get_knowledge_document_service()
    try:
        return service.upload_and_index_document(
            filename=file.filename or "upload.txt",
            content=content,
            doc_no=doc_no,
            title=title,
            doc_type=doc_type,
            department=department,
            language=language,
            source_name=source_name,
            source_url=source_url,
            author_org=author_org,
            version=version,
            effective_date=effective_date,
            keywords=parsed_keywords,
            namespace=namespace,
            chunk_size=chunk_size,
            embedding_model=embedding_model,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/knowledge/documents", response_model=list[KnowledgeDocumentResponse])
def list_knowledge_documents(
    _: AuthenticatedUser = Depends(get_current_user),
) -> list[KnowledgeDocumentResponse]:
    """查询知识库文档列表。"""
    service = get_knowledge_document_service()
    return service.list_documents()


@router.get("/knowledge/documents/{document_id}", response_model=KnowledgeDocumentResponse)
def get_knowledge_document(
    document_id: int,
    _: AuthenticatedUser = Depends(get_current_user),
) -> KnowledgeDocumentResponse:
    """按 ID 查询知识库文档。"""
    service = get_knowledge_document_service()
    result = service.get_document(document_id=document_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Knowledge document not found")
    return result


@router.put("/knowledge/documents/{document_id}", response_model=KnowledgeDocumentResponse)
def update_knowledge_document(
    document_id: int,
    payload: KnowledgeDocumentUpdateRequest,
    _: AuthenticatedUser = Depends(get_current_user),
) -> KnowledgeDocumentResponse:
    """按 ID 更新知识库文档。"""
    service = get_knowledge_document_service()
    try:
        result = service.update_document(document_id=document_id, payload=payload)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if result is None:
        raise HTTPException(status_code=404, detail="Knowledge document not found")
    return result


@router.delete("/knowledge/documents/{document_id}")
def delete_knowledge_document(
    document_id: int,
    _: AuthenticatedUser = Depends(get_current_user),
) -> dict[str, bool]:
    """按 ID 删除知识库文档。"""
    service = get_knowledge_document_service()
    deleted = service.delete_document(document_id=document_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Knowledge document not found")
    return {"deleted": True}


@router.post("/medical-records", response_model=MedicalRecordResponse, status_code=201)
def create_medical_record(
    payload: MedicalRecordCreateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> MedicalRecordResponse:
    """创建结构化病历。"""
    service = get_medical_record_service()
    result = service.create_record(user_id=current_user.id, payload=payload)
    if result is None:
        raise HTTPException(status_code=404, detail="Medical record session not found")
    return result


@router.get("/medical-records", response_model=list[MedicalRecordResponse])
def list_medical_records(
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> list[MedicalRecordResponse]:
    """查询结构化病历列表。"""
    service = get_medical_record_service()
    return service.list_records(user_id=current_user.id)


@router.get("/medical-records/{record_id}", response_model=MedicalRecordResponse)
def get_medical_record(
    record_id: int,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> MedicalRecordResponse:
    """按 ID 查询结构化病历。"""
    service = get_medical_record_service()
    result = service.get_record(record_id=record_id, user_id=current_user.id)
    if result is None:
        raise HTTPException(status_code=404, detail="Medical record not found")
    return result


@router.put("/medical-records/{record_id}", response_model=MedicalRecordResponse)
def update_medical_record(
    record_id: int,
    payload: MedicalRecordUpdateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> MedicalRecordResponse:
    """按 ID 更新结构化病历。"""
    service = get_medical_record_service()
    result = service.update_record(
        record_id=record_id,
        user_id=current_user.id,
        payload=payload,
    )
    if result is None:
        raise HTTPException(status_code=404, detail="Medical record not found")
    return result


@router.delete("/medical-records/{record_id}")
def delete_medical_record(
    record_id: int,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> dict[str, bool]:
    """按 ID 删除结构化病历。"""
    service = get_medical_record_service()
    deleted = service.delete_record(record_id=record_id, user_id=current_user.id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Medical record not found")
    return {"deleted": True}


@router.post("/diagnoses", response_model=DiagnosisRecordResponse, status_code=201)
def create_diagnosis_record(
    payload: DiagnosisRecordCreateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> DiagnosisRecordResponse:
    """创建诊断结果历史。"""
    service = get_diagnosis_record_service()
    result = service.create_record(user_id=current_user.id, payload=payload)
    if result is None:
        raise HTTPException(status_code=404, detail="Diagnosis session not found")
    return result


@router.get("/diagnoses", response_model=list[DiagnosisRecordResponse])
def list_diagnosis_records(
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> list[DiagnosisRecordResponse]:
    """查询诊断结果历史列表。"""
    service = get_diagnosis_record_service()
    return service.list_records(user_id=current_user.id)


@router.get("/diagnoses/{diagnosis_id}", response_model=DiagnosisRecordResponse)
def get_diagnosis_record(
    diagnosis_id: int,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> DiagnosisRecordResponse:
    """按 ID 查询诊断结果历史。"""
    service = get_diagnosis_record_service()
    result = service.get_record(record_id=diagnosis_id, user_id=current_user.id)
    if result is None:
        raise HTTPException(status_code=404, detail="Diagnosis record not found")
    return result


@router.put("/diagnoses/{diagnosis_id}", response_model=DiagnosisRecordResponse)
def update_diagnosis_record(
    diagnosis_id: int,
    payload: DiagnosisRecordUpdateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> DiagnosisRecordResponse:
    """按 ID 更新诊断结果历史。"""
    service = get_diagnosis_record_service()
    result = service.update_record(
        record_id=diagnosis_id,
        user_id=current_user.id,
        payload=payload,
    )
    if result is None:
        raise HTTPException(status_code=404, detail="Diagnosis record not found")
    return result


@router.delete("/diagnoses/{diagnosis_id}")
def delete_diagnosis_record(
    diagnosis_id: int,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> dict[str, bool]:
    """按 ID 删除诊断结果历史。"""
    service = get_diagnosis_record_service()
    deleted = service.delete_record(record_id=diagnosis_id, user_id=current_user.id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Diagnosis record not found")
    return {"deleted": True}


@router.post("/reviews", response_model=ReviewRecordResponse, status_code=201)
def create_review_record(
    payload: ReviewRecordCreateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> ReviewRecordResponse:
    """创建审核结果历史。"""
    service = get_review_record_service()
    result = service.create_record(user_id=current_user.id, payload=payload)
    if result is None:
        raise HTTPException(status_code=404, detail="Review session not found")
    return result


@router.get("/reviews", response_model=list[ReviewRecordResponse])
def list_review_records(
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> list[ReviewRecordResponse]:
    """查询审核结果历史列表。"""
    service = get_review_record_service()
    return service.list_records(user_id=current_user.id)


@router.get("/reviews/{review_id}", response_model=ReviewRecordResponse)
def get_review_record(
    review_id: int,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> ReviewRecordResponse:
    """按 ID 查询审核结果历史。"""
    service = get_review_record_service()
    result = service.get_record(record_id=review_id, user_id=current_user.id)
    if result is None:
        raise HTTPException(status_code=404, detail="Review record not found")
    return result


@router.put("/reviews/{review_id}", response_model=ReviewRecordResponse)
def update_review_record(
    review_id: int,
    payload: ReviewRecordUpdateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> ReviewRecordResponse:
    """按 ID 更新审核结果历史。"""
    service = get_review_record_service()
    result = service.update_record(
        record_id=review_id,
        user_id=current_user.id,
        payload=payload,
    )
    if result is None:
        raise HTTPException(status_code=404, detail="Review record not found")
    return result


@router.delete("/reviews/{review_id}")
def delete_review_record(
    review_id: int,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> dict[str, bool]:
    """按 ID 删除审核结果历史。"""
    service = get_review_record_service()
    deleted = service.delete_record(record_id=review_id, user_id=current_user.id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Review record not found")
    return {"deleted": True}


@router.post("/reports", response_model=ReportRecordResponse, status_code=201)
def create_report_record(
    payload: ReportRecordCreateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> ReportRecordResponse:
    """创建报告结果历史。"""
    service = get_report_record_service()
    result = service.create_record(user_id=current_user.id, payload=payload)
    if result is None:
        raise HTTPException(status_code=404, detail="Report session not found")
    return result


@router.get("/reports", response_model=list[ReportRecordResponse])
def list_report_records(
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> list[ReportRecordResponse]:
    """查询报告结果历史列表。"""
    service = get_report_record_service()
    return service.list_records(user_id=current_user.id)


@router.get("/reports/{report_id}", response_model=ReportRecordResponse)
def get_report_record(
    report_id: int,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> ReportRecordResponse:
    """按 ID 查询报告结果历史。"""
    service = get_report_record_service()
    result = service.get_record(record_id=report_id, user_id=current_user.id)
    if result is None:
        raise HTTPException(status_code=404, detail="Report record not found")
    return result


@router.put("/reports/{report_id}", response_model=ReportRecordResponse)
def update_report_record(
    report_id: int,
    payload: ReportRecordUpdateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> ReportRecordResponse:
    """按 ID 更新报告结果历史。"""
    service = get_report_record_service()
    result = service.update_record(
        record_id=report_id,
        user_id=current_user.id,
        payload=payload,
    )
    if result is None:
        raise HTTPException(status_code=404, detail="Report record not found")
    return result


@router.delete("/reports/{report_id}")
def delete_report_record(
    report_id: int,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> dict[str, bool]:
    """按 ID 删除报告结果历史。"""
    service = get_report_record_service()
    deleted = service.delete_record(record_id=report_id, user_id=current_user.id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Report record not found")
    return {"deleted": True}


@router.post("/cases", response_model=Case, status_code=201)
def create_case(
    payload: CaseCreate,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> Case:
    return store.create_case(payload, user_id=current_user.id)


@router.get("/cases", response_model=list[Case])
def list_cases(current_user: AuthenticatedUser = Depends(get_current_user)) -> list[Case]:
    return store.list_cases(user_id=current_user.id)


@router.get("/cases/{case_id}", response_model=Case)
def get_case(case_id: int, current_user: AuthenticatedUser = Depends(get_current_user)) -> Case:
    case = store.get_case(case_id, user_id=current_user.id)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    return case


@router.put("/cases/{case_id}", response_model=Case)
def update_case(
    case_id: int,
    payload: CaseCreate,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> Case:
    case = store.update_case(case_id, payload, user_id=current_user.id)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    return case


@router.delete("/cases/{case_id}")
def delete_case(case_id: int, current_user: AuthenticatedUser = Depends(get_current_user)) -> dict[str, bool]:
    deleted = store.delete_case(case_id, user_id=current_user.id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Case not found")
    return {"deleted": True}


@router.post("/cases/{case_id}/messages", response_model=Message, status_code=201)
def add_message(
    case_id: int,
    payload: MessageCreate,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> Message:
    message = store.add_message(case_id, payload, user_id=current_user.id)
    if not message:
        raise HTTPException(status_code=404, detail="Case not found")
    return message


@router.get("/cases/{case_id}/messages", response_model=list[Message])
def list_messages(case_id: int, current_user: AuthenticatedUser = Depends(get_current_user)) -> list[Message]:
    messages = store.list_messages(case_id, user_id=current_user.id)
    if messages is None:
        raise HTTPException(status_code=404, detail="Case not found")
    return messages


@router.post("/cases/{case_id}/runs", response_model=RunCreated, status_code=202)
def create_run(
    case_id: int,
    background_tasks: BackgroundTasks,
    payload: Optional[RunCreateRequest] = None,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> RunCreated:
    service = get_run_service()
    result = service.create_run(
        case_id=case_id,
        user_id=current_user.id,
        background_tasks=background_tasks,
        payload=payload,
    )
    if result is None:
        raise HTTPException(status_code=404, detail="Case not found")
    return result


@router.get("/cases/{case_id}/runs/{run_id}", response_model=RunRecord)
def get_run(case_id: int, run_id: str, current_user: AuthenticatedUser = Depends(get_current_user)) -> RunRecord:
    if store.get_case(case_id, user_id=current_user.id) is None:
        raise HTTPException(status_code=404, detail="Case not found")
    record = store.get_run(case_id, run_id, user_id=current_user.id)
    if not record:
        raise HTTPException(status_code=404, detail="Run not found")
    return record


@router.get("/cases/{case_id}/runs", response_model=list[RunSummary])
def list_runs(case_id: int, current_user: AuthenticatedUser = Depends(get_current_user)) -> list[RunSummary]:
    runs = store.list_runs(case_id, user_id=current_user.id)
    if runs is None:
        raise HTTPException(status_code=404, detail="Case not found")
    return runs


@router.post("/rag/index", response_model=RagIndexResponse, status_code=202)
def rag_index(
    payload: RagIndexRequest,
    _: AuthenticatedUser = Depends(get_current_user),
) -> RagIndexResponse:
    # 路由层仅做参数接收与状态码映射，索引逻辑在 service 层。
    service = get_rag_service()
    return service.index(payload)


@router.post("/rag/retrieve", response_model=RagRetrieveResponse)
def rag_retrieve(
    payload: RagRetrieveRequest,
    _: AuthenticatedUser = Depends(get_current_user),
) -> RagRetrieveResponse:
    # 路由层仅做参数接收与状态码映射，检索逻辑在 service 层。
    service = get_rag_service()
    return service.retrieve(payload)


@router.get("/standards/patient-record/schema")
def get_patient_record_schema() -> dict:
    return StructuredMedicalRecord.model_json_schema()


@router.get(
    "/standards/patient-record/example",
    response_model=StructuredMedicalRecord,
)
def get_patient_record_example() -> StructuredMedicalRecord:
    return build_medical_record_example()


@router.get(
    "/standards/errors/example",
    response_model=ApiEnvelope,
)
def get_error_format_example() -> ApiEnvelope:
    return ApiEnvelope(
        success=False,
        meta=ApiMeta(request_id=str(uuid4()), timestamp=datetime.utcnow()),
        error=ApiError(
            code="VALIDATION_ERROR",
            message="Request body validation failed",
            details={"path": "/agents/triage/run"},
            field_violations=[
                ApiFieldViolation(
                    field="patient.age_years",
                    message="must be between 0 and 130",
                    code="value_error",
                )
            ],
            retryable=False,
        ),
    )


@router.post("/agents/triage/run", response_model=TriageRunResponse)
async def run_triage_agent(
    payload: TriageRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> TriageRunResponse:
    # 路由层仅负责参数接收与状态码映射，不处理分诊业务细节。
    if store.get_case(payload.case_id, user_id=current_user.id) is None:
        raise HTTPException(status_code=404, detail=f"Case {payload.case_id} not found")
    service = get_triage_service()
    result = await service.run(payload)
    if result is None:
        raise HTTPException(status_code=404, detail=f"Case {payload.case_id} not found")
    return result


@router.get("/agents/triage/{case_id}/latest", response_model=TriageRunResponse)
def get_latest_triage_result(
    case_id: int,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> TriageRunResponse:
    # 查询指定会话最近一次分诊结果。
    if store.get_case(case_id, user_id=current_user.id) is None:
        raise HTTPException(status_code=404, detail=f"Case {case_id} not found")
    service = get_triage_service()
    result = service.get_latest_result(case_id)
    if result is None:
        raise HTTPException(status_code=404, detail=f"No triage result for case {case_id}")
    return result


@router.post("/agents/diagnosis/run", response_model=DiagnosisRunResponse)
async def run_diagnosis_agent(
    payload: DiagnosisRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> DiagnosisRunResponse:
    # 路由层仅负责参数接收与状态码映射，不处理诊断业务细节。
    if store.get_case(payload.case_id, user_id=current_user.id) is None:
        raise HTTPException(status_code=404, detail=f"Case {payload.case_id} not found")
    service = get_diagnosis_service()
    result = await service.run(payload)
    if result is None:
        raise HTTPException(status_code=404, detail=f"Case {payload.case_id} not found")
    return result


@router.get("/agents/diagnosis/{case_id}/latest", response_model=DiagnosisRunResponse)
def get_latest_diagnosis_result(
    case_id: int,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> DiagnosisRunResponse:
    # 查询指定会话最近一次诊断结果。
    if store.get_case(case_id, user_id=current_user.id) is None:
        raise HTTPException(status_code=404, detail=f"Case {case_id} not found")
    service = get_diagnosis_service()
    result = service.get_latest_result(case_id)
    if result is None:
        raise HTTPException(status_code=404, detail=f"No diagnosis result for case {case_id}")
    return result


@router.post("/agents/review/run", response_model=ReviewRunResponse)
async def run_review_agent(
    payload: ReviewRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> ReviewRunResponse:
    # 路由层仅负责参数接收与状态码映射，不处理审核业务细节。
    if store.get_case(payload.case_id, user_id=current_user.id) is None:
        raise HTTPException(status_code=404, detail=f"Case {payload.case_id} not found")
    service = get_review_service()
    result = await service.run(payload)
    if result is None:
        raise HTTPException(status_code=404, detail=f"Case {payload.case_id} not found")
    return result


@router.get("/agents/review/{case_id}/latest", response_model=ReviewRunResponse)
def get_latest_review_result(
    case_id: int,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> ReviewRunResponse:
    # 查询指定会话最近一次审核结果。
    if store.get_case(case_id, user_id=current_user.id) is None:
        raise HTTPException(status_code=404, detail=f"Case {case_id} not found")
    service = get_review_service()
    result = service.get_latest_result(case_id)
    if result is None:
        raise HTTPException(status_code=404, detail=f"No review result for case {case_id}")
    return result


@router.post("/agents/report/run", response_model=ReportRunResponse)
async def run_report_agent(
    payload: ReportRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> ReportRunResponse:
    # 路由层仅负责参数接收与状态码映射，不处理报告业务细节。
    if store.get_case(payload.case_id, user_id=current_user.id) is None:
        raise HTTPException(status_code=404, detail=f"Case {payload.case_id} not found")
    service = get_report_service()
    result = await service.run(payload)
    if result is None:
        raise HTTPException(status_code=404, detail=f"Case {payload.case_id} not found")
    return result


@router.get("/agents/report/{case_id}/latest", response_model=ReportRunResponse)
def get_latest_report_result(
    case_id: int,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> ReportRunResponse:
    # 查询指定会话最近一次报告结果。
    if store.get_case(case_id, user_id=current_user.id) is None:
        raise HTTPException(status_code=404, detail=f"Case {case_id} not found")
    service = get_report_service()
    result = service.get_latest_result(case_id)
    if result is None:
        raise HTTPException(status_code=404, detail=f"No report result for case {case_id}")
    return result
