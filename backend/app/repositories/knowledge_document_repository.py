"""知识库文档仓储模块。"""

from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path
from typing import Optional, cast
from uuid import uuid4

import chromadb
from chromadb.api.types import Embeddable, EmbeddingFunction
from chromadb.utils import embedding_functions
from sqlalchemy import select

from ..db import SessionLocal
from ..models import KnowledgeChunkModel, KnowledgeDocumentModel
from ..schemas import KnowledgeDocumentCreateRequest, KnowledgeDocumentUpdateRequest

DEFAULT_COLLECTION_NAME = "medical_knowledge"


def _project_root() -> Path:
    """获取项目根目录。"""
    return Path(__file__).resolve().parents[3]


def _resolve_chroma_path() -> str:
    """解析 Chroma 持久化目录。"""
    configured = os.getenv("CHROMA_PERSIST_DIR")
    path = Path(configured) if configured else _project_root() / "backend" / "chroma_db"
    path.mkdir(parents=True, exist_ok=True)
    return str(path)


def _resolve_collection_name() -> str:
    """解析 Chroma 集合名称。"""
    return os.getenv("CHROMA_COLLECTION_NAME", DEFAULT_COLLECTION_NAME)


class KnowledgeDocumentRepository:
    """负责知识库文档 CRUD 与向量清理。"""

    def __init__(self) -> None:
        embedding_function = cast(
            EmbeddingFunction[Embeddable],
            embedding_functions.DefaultEmbeddingFunction(),
        )
        self._client = chromadb.PersistentClient(path=_resolve_chroma_path())
        self._collection = self._client.get_or_create_collection(
            name=_resolve_collection_name(),
            embedding_function=embedding_function,
            metadata={"hnsw:space": "cosine"},
        )

    def _delete_vectors(self, *, doc_no: str) -> None:
        """删除文档在向量库中的所有向量。"""
        self._collection.delete(where={"doc_no": doc_no})

    def list_documents(self) -> list[KnowledgeDocumentModel]:
        """查询知识库文档列表。"""
        with SessionLocal() as session:
            return (
                session.execute(
                    select(KnowledgeDocumentModel).order_by(
                        KnowledgeDocumentModel.created_at.desc(),
                        KnowledgeDocumentModel.id.desc(),
                    )
                )
                .scalars()
                .all()
            )

    def get_by_id(self, *, document_id: int) -> Optional[KnowledgeDocumentModel]:
        """按 ID 查询知识库文档。"""
        with SessionLocal() as session:
            return session.get(KnowledgeDocumentModel, document_id)

    def get_by_doc_no(self, *, doc_no: str) -> Optional[KnowledgeDocumentModel]:
        """按文档编号查询知识库文档。"""
        with SessionLocal() as session:
            return (
                session.execute(select(KnowledgeDocumentModel).where(KnowledgeDocumentModel.doc_no == doc_no))
                .scalars()
                .first()
            )

    def create_document(self, payload: KnowledgeDocumentCreateRequest) -> KnowledgeDocumentModel:
        """创建知识库文档。"""
        with SessionLocal() as session:
            now = datetime.utcnow()
            content_text = payload.content_text
            summary = payload.summary
            if summary is None and content_text:
                summary = content_text[:500]

            row = KnowledgeDocumentModel(
                doc_no=payload.doc_no or f"DOC-{uuid4().hex[:24]}",
                title=payload.title,
                doc_type=payload.doc_type,
                source_name=payload.source_name,
                source_url=payload.source_url,
                author_org=payload.author_org,
                content_text=content_text,
                summary=summary,
                version=payload.version,
                effective_date=payload.effective_date,
                vector_status="pending",
                chunk_count=0,
                is_active=payload.is_active,
                created_at=now,
                updated_at=now,
            )
            session.add(row)
            session.commit()
            session.refresh(row)
            return row

    def update_document(
        self,
        *,
        document_id: int,
        payload: KnowledgeDocumentUpdateRequest,
    ) -> Optional[KnowledgeDocumentModel]:
        """按 ID 更新知识库文档。"""
        with SessionLocal() as session:
            row = session.get(KnowledgeDocumentModel, document_id)
            if row is None:
                return None

            old_doc_no = row.doc_no
            update_fields = payload.model_dump(exclude_unset=True)
            content_changed = "content_text" in update_fields

            for key, value in update_fields.items():
                setattr(row, key, value)

            if content_changed:
                if row.summary is None and row.content_text:
                    row.summary = row.content_text[:500]
                row.vector_status = "pending"
                row.chunk_count = 0

                chunk_rows = (
                    session.execute(
                        select(KnowledgeChunkModel).where(
                            KnowledgeChunkModel.document_id == row.id
                        )
                    )
                    .scalars()
                    .all()
                )
                for chunk_row in chunk_rows:
                    session.delete(chunk_row)

            row.updated_at = datetime.utcnow()
            session.commit()
            session.refresh(row)

        if content_changed or row.doc_no != old_doc_no:
            self._delete_vectors(doc_no=old_doc_no)
        return row

    def delete_document(self, *, document_id: int) -> bool:
        """按 ID 删除知识库文档。"""
        with SessionLocal() as session:
            row = session.get(KnowledgeDocumentModel, document_id)
            if row is None:
                return False

            doc_no = row.doc_no
            session.delete(row)
            session.commit()

        self._delete_vectors(doc_no=doc_no)
        return True
