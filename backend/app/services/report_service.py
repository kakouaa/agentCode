"""报告智能体业务编排服务。"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from ..report_agent import (
    AGENT_NAME,
    FRAMEWORK_NAME,
    build_mock_report_response,
    build_report_prompt,
    extract_report_json,
)
from ..repositories import (
    DiagnosisRepository,
    ReportModelRepository,
    ReportRepository,
    ReviewRepository,
    TriageRepository,
)
from ..schemas import ReportRequest, ReportResponse, ReportResult, ReportRunResponse


class ReportService:
    """负责报告智能体运行、校验与落库。"""

    def __init__(
        self,
        report_model_repository: Optional[ReportModelRepository] = None,
        report_repository: Optional[ReportRepository] = None,
        triage_repository: Optional[TriageRepository] = None,
        diagnosis_repository: Optional[DiagnosisRepository] = None,
        review_repository: Optional[ReviewRepository] = None,
    ) -> None:
        self._report_model_repository = report_model_repository
        self._report_repository = report_repository or ReportRepository()
        self._triage_repository = triage_repository or TriageRepository()
        self._diagnosis_repository = diagnosis_repository or DiagnosisRepository()
        self._review_repository = review_repository or ReviewRepository()

    async def run(self, payload: ReportRequest) -> Optional[ReportRunResponse]:
        started_at = datetime.utcnow()
        # 读取多阶段上下文，供报告生成使用。
        triage_context = self._triage_repository.get_latest_triage_result(case_id=payload.case_id)
        diagnosis_context = self._diagnosis_repository.get_latest_diagnosis_result(case_id=payload.case_id)
        review_context = self._review_repository.get_latest_review_result(case_id=payload.case_id)

        if payload.report_input.startswith("[mock]"):
            report = build_mock_report_response(payload)
        else:
            if self._report_model_repository is None:
                self._report_model_repository = ReportModelRepository()
            # 1) 组装 prompt  2) 调模型  3) JSON 解析与 Pydantic 校验。
            prompt = build_report_prompt(
                payload=payload,
                triage_context=triage_context,
                diagnosis_context=diagnosis_context,
                review_context=review_context,
            )
            content = await self._report_model_repository.run_report_completion(prompt)
            parsed = extract_report_json(content)
            report_result = ReportResult(**parsed)
            report = ReportResponse(
                framework=FRAMEWORK_NAME,
                agent_name=AGENT_NAME,
                result=report_result,
            )

        # 报告结果统一落库并返回记录主键。
        duration_ms = int((datetime.utcnow() - started_at).total_seconds() * 1000)
        return self._report_repository.save_report_result(
            case_id=payload.case_id,
            report_input=payload.report_input,
            report=report,
            duration_ms=duration_ms,
        )

    def get_latest_result(self, case_id: int) -> Optional[ReportRunResponse]:
        return self._report_repository.get_latest_report_result(case_id=case_id)
