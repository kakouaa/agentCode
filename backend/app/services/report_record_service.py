"""报告结果历史业务服务模块。"""

from __future__ import annotations

from typing import Optional

from ..models import ReportResultModel
from ..repositories import ReportRecordRepository
from ..schemas import (
    ReportRecordCreateRequest,
    ReportRecordResponse,
    ReportRecordUpdateRequest,
)


class ReportRecordService:
    """负责报告结果历史 CRUD 业务编排。"""

    def __init__(self, repository: Optional[ReportRecordRepository] = None) -> None:
        self._repository = repository or ReportRecordRepository()

    @staticmethod
    def _to_response(row: ReportResultModel) -> ReportRecordResponse:
        """将报告结果实体转换为响应模型。"""
        return ReportRecordResponse(
            id=int(row.id),
            session_id=int(row.session_id),
            summary=row.summary,
            key_findings=row.key_findings or [],
            risk_alerts=row.risk_alerts or [],
            recommended_plan=row.recommended_plan or [],
            follow_up=row.follow_up,
            markdown_report=row.markdown_report,
            structured_record=row.structured_record,
            structured_payload=row.structured_payload,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )

    def create_record(
        self,
        *,
        user_id: int,
        payload: ReportRecordCreateRequest,
    ) -> Optional[ReportRecordResponse]:
        """创建报告结果历史记录。"""
        row = self._repository.create_record(user_id=user_id, payload=payload)
        if row is None:
            return None
        return self._to_response(row)

    def list_records(self, *, user_id: int) -> list[ReportRecordResponse]:
        """查询报告结果历史列表。"""
        rows = self._repository.list_records(user_id=user_id)
        return [self._to_response(row) for row in rows]

    def get_record(self, *, record_id: int, user_id: int) -> Optional[ReportRecordResponse]:
        """按 ID 查询报告结果历史。"""
        row = self._repository.get_record(record_id=record_id, user_id=user_id)
        if row is None:
            return None
        return self._to_response(row)

    def update_record(
        self,
        *,
        record_id: int,
        user_id: int,
        payload: ReportRecordUpdateRequest,
    ) -> Optional[ReportRecordResponse]:
        """按 ID 更新报告结果历史。"""
        row = self._repository.update_record(
            record_id=record_id,
            user_id=user_id,
            payload=payload,
        )
        if row is None:
            return None
        return self._to_response(row)

    def delete_record(self, *, record_id: int, user_id: int) -> bool:
        """按 ID 删除报告结果历史。"""
        return self._repository.delete_record(record_id=record_id, user_id=user_id)
