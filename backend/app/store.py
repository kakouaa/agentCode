from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import uuid4

from sqlalchemy import func, select

from .db import SessionLocal
from .models import (
    AgentExecutionLogModel,
    ConsultationRecordModel,
    ConversationSessionModel,
    SysUserModel,
)
from .schemas import (
    Case,
    CaseCreate,
    Message,
    MessageCreate,
    RunRecord,
    RunResult,
    RunStatus,
    RunSummary,
)

DEFAULT_DEMO_USERNAME = "demo_patient"


def _payload_to_dict(payload: Any) -> Dict[str, Any]:
    if hasattr(payload, "model_dump"):
        return payload.model_dump()
    return payload.dict()


def _run_status_from_db(raw_status: str) -> RunStatus:
    lowered = (raw_status or "").lower()
    if lowered == "success":
        return RunStatus.succeeded
    if lowered == "succeeded":
        return RunStatus.succeeded
    if lowered == "running":
        return RunStatus.running
    if lowered == "queued":
        return RunStatus.queued
    if lowered == "failed":
        return RunStatus.failed
    return RunStatus.failed


def _role_to_speaker_type(role: str) -> str:
    lowered = role.lower()
    if lowered == "user":
        return "user"
    if lowered == "assistant":
        return "agent"
    if lowered == "system":
        return "system"
    return "agent"


def _speaker_type_to_role(speaker_type: str, speaker_name: Optional[str]) -> str:
    if speaker_name:
        return speaker_name
    lowered = (speaker_type or "").lower()
    if lowered == "user":
        return "user"
    if lowered == "system":
        return "system"
    return "assistant"


def _to_case(row: ConversationSessionModel) -> Case:
    return Case(
        id=int(row.id),
        title=row.title or "",
        description=row.context_summary or row.chief_complaint,
        user_id=int(row.user_id),
    )


def _to_message(row: ConsultationRecordModel) -> Message:
    content = row.output_text if row.output_text is not None else row.input_text
    return Message(
        id=int(row.id),
        role=_speaker_type_to_role(row.speaker_type, row.speaker_name),
        content=content or "",
        created_at=row.created_at,
    )


def _to_run_result(raw_output: Optional[Dict[str, Any]]) -> Optional[RunResult]:
    if raw_output is None:
        return None
    try:
        return RunResult(**raw_output)
    except Exception:
        return None


def _to_run_record(row: AgentExecutionLogModel) -> RunRecord:
    finished_at: Optional[datetime] = None
    if _run_status_from_db(row.execution_status) in (RunStatus.succeeded, RunStatus.failed):
        finished_at = row.created_at

    return RunRecord(
        run_id=str(row.id),
        status=_run_status_from_db(row.execution_status),
        created_at=row.created_at,
        finished_at=finished_at,
        error=row.error_message,
        output=_to_run_result(row.output_payload),
    )


def _ensure_default_user_id() -> int:
    with SessionLocal() as session:
        row = (
            session.execute(
                select(SysUserModel).where(SysUserModel.username == DEFAULT_DEMO_USERNAME)
            )
            .scalars()
            .first()
        )
        if row is not None:
            return int(row.id)

        user = SysUserModel(
            username=DEFAULT_DEMO_USERNAME,
            password_hash="demo_placeholder_hash",
            real_name="Demo Patient",
            role="patient",
            status=1,
        )
        session.add(user)
        session.commit()
        session.refresh(user)
        return int(user.id)


def _load_case_by_scope(
    *,
    session,
    case_id: int,
    user_id: Optional[int] = None,
) -> Optional[ConversationSessionModel]:
    """按 case_id 查询会话，并可选校验归属用户。"""
    row = session.get(ConversationSessionModel, case_id)
    if row is None:
        return None
    if user_id is not None and int(row.user_id) != user_id:
        return None
    return row


