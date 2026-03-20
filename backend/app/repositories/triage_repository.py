from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import func, select

from ..db import SessionLocal
from ..models import (
    AgentExecutionLogModel,
    ConsultationRecordModel,
    ConversationSessionModel,
    StructuredMedicalRecordModel,
)
from ..schemas import TriageResponse, TriageRunResponse


class TriageRepository:
    def save_triage_result(
        self,
        *,
        case_id: int,
        patient_input: str,
        triage: TriageResponse,
        duration_ms: int,
    ) -> Optional[TriageRunResponse]:
        with SessionLocal() as session:
            # case_id 对应 conversation_session.id。
            session_row = session.get(ConversationSessionModel, case_id)
            if session_row is None:
                return None

            # round_no 按会话自增，保证问诊记录顺序。
            max_round = session.execute(
                select(func.max(ConsultationRecordModel.round_no)).where(
                    ConsultationRecordModel.session_id == case_id
                )
            ).scalar_one()
            next_round = int(max_round or 0) + 1
            created_at = datetime.utcnow()

            consultation_row = ConsultationRecordModel(
                session_id=case_id,
                round_no=next_round,
                speaker_type="agent",
                speaker_name=triage.agent_name,
                input_text=patient_input,
                output_text=triage.result.triage_notes,
                structured_data=triage.model_dump(),
                intent_type="triage",
                message_status="success",
                created_at=created_at,
            )
            session.add(consultation_row)
            session.flush()

            # symptoms 以文本摘要形式落到 symptom_summary，完整结构留在 structured_json。
            symptoms_text = "；".join(
                [f"{symptom.name}|{symptom.duration}|{symptom.severity}" for symptom in triage.result.symptoms]
            )
            medical_record_row = StructuredMedicalRecordModel(
                session_id=case_id,
                user_id=int(session_row.user_id),
                chief_complaint=triage.result.chief_complaint,
                symptom_summary=symptoms_text,
                structured_json=triage.result.model_dump(),
                data_source="triage_agent",
                record_status="draft",
                created_at=created_at,
                updated_at=created_at,
            )
            session.add(medical_record_row)
            session.flush()

            # 记录分诊执行日志，便于后续追踪与审计。
            log_row = AgentExecutionLogModel(
                session_id=case_id,
                agent_name=triage.agent_name,
                input_payload={"patient_input": patient_input},
                output_payload=triage.model_dump(),
                execution_status="success",
                duration_ms=duration_ms,
                error_message=None,
                created_at=created_at,
            )
            session.add(log_row)
            session.commit()
            session.refresh(consultation_row)
            session.refresh(medical_record_row)
            session.refresh(log_row)

            return TriageRunResponse(
                case_id=case_id,
                consultation_record_id=int(consultation_row.id),
                medical_record_id=int(medical_record_row.id),
                agent_execution_log_id=int(log_row.id),
                triage=triage,
                created_at=created_at,
            )

    def get_latest_triage_result(self, *, case_id: int) -> Optional[TriageRunResponse]:
        with SessionLocal() as session:
            # 最近一次 triage 记录作为当前分诊结果。
            consultation_row = (
                session.execute(
                    select(ConsultationRecordModel)
                    .where(
                        ConsultationRecordModel.session_id == case_id,
                        ConsultationRecordModel.intent_type == "triage",
                    )
                    .order_by(ConsultationRecordModel.created_at.desc(), ConsultationRecordModel.id.desc())
                )
                .scalars()
                .first()
            )
            if consultation_row is None:
                return None

            # 对落库 JSON 再次进行模型校验，保证返回结构稳定。
            triage = TriageResponse.model_validate(consultation_row.structured_data)

            medical_record_row = (
                session.execute(
                    select(StructuredMedicalRecordModel)
                    .where(
                        StructuredMedicalRecordModel.session_id == case_id,
                        StructuredMedicalRecordModel.data_source == "triage_agent",
                    )
                    .order_by(StructuredMedicalRecordModel.created_at.desc(), StructuredMedicalRecordModel.id.desc())
                )
                .scalars()
                .first()
            )
            if medical_record_row is None:
                return None

            log_row = (
                session.execute(
                    select(AgentExecutionLogModel)
                    .where(
                        AgentExecutionLogModel.session_id == case_id,
                        AgentExecutionLogModel.agent_name == triage.agent_name,
                    )
                    .order_by(AgentExecutionLogModel.created_at.desc(), AgentExecutionLogModel.id.desc())
                )
                .scalars()
                .first()
            )
            if log_row is None:
                return None

            return TriageRunResponse(
                case_id=case_id,
                consultation_record_id=int(consultation_row.id),
                medical_record_id=int(medical_record_row.id),
                agent_execution_log_id=int(log_row.id),
                triage=triage,
                created_at=consultation_row.created_at,
            )
