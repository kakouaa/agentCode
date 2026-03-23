"""审核结果持久化仓储。"""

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
from .structured_report_repository import (
    extract_review_payload,
    merge_structured_report_for_review,
)
from ..schemas import ReviewResponse, ReviewRunResponse


class ReviewRepository:
    """负责审核结果的写入与读取。"""

    def save_review_result(
        self,
        *,
        case_id: int,
        review_input: str,
        review: ReviewResponse,
        duration_ms: int,
    ) -> Optional[ReviewRunResponse]:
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
            # 审核结果回写诊断记录。
            diagnosis_row.review_comments = review.result.review_comments
            diagnosis_row.final_advice = review.result.revised_advice
            diagnosis_row.risk_level = review.result.risk_level
            diagnosis_row.reviewed_flag = 1
            diagnosis_row.updated_at = created_at
            diagnosis_row.structured_report = merge_structured_report_for_review(
                existing_structured_report=diagnosis_row.structured_report,
                review_payload=review.model_dump(),
            )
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
                speaker_name=review.agent_name,
                input_text=review_input,
                output_text=review.result.review_comments,
                structured_data=review.model_dump(),
                intent_type="review",
                message_status="success",
                created_at=created_at,
            )
            session.add(consultation_row)
            session.flush()

            log_row = AgentExecutionLogModel(
                session_id=case_id,
                agent_name=review.agent_name,
                input_payload={"review_input": review_input},
                output_payload=review.model_dump(),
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

            return ReviewRunResponse(
                case_id=case_id,
                diagnosis_result_id=int(diagnosis_row.id),
                consultation_record_id=int(consultation_row.id),
                agent_execution_log_id=int(log_row.id),
                review=review,
                created_at=created_at,
            )

    def get_latest_review_result(self, *, case_id: int) -> Optional[ReviewRunResponse]:
        with SessionLocal() as session:
            diagnosis_row = (
                session.execute(
                    select(DiagnosisResultModel)
                    .where(
                        DiagnosisResultModel.session_id == case_id,
                        DiagnosisResultModel.reviewed_flag == 1,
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
            review_payload = extract_review_payload(structured_report)
            if review_payload is None:
                return None
            review = ReviewResponse.model_validate(review_payload)

            consultation_row = (
                session.execute(
                    select(ConsultationRecordModel)
                    .where(
                        ConsultationRecordModel.session_id == case_id,
                        ConsultationRecordModel.intent_type == "review",
                        ConsultationRecordModel.speaker_name == review.agent_name,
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
                        AgentExecutionLogModel.agent_name == review.agent_name,
                    )
                    .order_by(AgentExecutionLogModel.created_at.desc(), AgentExecutionLogModel.id.desc())
                )
                .scalars()
                .first()
            )
            if log_row is None:
                return None

            return ReviewRunResponse(
                case_id=case_id,
                diagnosis_result_id=int(diagnosis_row.id),
                consultation_record_id=int(consultation_row.id),
                agent_execution_log_id=int(log_row.id),
                review=review,
                created_at=diagnosis_row.updated_at,
            )
