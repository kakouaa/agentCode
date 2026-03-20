from __future__ import annotations

from datetime import datetime
from typing import Optional

from ..repositories import DeepSeekRepository, TriageRepository
from ..schemas import TriageRequest, TriageResponse, TriageResult, TriageRunResponse
from ..triage_agent import (
    AGENT_NAME,
    FRAMEWORK_NAME,
    build_mock_triage_response,
    build_triage_prompt,
    extract_triage_json,
)


class TriageService:
    def __init__(
        self,
        deepseek_repository: Optional[DeepSeekRepository] = None,
        triage_repository: Optional[TriageRepository] = None,
    ) -> None:
        self._deepseek_repository = deepseek_repository
        self._triage_repository = triage_repository or TriageRepository()

    async def run(self, payload: TriageRequest) -> Optional[TriageRunResponse]:
        started_at = datetime.utcnow()
        # 本地联调入口：[mock] 前缀不调用模型，直接返回结构化示例。
        if payload.patient_input.startswith("[mock]"):
            triage = build_mock_triage_response(payload)
        else:
            if self._deepseek_repository is None:
                self._deepseek_repository = DeepSeekRepository()
            # 1) 组装 prompt  2) 调 MAF Agent  3) JSON 解析与 Pydantic 校验。
            prompt = build_triage_prompt(payload)
            content = await self._deepseek_repository.run_triage_completion(prompt)
            parsed = extract_triage_json(content)
            triage_result = TriageResult(**parsed)
            triage = TriageResponse(
                framework=FRAMEWORK_NAME,
                agent_name=AGENT_NAME,
                result=triage_result,
            )

        # 分诊结果统一落库并返回记录主键。
        duration_ms = int((datetime.utcnow() - started_at).total_seconds() * 1000)
        return self._triage_repository.save_triage_result(
            case_id=payload.case_id,
            patient_input=payload.patient_input,
            triage=triage,
            duration_ms=duration_ms,
        )

    def get_latest_result(self, case_id: int) -> Optional[TriageRunResponse]:
        return self._triage_repository.get_latest_triage_result(case_id=case_id)
