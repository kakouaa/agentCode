"""报告结果持久化仓储。"""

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
    StructuredMedicalRecordModel,
)
from .structured_report_repository import (
    extract_report_payload,
    merge_structured_report_for_report,
)
from ..schemas import ReportResponse, ReportRunResponse


class ReportRepository:
    """负责报告结果的写入与读取。"""

    def save_report_result(
        self,
        *,
        case_id: int,
        report_input: str,
        report: ReportResponse,
        duration_ms: int,
    ) -> Optional[ReportRunResponse]:
        with SessionLocal() as session:
            session_row = session.get(ConversationSessionModel, case_id)
            if session_row is None:
                return None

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

            created_at = datetime.utcnow()
            # 报告结果回写诊断结果表，形成阶段性最终报告。
            diagnosis_row.markdown_report = report.result.markdown_report
            diagnosis_row.structured_report = merge_structured_report_for_report(
                existing_structured_report=diagnosis_row.structured_report,
                report_payload=report.model_dump(),
            )
            diagnosis_row.updated_at = created_at
            session.flush()

            # 报告阶段产出同步写入结构化病历，状态置为 final。
            medical_record_row = StructuredMedicalRecordModel(
                session_id=case_id,
                user_id=int(session_row.user_id),
                chief_complaint=session_row.chief_complaint,
                symptom_summary=report.result.summary,
                structured_json=report.result.structured_record,
                data_source="report_agent",
                record_status="final",
                created_at=created_at,
                updated_at=created_at,
            )
            session.add(medical_record_row)
            session.flush()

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
                speaker_name=report.agent_name,
                input_text=report_input,
                output_text=report.result.summary,
                structured_data=report.model_dump(),
                intent_type="report",
                message_status="success",
                created_at=created_at,
            )
            session.add(consultation_row)
            session.flush()

            log_row = AgentExecutionLogModel(
                session_id=case_id,
                agent_name=report.agent_name,
                input_payload={"report_input": report_input},
                output_payload=report.model_dump(),
                execution_status="success",
                duration_ms=duration_ms,
                error_message=None,
                created_at=created_at,
            )
            session.add(log_row)
            session.commit()
            session.refresh(diagnosis_row)
            session.refresh(medical_record_row)
            session.refresh(consultation_row)
            session.refresh(log_row)

            return ReportRunResponse(
                case_id=case_id,
                diagnosis_result_id=int(diagnosis_row.id),
                medical_record_id=int(medical_record_row.id),
                consultation_record_id=int(consultation_row.id),
                agent_execution_log_id=int(log_row.id),
                report=report,
                created_at=created_at,
            )

    def get_latest_report_result(self, *, case_id: int) -> Optional[ReportRunResponse]:
        with SessionLocal() as session:
            diagnosis_row = (
                session.execute(
                    select(DiagnosisResultModel)
                    .where(
                        DiagnosisResultModel.session_id == case_id,
                        DiagnosisResultModel.markdown_report.is_not(None),
                    )
                    .order_by(DiagnosisResultModel.updated_at.desc(), DiagnosisResultModel.id.desc())
                )
                .scalars()
                .first()
            )
            if diagnosis_row is None:
                return None

            structured_report = diagnosis_row.structured_report
            if structured_report is None:
                return None
            report_payload = extract_report_payload(structured_report)
            if report_payload is None:
                return None
            report = ReportResponse.model_validate(report_payload)

            medical_record_row = (
                session.execute(
                    select(StructuredMedicalRecordModel)
                    .where(
                        StructuredMedicalRecordModel.session_id == case_id,
                        StructuredMedicalRecordModel.data_source == "report_agent",
                    )
                    .order_by(StructuredMedicalRecordModel.created_at.desc(), StructuredMedicalRecordModel.id.desc())
                )
                .scalars()
                .first()
            )
            if medical_record_row is None:
                return None

            consultation_row = (
                session.execute(
                    select(ConsultationRecordModel)
                    .where(
                        ConsultationRecordModel.session_id == case_id,
                        ConsultationRecordModel.intent_type == "report",
                        ConsultationRecordModel.speaker_name == report.agent_name,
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
                        AgentExecutionLogModel.agent_name == report.agent_name,
                    )
                    .order_by(AgentExecutionLogModel.created_at.desc(), AgentExecutionLogModel.id.desc())
                )
                .scalars()
                .first()
            )
            if log_row is None:
                return None

            return ReportRunResponse(
                case_id=case_id,
                diagnosis_result_id=int(diagnosis_row.id),
                medical_record_id=int(medical_record_row.id),
                consultation_record_id=int(consultation_row.id),
                agent_execution_log_id=int(log_row.id),
                report=report,
                created_at=diagnosis_row.updated_at,
            )
