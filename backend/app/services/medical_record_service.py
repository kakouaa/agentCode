"""结构化病历业务服务模块。"""

from __future__ import annotations

from typing import Optional

from ..models import StructuredMedicalRecordModel
from ..repositories import MedicalRecordRepository
from ..schemas import (
    MedicalRecordCreateRequest,
    MedicalRecordResponse,
    MedicalRecordUpdateRequest,
)


class MedicalRecordService:
    """负责结构化病历 CRUD 业务编排。"""

    def __init__(self, repository: Optional[MedicalRecordRepository] = None) -> None:
        self._repository = repository or MedicalRecordRepository()

    @staticmethod
    def _to_response(row: StructuredMedicalRecordModel) -> MedicalRecordResponse:
        """将病历实体转换为响应模型。"""
        return MedicalRecordResponse(
            id=int(row.id),
            session_id=int(row.session_id),
            user_id=int(row.user_id),
            chief_complaint=row.chief_complaint,
            present_illness=row.present_illness,
            past_history=row.past_history,
            allergy_history=row.allergy_history,
            medication_history=row.medication_history,
            family_history=row.family_history,
            personal_history=row.personal_history,
            marital_history=row.marital_history,
            menstrual_history=row.menstrual_history,
            physical_signs=row.physical_signs,
            symptom_summary=row.symptom_summary,
            structured_json=row.structured_json,
            data_source=row.data_source,
            record_status=row.record_status,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )

    def create_record(
        self,
        *,
        user_id: int,
        payload: MedicalRecordCreateRequest,
    ) -> Optional[MedicalRecordResponse]:
        """创建结构化病历。"""
        row = self._repository.create_record(user_id=user_id, payload=payload)
        if row is None:
            return None
        return self._to_response(row)

    def list_records(self, *, user_id: int) -> list[MedicalRecordResponse]:
        """查询结构化病历列表。"""
        rows = self._repository.list_records(user_id=user_id)
        return [self._to_response(row) for row in rows]

    def get_record(self, *, record_id: int, user_id: int) -> Optional[MedicalRecordResponse]:
        """按 ID 查询结构化病历。"""
        row = self._repository.get_record(record_id=record_id, user_id=user_id)
        if row is None:
            return None
        return self._to_response(row)

    def update_record(
        self,
        *,
        record_id: int,
        user_id: int,
        payload: MedicalRecordUpdateRequest,
    ) -> Optional[MedicalRecordResponse]:
        """按 ID 更新结构化病历。"""
        row = self._repository.update_record(
            record_id=record_id,
            user_id=user_id,
            payload=payload,
        )
        if row is None:
            return None
        return self._to_response(row)

    def delete_record(self, *, record_id: int, user_id: int) -> bool:
        """按 ID 删除结构化病历。"""
        return self._repository.delete_record(record_id=record_id, user_id=user_id)
