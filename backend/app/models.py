from __future__ import annotations

from datetime import date, datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    JSON,
    BigInteger,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base

ID_TYPE = BigInteger


class SysUserModel(Base):
    __tablename__ = "sys_user"

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    real_name: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    gender: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    age: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    email: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="patient", index=True)
    avatar_url: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    status: Mapped[int] = mapped_column(Integer, nullable=False, default=1, index=True)
    last_login_time: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    sessions: Mapped[List["ConversationSessionModel"]] = relationship(
        "ConversationSessionModel",
        back_populates="user",
    )
    medical_records: Mapped[List["StructuredMedicalRecordModel"]] = relationship(
        "StructuredMedicalRecordModel",
        back_populates="user",
    )
    access_tokens: Mapped[List["UserAccessTokenModel"]] = relationship(
        "UserAccessTokenModel",
        back_populates="user",
        cascade="all, delete-orphan",
    )


class UserAccessTokenModel(Base):
    __tablename__ = "user_access_token"

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ID_TYPE,
        ForeignKey("sys_user.id"),
        nullable=False,
        index=True,
    )
    jti: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    token_type: Mapped[str] = mapped_column(String(20), nullable=False, default="access")
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)

    user: Mapped[SysUserModel] = relationship("SysUserModel", back_populates="access_tokens")


class ConversationSessionModel(Base):
    __tablename__ = "conversation_session"

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    session_no: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    user_id: Mapped[int] = mapped_column(
        ID_TYPE,
        ForeignKey("sys_user.id"),
        nullable=False,
        index=True,
    )
    title: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    chief_complaint: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    session_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="ongoing",
        index=True,
    )
    current_agent: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    context_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    start_time: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    end_time: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    user: Mapped[SysUserModel] = relationship("SysUserModel", back_populates="sessions")
    consultation_records: Mapped[List["ConsultationRecordModel"]] = relationship(
        "ConsultationRecordModel",
        back_populates="session",
        cascade="all, delete-orphan",
    )
    diagnosis_results: Mapped[List["DiagnosisResultModel"]] = relationship(
        "DiagnosisResultModel",
        back_populates="session",
        cascade="all, delete-orphan",
    )
    review_results: Mapped[List["ReviewResultModel"]] = relationship(
        "ReviewResultModel",
        back_populates="session",
        cascade="all, delete-orphan",
    )
    report_results: Mapped[List["ReportResultModel"]] = relationship(
        "ReportResultModel",
        back_populates="session",
        cascade="all, delete-orphan",
    )
    structured_records: Mapped[List["StructuredMedicalRecordModel"]] = relationship(
        "StructuredMedicalRecordModel",
        back_populates="session",
        cascade="all, delete-orphan",
    )
    agent_logs: Mapped[List["AgentExecutionLogModel"]] = relationship(
        "AgentExecutionLogModel",
        back_populates="session",
        cascade="all, delete-orphan",
    )


class ConsultationRecordModel(Base):
    __tablename__ = "consultation_record"
    __table_args__ = (
        UniqueConstraint(
            "session_id",
            "round_no",
            "speaker_type",
            "speaker_name",
            name="uk_session_round_speaker",
        ),
    )

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(
        ID_TYPE,
        ForeignKey("conversation_session.id"),
        nullable=False,
        index=True,
    )
    round_no: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    speaker_type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    speaker_name: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    input_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    output_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    structured_data: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    intent_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    message_status: Mapped[str] = mapped_column(String(20), nullable=False, default="success")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)

    session: Mapped[ConversationSessionModel] = relationship(
        "ConversationSessionModel",
        back_populates="consultation_records",
    )


