from datetime import datetime
from typing import Optional
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, HTTPException

from .contracts import ApiEnvelope, ApiError, ApiFieldViolation, ApiMeta
from .medical_record import StructuredMedicalRecord, build_medical_record_example
from .schemas import (
    Case,
    CaseCreate,
    DiagnosisRequest,
    DiagnosisRunResponse,
    Message,
    MessageCreate,
    RunCreateRequest,
    RunCreated,
    RunRecord,
    RunSummary,
    ReportRequest,
    ReportRunResponse,
    ReviewRequest,
    ReviewRunResponse,
    TriageRequest,
    TriageRunResponse,
)
from .services.diagnosis_service import DiagnosisService
from .services.report_service import ReportService
from .services.review_service import ReviewService
from .services.run_service import RunService
from .services.triage_service import TriageService
from .store import store

router = APIRouter()


def get_triage_service() -> TriageService:
    return TriageService(deepseek_repository=None, triage_repository=None)


def get_diagnosis_service() -> DiagnosisService:
    return DiagnosisService(
        diagnosis_model_repository=None,
        diagnosis_repository=None,
        triage_repository=None,
    )


def get_review_service() -> ReviewService:
    return ReviewService(
        review_model_repository=None,
        review_repository=None,
        diagnosis_repository=None,
    )


def get_report_service() -> ReportService:
    return ReportService(
        report_model_repository=None,
        report_repository=None,
        triage_repository=None,
        diagnosis_repository=None,
        review_repository=None,
    )


def get_run_service() -> RunService:
    return RunService(case_store=store)


@router.post("/cases", response_model=Case, status_code=201)
def create_case(payload: CaseCreate) -> Case:
    return store.create_case(payload)


@router.get("/cases", response_model=list[Case])
def list_cases() -> list[Case]:
    return store.list_cases()


@router.get("/cases/{case_id}", response_model=Case)
def get_case(case_id: int) -> Case:
    case = store.get_case(case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    return case


@router.put("/cases/{case_id}", response_model=Case)
def update_case(case_id: int, payload: CaseCreate) -> Case:
    case = store.update_case(case_id, payload)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    return case


@router.delete("/cases/{case_id}")
def delete_case(case_id: int) -> dict[str, bool]:
    deleted = store.delete_case(case_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Case not found")
    return {"deleted": True}


@router.post("/cases/{case_id}/messages", response_model=Message, status_code=201)
def add_message(case_id: int, payload: MessageCreate) -> Message:
    message = store.add_message(case_id, payload)
    if not message:
        raise HTTPException(status_code=404, detail="Case not found")
    return message


@router.get("/cases/{case_id}/messages", response_model=list[Message])
def list_messages(case_id: int) -> list[Message]:
    messages = store.list_messages(case_id)
    if messages is None:
        raise HTTPException(status_code=404, detail="Case not found")
    return messages


@router.post("/cases/{case_id}/runs", response_model=RunCreated, status_code=202)
def create_run(
    case_id: int,
    background_tasks: BackgroundTasks,
    payload: Optional[RunCreateRequest] = None,
) -> RunCreated:
    service = get_run_service()
    result = service.create_run(
        case_id=case_id,
        background_tasks=background_tasks,
        payload=payload,
    )
    if result is None:
        raise HTTPException(status_code=404, detail="Case not found")
    return result


@router.get("/cases/{case_id}/runs/{run_id}", response_model=RunRecord)
def get_run(case_id: int, run_id: str) -> RunRecord:
    if store.get_case(case_id) is None:
        raise HTTPException(status_code=404, detail="Case not found")
    record = store.get_run(case_id, run_id)
    if not record:
        raise HTTPException(status_code=404, detail="Run not found")
    return record


@router.get("/cases/{case_id}/runs", response_model=list[RunSummary])
def list_runs(case_id: int) -> list[RunSummary]:
    runs = store.list_runs(case_id)
    if runs is None:
        raise HTTPException(status_code=404, detail="Case not found")
    return runs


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
async def run_triage_agent(payload: TriageRequest) -> TriageRunResponse:
    # 路由层仅负责参数接收与状态码映射，不处理分诊业务细节。
    service = get_triage_service()
    result = await service.run(payload)
    if result is None:
        raise HTTPException(status_code=404, detail=f"Case {payload.case_id} not found")
    return result


@router.get("/agents/triage/{case_id}/latest", response_model=TriageRunResponse)
def get_latest_triage_result(case_id: int) -> TriageRunResponse:
    # 查询指定会话最近一次分诊结果。
    service = get_triage_service()
    result = service.get_latest_result(case_id)
    if result is None:
        raise HTTPException(status_code=404, detail=f"No triage result for case {case_id}")
    return result


@router.post("/agents/diagnosis/run", response_model=DiagnosisRunResponse)
async def run_diagnosis_agent(payload: DiagnosisRequest) -> DiagnosisRunResponse:
    # 路由层仅负责参数接收与状态码映射，不处理诊断业务细节。
    service = get_diagnosis_service()
    result = await service.run(payload)
    if result is None:
        raise HTTPException(status_code=404, detail=f"Case {payload.case_id} not found")
    return result


@router.get("/agents/diagnosis/{case_id}/latest", response_model=DiagnosisRunResponse)
def get_latest_diagnosis_result(case_id: int) -> DiagnosisRunResponse:
    # 查询指定会话最近一次诊断结果。
    service = get_diagnosis_service()
    result = service.get_latest_result(case_id)
    if result is None:
        raise HTTPException(status_code=404, detail=f"No diagnosis result for case {case_id}")
    return result


@router.post("/agents/review/run", response_model=ReviewRunResponse)
async def run_review_agent(payload: ReviewRequest) -> ReviewRunResponse:
    # 路由层仅负责参数接收与状态码映射，不处理审核业务细节。
    service = get_review_service()
    result = await service.run(payload)
    if result is None:
        raise HTTPException(status_code=404, detail=f"Case {payload.case_id} not found")
    return result


@router.get("/agents/review/{case_id}/latest", response_model=ReviewRunResponse)
def get_latest_review_result(case_id: int) -> ReviewRunResponse:
    # 查询指定会话最近一次审核结果。
    service = get_review_service()
    result = service.get_latest_result(case_id)
    if result is None:
        raise HTTPException(status_code=404, detail=f"No review result for case {case_id}")
    return result


@router.post("/agents/report/run", response_model=ReportRunResponse)
async def run_report_agent(payload: ReportRequest) -> ReportRunResponse:
    # 路由层仅负责参数接收与状态码映射，不处理报告业务细节。
    service = get_report_service()
    result = await service.run(payload)
    if result is None:
        raise HTTPException(status_code=404, detail=f"Case {payload.case_id} not found")
    return result


@router.get("/agents/report/{case_id}/latest", response_model=ReportRunResponse)
def get_latest_report_result(case_id: int) -> ReportRunResponse:
    # 查询指定会话最近一次报告结果。
    service = get_report_service()
    result = service.get_latest_result(case_id)
    if result is None:
        raise HTTPException(status_code=404, detail=f"No report result for case {case_id}")
    return result