class CaseStore:
    """SQLAlchemy store mapped to medicalagent.sql tables."""

    def list_cases(self, user_id: Optional[int] = None) -> List[Case]:
        with SessionLocal() as session:
            statement = select(ConversationSessionModel)
            if user_id is not None:
                statement = statement.where(ConversationSessionModel.user_id == user_id)
            rows = session.execute(statement.order_by(ConversationSessionModel.id)).scalars().all()
            return [_to_case(row) for row in rows]

    def create_case(self, payload: CaseCreate, user_id: Optional[int] = None) -> Case:
        with SessionLocal() as session:
            data = _payload_to_dict(payload)
            target_user_id = user_id
            if target_user_id is None:
                requested_user_id = data.get("user_id")
                if isinstance(requested_user_id, int):
                    user_exists = session.get(SysUserModel, requested_user_id)
                    if user_exists is not None:
                        target_user_id = int(user_exists.id)
            if target_user_id is None:
                target_user_id = _ensure_default_user_id()

            session_no = f"S{uuid4().hex[:24]}"
            row = ConversationSessionModel(
                session_no=session_no,
                user_id=target_user_id,
                title=data["title"],
                chief_complaint=data.get("description"),
                context_summary=data.get("description"),
                session_status="ongoing",
                current_agent="triage_agent",
                start_time=datetime.utcnow(),
            )
            session.add(row)
            session.commit()
            session.refresh(row)
            return _to_case(row)

    def get_case(self, case_id: int, user_id: Optional[int] = None) -> Optional[Case]:
        with SessionLocal() as session:
            row = _load_case_by_scope(session=session, case_id=case_id, user_id=user_id)
            if row is None:
                return None
            return _to_case(row)

    def update_case(
        self,
        case_id: int,
        payload: CaseCreate,
        user_id: Optional[int] = None,
    ) -> Optional[Case]:
        with SessionLocal() as session:
            row = _load_case_by_scope(session=session, case_id=case_id, user_id=user_id)
            if row is None:
                return None

            data = _payload_to_dict(payload)
            row.title = data["title"]
            row.chief_complaint = data.get("description")
            row.context_summary = data.get("description")
            row.updated_at = datetime.utcnow()
            session.commit()
            session.refresh(row)
            return _to_case(row)

    def delete_case(self, case_id: int, user_id: Optional[int] = None) -> bool:
        with SessionLocal() as session:
            row = _load_case_by_scope(session=session, case_id=case_id, user_id=user_id)
            if row is None:
                return False
            session.delete(row)
            session.commit()
            return True

    def add_message(
        self,
        case_id: int,
        payload: MessageCreate,
        user_id: Optional[int] = None,
    ) -> Optional[Message]:
        with SessionLocal() as session:
            session_row = _load_case_by_scope(session=session, case_id=case_id, user_id=user_id)
            if session_row is None:
                return None

            data = _payload_to_dict(payload)
            role = str(data["role"])
            speaker_type = _role_to_speaker_type(role)

            max_round = session.execute(
                select(func.max(ConsultationRecordModel.round_no)).where(
                    ConsultationRecordModel.session_id == case_id
                )
            ).scalar_one()
            next_round = int(max_round or 0) + 1

            input_text: Optional[str] = None
            output_text: Optional[str] = None
            if speaker_type == "user":
                input_text = data["content"]
            else:
                output_text = data["content"]

            row = ConsultationRecordModel(
                session_id=case_id,
                round_no=next_round,
                speaker_type=speaker_type,
                speaker_name=role,
                input_text=input_text,
                output_text=output_text,
                message_status="success",
                created_at=datetime.utcnow(),
            )
            session.add(row)
            session.commit()
            session.refresh(row)
            return _to_message(row)

    def list_messages(self, case_id: int, user_id: Optional[int] = None) -> Optional[List[Message]]:
        with SessionLocal() as session:
            session_row = _load_case_by_scope(session=session, case_id=case_id, user_id=user_id)
            if session_row is None:
                return None

            rows = (
                session.execute(
                    select(ConsultationRecordModel)
                    .where(ConsultationRecordModel.session_id == case_id)
                    .order_by(
                        ConsultationRecordModel.round_no,
                        ConsultationRecordModel.id,
                    )
                )
                .scalars()
                .all()
            )
            return [_to_message(row) for row in rows]

    def run_once(self, case_id: int, user_id: Optional[int] = None) -> Optional[RunResult]:
        with SessionLocal() as session:
            session_row = _load_case_by_scope(session=session, case_id=case_id, user_id=user_id)
            if session_row is None:
                return None

        return RunResult(
            intake=["Presenting complaint captured", "Key history points requested"],
            differentials=["Upper respiratory infection", "Bronchitis"],
            next_steps=["Recommend CBC", "Monitor symptoms for 24 hours"],
            risk_flags=["Escalate if fever exceeds 39C"],
            disclaimer="Placeholder output for demo purposes; not medical advice.",
        )

    def create_run(self, case_id: int, user_id: Optional[int] = None) -> Optional[RunRecord]:
        with SessionLocal() as session:
            session_row = _load_case_by_scope(session=session, case_id=case_id, user_id=user_id)
            if session_row is None:
                return None

            row = AgentExecutionLogModel(
                session_id=case_id,
                agent_name="orchestrator",
                input_payload={"type": "full_pipeline"},
                output_payload=None,
                execution_status="queued",
                duration_ms=None,
                error_message=None,
                created_at=datetime.utcnow(),
            )
            session.add(row)
            session.commit()
            session.refresh(row)
            return _to_run_record(row)

    def get_run(self, case_id: int, run_id: str, user_id: Optional[int] = None) -> Optional[RunRecord]:
        if not run_id.isdigit():
            return None
        run_pk = int(run_id)

        with SessionLocal() as session:
            session_row = _load_case_by_scope(session=session, case_id=case_id, user_id=user_id)
            if session_row is None:
                return None

            row = session.get(AgentExecutionLogModel, run_pk)
            if row is None or int(row.session_id) != case_id:
                return None
            return _to_run_record(row)

    def list_runs(self, case_id: int, user_id: Optional[int] = None) -> Optional[List[RunSummary]]:
        with SessionLocal() as session:
            session_row = _load_case_by_scope(session=session, case_id=case_id, user_id=user_id)
            if session_row is None:
                return None

            rows = (
                session.execute(
                    select(AgentExecutionLogModel)
                    .where(AgentExecutionLogModel.session_id == case_id)
                    .order_by(AgentExecutionLogModel.created_at, AgentExecutionLogModel.id)
                )
                .scalars()
                .all()
            )
            return [
                RunSummary(
                    run_id=str(row.id),
                    status=_run_status_from_db(row.execution_status),
                    created_at=row.created_at,
                    finished_at=(
                        row.created_at
                        if _run_status_from_db(row.execution_status)
                        in (RunStatus.succeeded, RunStatus.failed)
                        else None
                    ),
                )
                for row in rows
            ]

    def mark_run_running(self, case_id: int, run_id: str) -> bool:
        if not run_id.isdigit():
            return False
        run_pk = int(run_id)

        with SessionLocal() as session:
            row = session.get(AgentExecutionLogModel, run_pk)
            if row is None or int(row.session_id) != case_id:
                return False
            row.execution_status = "running"
            row.error_message = None
            row.output_payload = None
            session.commit()
            return True

    def mark_run_succeeded(self, case_id: int, run_id: str, output: RunResult) -> bool:
        if not run_id.isdigit():
            return False
        run_pk = int(run_id)

        with SessionLocal() as session:
            row = session.get(AgentExecutionLogModel, run_pk)
            if row is None or int(row.session_id) != case_id:
                return False
            row.execution_status = "success"
            row.error_message = None
            row.output_payload = _payload_to_dict(output)
            session.commit()
            return True

    def mark_run_failed(self, case_id: int, run_id: str, error: str) -> bool:
        if not run_id.isdigit():
            return False
        run_pk = int(run_id)

        with SessionLocal() as session:
            row = session.get(AgentExecutionLogModel, run_pk)
            if row is None or int(row.session_id) != case_id:
                return False
            row.execution_status = "failed"
            row.error_message = error
            row.output_payload = None
            session.commit()
            return True


store = CaseStore()
