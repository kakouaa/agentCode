"""审核结果历史业务服务模块。"""

from __future__ import annotations

from typing import Optional

from ..models import ReviewResultModel
from ..repositories import ReviewRecordRepository
from ..schemas import (
    ReviewRecordCreateRequest,
    ReviewRecordResponse,
    ReviewRecordUpdateRequest,
)


class ReviewRecordService:
    """负责审核结果历史 CRUD 业务编排。"""

    def __init__(self, repository: Optional[ReviewRecordRepository] = None) -> None:
        self._repository = repository or ReviewRecordRepository()

    @staticmethod
    def _to_response(row: ReviewResultModel) -> ReviewRecordResponse:
        """将审核结果实体转换为响应模型。"""
        return ReviewRecordResponse(
            id=int(row.id),
            session_id=int(row.session_id),
            risk_level=row.risk_level,
            logic_consistency=row.logic_consistency,
            safety_flags=row.safety_flags or [],
            hallucination_flags=row.hallucination_flags or [],
            review_comments=row.review_comments,
            revised_advice=row.revised_advice,
            structured_payload=row.structured_payload,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )

    def create_record(
        self,
        *,
        user_id: int,
        payload: ReviewRecordCreateRequest,
    ) -> Optional[ReviewRecordResponse]:
        """创建审核结果历史记录。"""
        row = self._repository.create_record(user_id=user_id, payload=payload)
        if row is None:
            return None
        return self._to_response(row)

    def list_records(self, *, user_id: int) -> list[ReviewRecordResponse]:
        """查询审核结果历史列表。"""
        rows = self._repository.list_records(user_id=user_id)
        return [self._to_response(row) for row in rows]

    def get_record(self, *, record_id: int, user_id: int) -> Optional[ReviewRecordResponse]:
        """按 ID 查询审核结果历史。"""
        row = self._repository.get_record(record_id=record_id, user_id=user_id)
        if row is None:
            return None
        return self._to_response(row)

    def update_record(
        self,
        *,
        record_id: int,
        user_id: int,
        payload: ReviewRecordUpdateRequest,
    ) -> Optional[ReviewRecordResponse]:
        """按 ID 更新审核结果历史。"""
        row = self._repository.update_record(
            record_id=record_id,
            user_id=user_id,
            payload=payload,
        )
        if row is None:
            return None
        return self._to_response(row)

    def delete_record(self, *, record_id: int, user_id: int) -> bool:
        """按 ID 删除审核结果历史。"""
        return self._repository.delete_record(record_id=record_id, user_id=user_id)
