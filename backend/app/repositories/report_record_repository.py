"""报告结果历史仓储模块。"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import select

from ..db import SessionLocal
from ..models import ConversationSessionModel, ReportResultModel
from ..schemas import ReportRecordCreateRequest, ReportRecordUpdateRequest


class ReportRecordRepository:
    """负责报告结果历史 CRUD。"""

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
        payload: ReportRecordCreateRequest,
    ) -> Optional[ReportResultModel]:
        """创建报告结果历史记录。"""
        if not self._is_session_owned(session_id=payload.session_id, user_id=user_id):
            return None

        with SessionLocal() as session:
            now = datetime.utcnow()
            row = ReportResultModel(
                session_id=payload.session_id,
                summary=payload.summary,
                key_findings=payload.key_findings,
                risk_alerts=payload.risk_alerts,
                recommended_plan=payload.recommended_plan,
                follow_up=payload.follow_up,
                markdown_report=payload.markdown_report,
                structured_record=payload.structured_record,
                structured_payload=payload.structured_payload,
                created_at=now,
                updated_at=now,
            )
            session.add(row)
            session.commit()
            session.refresh(row)
            return row

    def list_records(self, *, user_id: int) -> list[ReportResultModel]:
        """查询当前用户报告结果历史列表。"""
        with SessionLocal() as session:
            return (
                session.execute(
                    select(ReportResultModel)
                    .join(
                        ConversationSessionModel,
                        ReportResultModel.session_id == ConversationSessionModel.id,
                    )
                    .where(ConversationSessionModel.user_id == user_id)
                    .order_by(ReportResultModel.created_at.desc(), ReportResultModel.id.desc())
                )
                .scalars()
                .all()
            )

    def get_record(self, *, record_id: int, user_id: int) -> Optional[ReportResultModel]:
        """按 ID 查询报告结果历史。"""
        with SessionLocal() as session:
            row = session.get(ReportResultModel, record_id)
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
        payload: ReportRecordUpdateRequest,
    ) -> Optional[ReportResultModel]:
        """按 ID 更新报告结果历史。"""
        with SessionLocal() as session:
            row = session.get(ReportResultModel, record_id)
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
        """按 ID 删除报告结果历史。"""
        with SessionLocal() as session:
            row = session.get(ReportResultModel, record_id)
            if row is None:
                return False
            if not self._is_session_owned(session_id=int(row.session_id), user_id=user_id):
                return False

            session.delete(row)
            session.commit()
            return True
