from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import func, select

from ..db import SessionLocal
from ..models import (
    AgentExecutionLogModel,
    ConsultationRecordModel,
    ConversationSessionModel,
    DiagnosisResultModel,
)
from .structured_report_repository import extract_diagnosis_payload
from ..schemas import DiagnosisResponse, DiagnosisRunResponse


class DiagnosisRepository:
    def save_diagnosis_result(
        self,
        *,
        case_id: int,
        patient_input: str,
        triage_summary: str,
        diagnosis: DiagnosisResponse,
        duration_ms: int,
    ) -> Optional[DiagnosisRunResponse]:
        with SessionLocal() as session:
            # case_id 对应 conversation_session.id。
            session_row = session.get(ConversationSessionModel, case_id)
            if session_row is None:
                return None

            created_at = datetime.utcnow()
            # 诊断主结果入 diagnosis_result。
            diagnosis_row = DiagnosisResultModel(
                session_id=case_id,
                triage_summary=triage_summary,
                preliminary_diagnosis=diagnosis.result.preliminary_diagnosis,
                possible_diseases={"items": [item.model_dump() for item in diagnosis.result.possible_diseases]},
                diagnosis_basis="；".join(diagnosis.result.diagnosis_basis),
                risk_level=diagnosis.result.risk_level,
                review_comments=None,
                final_advice=diagnosis.result.medical_advice,
                markdown_report=None,
                structured_report=diagnosis.model_dump(),
                reviewed_flag=0,
                created_at=created_at,
                updated_at=created_at,
            )
            session.add(diagnosis_row)
            session.flush()

            # 诊断过程同步记录到问诊流水。
            max_round = session.execute(
                select(func.max(ConsultationRecordModel.round_no)).where(
                    ConsultationRecordModel.session_id == case_id
                )
            ).scalar_one()
            next_round = int(max_round or 0) + 1

            consultation_row = ConsultationRecordModel(
                session_id=case_id,
                round_no=next_round,
                speaker_type="agent",
                speaker_name=diagnosis.agent_name,
                input_text=patient_input,
                output_text=diagnosis.result.preliminary_diagnosis,
                structured_data=diagnosis.model_dump(),
                intent_type="diagnosis",
                message_status="success",
                created_at=created_at,
            )
            session.add(consultation_row)
            session.flush()

            # 记录诊断执行日志，便于追踪耗时与输出。
            log_row = AgentExecutionLogModel(
                session_id=case_id,
                agent_name=diagnosis.agent_name,
                input_payload={"patient_input": patient_input, "triage_summary": triage_summary},
                output_payload=diagnosis.model_dump(),
                execution_status="success",
                duration_ms=duration_ms,
                error_message=None,
                created_at=created_at,
            )
            session.add(log_row)
            session.commit()
            session.refresh(diagnosis_row)
            session.refresh(consultation_row)
            session.refresh(log_row)

            return DiagnosisRunResponse(
                case_id=case_id,
                diagnosis_result_id=int(diagnosis_row.id),
                consultation_record_id=int(consultation_row.id),
                agent_execution_log_id=int(log_row.id),
                diagnosis=diagnosis,
                created_at=created_at,
            )

    def get_latest_diagnosis_result(self, *, case_id: int) -> Optional[DiagnosisRunResponse]:
        with SessionLocal() as session:
            # 读取最新 diagnosis_result 作为当前诊断结果。
            diagnosis_row = (
                session.execute(
                    select(DiagnosisResultModel)
                    .where(DiagnosisResultModel.session_id == case_id)
                    .order_by(DiagnosisResultModel.created_at.desc(), DiagnosisResultModel.id.desc())
                )
                .scalars()
                .first()
            )
            if diagnosis_row is None:
                return None

            structured_report = diagnosis_row.structured_report
            if structured_report is None:
                return None
            diagnosis_payload = extract_diagnosis_payload(structured_report)
            if diagnosis_payload is None:
                return None
            diagnosis = DiagnosisResponse.model_validate(diagnosis_payload)

            consultation_row = (
                session.execute(
                    select(ConsultationRecordModel)
                    .where(
                        ConsultationRecordModel.session_id == case_id,
                        ConsultationRecordModel.intent_type == "diagnosis",
                        ConsultationRecordModel.speaker_name == diagnosis.agent_name,
                    )
                    .order_by(ConsultationRecordModel.created_at.desc(), ConsultationRecordModel.id.desc())
                )
                .scalars()
                .first()
            )
            if consultation_row is None:
                return None

            log_row = (
                session.execute(
                    select(AgentExecutionLogModel)
                    .where(
                        AgentExecutionLogModel.session_id == case_id,
                        AgentExecutionLogModel.agent_name == diagnosis.agent_name,
                    )
                    .order_by(AgentExecutionLogModel.created_at.desc(), AgentExecutionLogModel.id.desc())
                )
                .scalars()
                .first()
            )
            if log_row is None:
                return None

            return DiagnosisRunResponse(
                case_id=case_id,
                diagnosis_result_id=int(diagnosis_row.id),
                consultation_record_id=int(consultation_row.id),
                agent_execution_log_id=int(log_row.id),
                diagnosis=diagnosis,
                created_at=diagnosis_row.created_at,
            )
