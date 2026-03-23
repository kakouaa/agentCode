"""审核结果历史仓储模块。"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import select

from ..db import SessionLocal
from ..models import ConversationSessionModel, ReviewResultModel
from ..schemas import ReviewRecordCreateRequest, ReviewRecordUpdateRequest


class ReviewRecordRepository:
    """负责审核结果历史 CRUD。"""

    @staticmethod
    def _is_session_owned(*, session_id: int, user_id: int) -> bool:
        """校验会话是否属于当前用户。"""
        with SessionLocal() as session:
            session_row = session.get(ConversationSessionModel, session_id)
            if session_row is None:
                return False
            return int(session_row.user_id) == user_id

    def create_record(
        self,
        *,
        user_id: int,
        payload: ReviewRecordCreateRequest,
    ) -> Optional[ReviewResultModel]:
        """创建审核结果历史记录。"""
        if not self._is_session_owned(session_id=payload.session_id, user_id=user_id):
            return None

        with SessionLocal() as session:
            now = datetime.utcnow()
            row = ReviewResultModel(
                session_id=payload.session_id,
                risk_level=payload.risk_level,
                logic_consistency=payload.logic_consistency,
                safety_flags=payload.safety_flags,
                hallucination_flags=payload.hallucination_flags,
                review_comments=payload.review_comments,
                revised_advice=payload.revised_advice,
                structured_payload=payload.structured_payload,
                created_at=now,
                updated_at=now,
            )
            session.add(row)
            session.commit()
            session.refresh(row)
            return row

    def list_records(self, *, user_id: int) -> list[ReviewResultModel]:
        """查询当前用户审核结果历史列表。"""
        with SessionLocal() as session:
            return (
                session.execute(
                    select(ReviewResultModel)
                    .join(
                        ConversationSessionModel,
                        ReviewResultModel.session_id == ConversationSessionModel.id,
                    )
                    .where(ConversationSessionModel.user_id == user_id)
                    .order_by(ReviewResultModel.created_at.desc(), ReviewResultModel.id.desc())
                )
                .scalars()
                .all()
            )

    def get_record(self, *, record_id: int, user_id: int) -> Optional[ReviewResultModel]:
        """按 ID 查询审核结果历史。"""
        with SessionLocal() as session:
            row = session.get(ReviewResultModel, record_id)
            if row is None:
                return None
            if not self._is_session_owned(session_id=int(row.session_id), user_id=user_id):
                return None
            return row

    def update_record(
        self,
        *,
        record_id: int,
        user_id: int,
        payload: ReviewRecordUpdateRequest,
    ) -> Optional[ReviewResultModel]:
        """按 ID 更新审核结果历史。"""
        with SessionLocal() as session:
            row = session.get(ReviewResultModel, record_id)
            if row is None:
                return None
            if not self._is_session_owned(session_id=int(row.session_id), user_id=user_id):
                return None

            update_fields = payload.model_dump(exclude_unset=True)
            target_session_id = update_fields.get("session_id")
            if isinstance(target_session_id, int):
                session_row = session.get(ConversationSessionModel, target_session_id)
                if session_row is None:
                    return None
                if int(session_row.user_id) != user_id:
                    return None

            for key, value in update_fields.items():
                setattr(row, key, value)
            row.updated_at = datetime.utcnow()
            session.commit()
            session.refresh(row)
            return row

    def delete_record(self, *, record_id: int, user_id: int) -> bool:
        """按 ID 删除审核结果历史。"""
        with SessionLocal() as session:
            row = session.get(ReviewResultModel, record_id)
            if row is None:
                return False
            if not self._is_session_owned(session_id=int(row.session_id), user_id=user_id):
                return False

            session.delete(row)
            session.commit()
            return True