class DiagnosisResultModel(Base):
    __tablename__ = "diagnosis_result"

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(
        ID_TYPE,
        ForeignKey("conversation_session.id"),
        nullable=False,
        index=True,
    )
    triage_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    preliminary_diagnosis: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    possible_diseases: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    diagnosis_basis: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    risk_level: Mapped[Optional[str]] = mapped_column(String(20), nullable=True, index=True)
    review_comments: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    final_advice: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    markdown_report: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    structured_report: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    reviewed_flag: Mapped[int] = mapped_column(Integer, nullable=False, default=0, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    session: Mapped[ConversationSessionModel] = relationship(
        "ConversationSessionModel",
        back_populates="diagnosis_results",
    )


class StructuredMedicalRecordModel(Base):
    __tablename__ = "structured_medical_record"

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(
        ID_TYPE,
        ForeignKey("conversation_session.id"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[int] = mapped_column(
        ID_TYPE,
        ForeignKey("sys_user.id"),
        nullable=False,
        index=True,
    )
    chief_complaint: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    present_illness: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    past_history: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    allergy_history: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    medication_history: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    family_history: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    personal_history: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    marital_history: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    menstrual_history: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    physical_signs: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    symptom_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    structured_json: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    data_source: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    record_status: Mapped[str] = mapped_column(String(20), nullable=False, default="final", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    session: Mapped[ConversationSessionModel] = relationship(
        "ConversationSessionModel",
        back_populates="structured_records",
    )
    user: Mapped[SysUserModel] = relationship("SysUserModel", back_populates="medical_records")


class ReviewResultModel(Base):
    __tablename__ = "review_result"

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(
        ID_TYPE,
        ForeignKey("conversation_session.id"),
        nullable=False,
        index=True,
    )
    risk_level: Mapped[Optional[str]] = mapped_column(String(20), nullable=True, index=True)
    logic_consistency: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    safety_flags: Mapped[Optional[List[str]]] = mapped_column(JSON, nullable=True)
    hallucination_flags: Mapped[Optional[List[str]]] = mapped_column(JSON, nullable=True)
    review_comments: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    revised_advice: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    structured_payload: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    session: Mapped[ConversationSessionModel] = relationship(
        "ConversationSessionModel",
        back_populates="review_results",
    )


class ReportResultModel(Base):
    __tablename__ = "report_result"

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(
        ID_TYPE,
        ForeignKey("conversation_session.id"),
        nullable=False,
        index=True,
    )
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    key_findings: Mapped[Optional[List[str]]] = mapped_column(JSON, nullable=True)
    risk_alerts: Mapped[Optional[List[str]]] = mapped_column(JSON, nullable=True)
    recommended_plan: Mapped[Optional[List[str]]] = mapped_column(JSON, nullable=True)
    follow_up: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    markdown_report: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    structured_record: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    structured_payload: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    session: Mapped[ConversationSessionModel] = relationship(
        "ConversationSessionModel",
        back_populates="report_results",
    )


class KnowledgeDocumentModel(Base):
    __tablename__ = "knowledge_document"

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    doc_no: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    doc_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    source_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    source_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    author_org: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    content_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    version: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    effective_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    vector_status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending", index=True)
    chunk_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_active: Mapped[int] = mapped_column(Integer, nullable=False, default=1, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    chunks: Mapped[List["KnowledgeChunkModel"]] = relationship(
        "KnowledgeChunkModel",
        back_populates="document",
        cascade="all, delete-orphan",
    )


class KnowledgeChunkModel(Base):
    __tablename__ = "knowledge_chunk"
    __table_args__ = (
        UniqueConstraint("document_id", "chunk_no", name="uk_document_chunk_no"),
    )

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    document_id: Mapped[int] = mapped_column(
        ID_TYPE,
        ForeignKey("knowledge_document.id"),
        nullable=False,
        index=True,
    )
    chunk_no: Mapped[int] = mapped_column(Integer, nullable=False)
    chunk_text: Mapped[str] = mapped_column(Text, nullable=False)
    keywords: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    vector_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    token_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)

    document: Mapped[KnowledgeDocumentModel] = relationship(
        "KnowledgeDocumentModel",
        back_populates="chunks",
    )


class AgentExecutionLogModel(Base):
    __tablename__ = "agent_execution_log"

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(
        ID_TYPE,
        ForeignKey("conversation_session.id"),
        nullable=False,
        index=True,
    )
    agent_name: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    input_payload: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    output_payload: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    execution_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="success",
        index=True,
    )
    duration_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)

    session: Mapped[ConversationSessionModel] = relationship(
        "ConversationSessionModel",
        back_populates="agent_logs",
    )
