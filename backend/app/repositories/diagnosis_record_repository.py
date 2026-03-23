"""诊断结果历史仓储模块。"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import select

from ..db import SessionLocal
from ..models import ConversationSessionModel, DiagnosisResultModel
from ..schemas import DiagnosisRecordCreateRequest, DiagnosisRecordUpdateRequest


class DiagnosisRecordRepository:
    """负责诊断结果历史记录 CRUD。"""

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
        payload: DiagnosisRecordCreateRequest,
    ) -> Optional[DiagnosisResultModel]:
        """创建诊断结果历史记录。"""
        if not self._is_session_owned(session_id=payload.session_id, user_id=user_id):
            return None

        with SessionLocal() as session:
            now = datetime.utcnow()
            row = DiagnosisResultModel(
                session_id=payload.session_id,
                triage_summary=payload.triage_summary,
                preliminary_diagnosis=payload.preliminary_diagnosis,
                possible_diseases=payload.possible_diseases,
                diagnosis_basis=payload.diagnosis_basis,
                risk_level=payload.risk_level,
                review_comments=payload.review_comments,
                final_advice=payload.final_advice,
                markdown_report=payload.markdown_report,
                structured_report=payload.structured_report,
                reviewed_flag=payload.reviewed_flag,
                created_at=now,
                updated_at=now,
            )
            session.add(row)
            session.commit()
            session.refresh(row)
            return row

    def list_records(self, *, user_id: int) -> list[DiagnosisResultModel]:
        """查询当前用户诊断结果历史。"""
        with SessionLocal() as session:
            return (
                session.execute(
                    select(DiagnosisResultModel)
                    .join(
                        ConversationSessionModel,
                        DiagnosisResultModel.session_id == ConversationSessionModel.id,
                    )
                    .where(ConversationSessionModel.user_id == user_id)
                    .order_by(DiagnosisResultModel.created_at.desc(), DiagnosisResultModel.id.desc())
                )
                .scalars()
                .all()
            )

    def get_record(self, *, record_id: int, user_id: int) -> Optional[DiagnosisResultModel]:
        """按 ID 查询诊断结果历史。"""
        with SessionLocal() as session:
            row = session.get(DiagnosisResultModel, record_id)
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
        payload: DiagnosisRecordUpdateRequest,
    ) -> Optional[DiagnosisResultModel]:
        """按 ID 更新诊断结果历史。"""
        with SessionLocal() as session:
            row = session.get(DiagnosisResultModel, record_id)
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
        """按 ID 删除诊断结果历史。"""
        with SessionLocal() as session:
            row = session.get(DiagnosisResultModel, record_id)
            if row is None:
                return False
            if not self._is_session_owned(session_id=int(row.session_id), user_id=user_id):
                return False

            session.delete(row)
            session.commit()
            return True
