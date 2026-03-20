from __future__ import annotations

from datetime import datetime
from typing import Optional

from ..diagnosis_agent import (
    AGENT_NAME,
    FRAMEWORK_NAME,
    build_diagnosis_prompt,
    build_mock_diagnosis_response,
    extract_diagnosis_json,
)
from ..repositories import (
    DiagnosisModelRepository,
    DiagnosisRepository,
    TriageRepository,
)
from ..schemas import (
    DiagnosisRequest,
    DiagnosisResponse,
    DiagnosisResult,
    DiagnosisRunResponse,
)


class DiagnosisService:
    def __init__(
        self,
        diagnosis_model_repository: Optional[DiagnosisModelRepository] = None,
        diagnosis_repository: Optional[DiagnosisRepository] = None,
        triage_repository: Optional[TriageRepository] = None,
    ) -> None:
        # 诊断模型调用仓储（MAF + DeepSeek）。
        self._diagnosis_model_repository = diagnosis_model_repository
        # 诊断结果落库仓储。
        self._diagnosis_repository = diagnosis_repository or DiagnosisRepository()
        # 读取分诊上下文仓储。
        self._triage_repository = triage_repository or TriageRepository()

    async def run(self, payload: DiagnosisRequest) -> Optional[DiagnosisRunResponse]:
        started_at = datetime.utcnow()
        # 读取最近一次分诊结果，作为诊断上下文。
        triage_context = self._triage_repository.get_latest_triage_result(case_id=payload.case_id)
        triage_summary = ""
        if triage_context is not None:
            triage_summary = triage_context.triage.result.triage_notes

        # 本地联调入口：[mock] 前缀不调用模型，直接返回结构化示例。
        if payload.patient_input.startswith("[mock]"):
            diagnosis = build_mock_diagnosis_response(payload)
        else:
            if self._diagnosis_model_repository is None:
                self._diagnosis_model_repository = DiagnosisModelRepository()
            # 1) 组装 prompt  2) 调模型  3) JSON 解析与 Pydantic 校验。
            prompt = build_diagnosis_prompt(payload, triage_context)
            content = await self._diagnosis_model_repository.run_diagnosis_completion(prompt)
            parsed = extract_diagnosis_json(content)
            diagnosis_result = DiagnosisResult(**parsed)
            diagnosis = DiagnosisResponse(
                framework=FRAMEWORK_NAME,
                agent_name=AGENT_NAME,
                result=diagnosis_result,
            )

        # 诊断结果统一落库并返回记录主键。
        duration_ms = int((datetime.utcnow() - started_at).total_seconds() * 1000)
        return self._diagnosis_repository.save_diagnosis_result(
            case_id=payload.case_id,
            patient_input=payload.patient_input,
            triage_summary=triage_summary,
            diagnosis=diagnosis,
            duration_ms=duration_ms,
        )

    def get_latest_result(self, case_id: int) -> Optional[DiagnosisRunResponse]:
        return self._diagnosis_repository.get_latest_diagnosis_result(case_id=case_id)
