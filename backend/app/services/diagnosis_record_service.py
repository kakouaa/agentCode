"""诊断结果历史业务服务模块。"""

from __future__ import annotations

from typing import Optional

from ..models import DiagnosisResultModel
from ..repositories import DiagnosisRecordRepository
from ..schemas import (
    DiagnosisRecordCreateRequest,
    DiagnosisRecordResponse,
    DiagnosisRecordUpdateRequest,
)


class DiagnosisRecordService:
    """负责诊断结果历史 CRUD 业务编排。"""

    def __init__(self, repository: Optional[DiagnosisRecordRepository] = None) -> None:
        self._repository = repository or DiagnosisRecordRepository()

    @staticmethod
    def _to_response(row: DiagnosisResultModel) -> DiagnosisRecordResponse:
        """将诊断结果实体转换为响应模型。"""
        return DiagnosisRecordResponse(
            id=int(row.id),
            session_id=int(row.session_id),
            triage_summary=row.triage_summary,
            preliminary_diagnosis=row.preliminary_diagnosis,
            possible_diseases=row.possible_diseases,
            diagnosis_basis=row.diagnosis_basis,
            risk_level=row.risk_level,
            review_comments=row.review_comments,
            final_advice=row.final_advice,
            markdown_report=row.markdown_report,
            structured_report=row.structured_report,
            reviewed_flag=int(row.reviewed_flag),
            created_at=row.created_at,
            updated_at=row.updated_at,
        )

    def create_record(
        self,
        *,
        user_id: int,
        payload: DiagnosisRecordCreateRequest,
    ) -> Optional[DiagnosisRecordResponse]:
        """创建诊断结果历史记录。"""
        row = self._repository.create_record(user_id=user_id, payload=payload)
        if row is None:
            return None
        return self._to_response(row)

    def list_records(self, *, user_id: int) -> list[DiagnosisRecordResponse]:
        """查询诊断结果历史列表。"""
        rows = self._repository.list_records(user_id=user_id)
        return [self._to_response(row) for row in rows]

    def get_record(self, *, record_id: int, user_id: int) -> Optional[DiagnosisRecordResponse]:
        """按 ID 查询诊断结果历史。"""
        row = self._repository.get_record(record_id=record_id, user_id=user_id)
        if row is None:
            return None
        return self._to_response(row)

    def update_record(
        self,
        *,
        record_id: int,
        user_id: int,
        payload: DiagnosisRecordUpdateRequest,
    ) -> Optional[DiagnosisRecordResponse]:
        """按 ID 更新诊断结果历史。"""
        row = self._repository.update_record(
            record_id=record_id,
            user_id=user_id,
            payload=payload,
        )
        if row is None:
            return None
        return self._to_response(row)

    def delete_record(self, *, record_id: int, user_id: int) -> bool:
        """按 ID 删除诊断结果历史。"""
        return self._repository.delete_record(record_id=record_id, user_id=user_id)
