"""结构化病历仓储模块。"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import select

from ..db import SessionLocal
from ..models import ConversationSessionModel, StructuredMedicalRecordModel
from ..schemas import MedicalRecordCreateRequest, MedicalRecordUpdateRequest


class MedicalRecordRepository:
    """负责结构化病历的数据库 CRUD。"""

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
        payload: MedicalRecordCreateRequest,
    ) -> Optional[StructuredMedicalRecordModel]:
        """创建结构化病历。"""
        if not self._is_session_owned(session_id=payload.session_id, user_id=user_id):
            return None

        with SessionLocal() as session:
            now = datetime.utcnow()
            row = StructuredMedicalRecordModel(
                session_id=payload.session_id,
                user_id=user_id,
                chief_complaint=payload.chief_complaint,
                present_illness=payload.present_illness,
                past_history=payload.past_history,
                allergy_history=payload.allergy_history,
                medication_history=payload.medication_history,
                family_history=payload.family_history,
                personal_history=payload.personal_history,
                marital_history=payload.marital_history,
                menstrual_history=payload.menstrual_history,
                physical_signs=payload.physical_signs,
                symptom_summary=payload.symptom_summary,
                structured_json=payload.structured_json,
                data_source=payload.data_source,
                record_status=payload.record_status,
                created_at=now,
                updated_at=now,
            )
            session.add(row)
            session.commit()
            session.refresh(row)
            return row

    def list_records(self, *, user_id: int) -> list[StructuredMedicalRecordModel]:
        """查询当前用户的结构化病历列表。"""
        with SessionLocal() as session:
            return (
                session.execute(
                    select(StructuredMedicalRecordModel)
                    .where(StructuredMedicalRecordModel.user_id == user_id)
                    .order_by(
                        StructuredMedicalRecordModel.created_at.desc(),
                        StructuredMedicalRecordModel.id.desc(),
                    )
                )
                .scalars()
                .all()
            )

    def get_record(
        self,
        *,
        record_id: int,
        user_id: int,
    ) -> Optional[StructuredMedicalRecordModel]:
        """按 ID 查询结构化病历。"""
        with SessionLocal() as session:
            row = session.get(StructuredMedicalRecordModel, record_id)
            if row is None:
                return None
            if int(row.user_id) != user_id:
                return None
            return row

    def update_record(
        self,
        *,
        record_id: int,
        user_id: int,
        payload: MedicalRecordUpdateRequest,
    ) -> Optional[StructuredMedicalRecordModel]:
        """按 ID 更新结构化病历。"""
        with SessionLocal() as session:
            row = session.get(StructuredMedicalRecordModel, record_id)
            if row is None:
                return None
            if int(row.user_id) != user_id:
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
        """按 ID 删除结构化病历。"""
        with SessionLocal() as session:
            row = session.get(StructuredMedicalRecordModel, record_id)
            if row is None:
                return False
            if int(row.user_id) != user_id:
                return False

            session.delete(row)
            session.commit()
            return True
