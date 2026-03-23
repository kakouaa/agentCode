"""RAG 知识库仓储（ChromaDB 向量检索）。"""

from __future__ import annotations

import os
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Optional, cast
from uuid import uuid4

import chromadb
from chromadb import Metadata as ChromaMetadata
from chromadb.api.types import Document, Embeddable, EmbeddingFunction, QueryResult
from chromadb.utils import embedding_functions
from sqlalchemy import select

from ..db import SessionLocal
from ..models import KnowledgeChunkModel, KnowledgeDocumentModel
from ..schemas import RagChunkResult, RagIndexRequest, RagIndexResponse, RagRetrieveRequest, RagRetrieveResponse

TOKEN_PATTERN = re.compile(r"[A-Za-z0-9]+|[\u4e00-\u9fff]")
DEFAULT_COLLECTION_NAME = "medical_knowledge"


def _tokenize(text: str) -> set[str]:
    """将文本切分为 token 集合，用于补充过滤。"""
    lowered = text.lower()
    return {token for token in TOKEN_PATTERN.findall(lowered) if token}


def _split_chunks(text: str, chunk_size: int) -> list[str]:
    """按固定窗口对文档进行分块。"""
    cleaned = text.strip()
    if not cleaned:
        return []

    chunks: list[str] = []
    overlap = min(80, max(20, chunk_size // 6))
    start = 0
    length = len(cleaned)
    while start < length:
        end = min(start + chunk_size, length)
        chunk = cleaned[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= length:
            break
        start = max(end - overlap, start + 1)
    return chunks


def _project_root() -> Path:
    """获取项目根目录。"""
    return Path(__file__).resolve().parents[3]


def _resolve_chroma_path() -> str:
    """解析 Chroma 持久化目录。"""
    configured = os.getenv("CHROMA_PERSIST_DIR")
    if configured:
        path = Path(configured)
    else:
        path = _project_root() / "backend" / "chroma_db"
    path.mkdir(parents=True, exist_ok=True)
    return str(path)


def _resolve_collection_name() -> str:
    """解析 Chroma 集合名称。"""
    return os.getenv("CHROMA_COLLECTION_NAME", DEFAULT_COLLECTION_NAME)


def _safe_string(value: Any) -> str:
    """将任意类型转换为可用字符串。"""
    if isinstance(value, str):
        return value
    return ""


def _safe_optional_string(value: Any) -> Optional[str]:
    """将任意类型转换为可选字符串。"""
    if isinstance(value, str):
        return value or None
    return None


def _safe_int(value: Any, default: int = 0) -> int:
    """将任意类型转换为整数。"""
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        stripped = value.strip()
        if stripped.isdigit():
            return int(stripped)
    return default


def _build_where(payload: RagRetrieveRequest) -> Optional[dict[str, Any]]:
    """构建 Chroma where 过滤条件。"""
    if payload.filters is None:
        return None

    filters: list[dict[str, Any]] = []
    if payload.filters.source_type:
        filters.append({"source_type": payload.filters.source_type})
    if payload.filters.language:
        filters.append({"language": payload.filters.language})

    if not filters:
        return None
    if len(filters) == 1:
        return filters[0]
    return {"$and": filters}


def _distance_to_score(distance: float) -> float:
    """将余弦距离转换为 0~1 分值。"""
    score = 1.0 - (distance / 2.0)
    if score < 0:
        return 0.0
    if score > 1:
        return 1.0
    return round(score, 6)


class RagRepository:
    """负责知识文档索引与向量检索。"""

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

    def index_documents(self, payload: RagIndexRequest) -> RagIndexResponse:
        """将文档切分后写入 MySQL 与 ChromaDB。"""
        accepted_count = 0
        now = datetime.utcnow()
        namespace = payload.namespace or ""

        with SessionLocal() as session:
            for item in payload.documents:
                doc_no = item.source_id or f"DOC-{uuid4().hex[:24]}"
                existing_doc = (
                    session.execute(select(KnowledgeDocumentModel).where(KnowledgeDocumentModel.doc_no == doc_no))
                    .scalars()
                    .first()
                )

                if existing_doc is None:
                    doc_row = KnowledgeDocumentModel(
                        doc_no=doc_no,
                        title=item.title,
                        doc_type=item.source_type,
                        source_name=item.source_name,
                        source_url=item.source_url,
                        author_org=item.author_org,
                        content_text=item.content,
                        summary=item.content[:500],
                        version=item.version,
                        effective_date=item.effective_date,
                        vector_status="pending",
                        chunk_count=0,
                        is_active=1,
                        created_at=now,
                        updated_at=now,
                    )
                    session.add(doc_row)
                    session.flush()
                else:
                    doc_row = existing_doc
                    doc_row.title = item.title
                    doc_row.doc_type = item.source_type
                    doc_row.source_name = item.source_name
                    doc_row.source_url = item.source_url
                    doc_row.author_org = item.author_org
                    doc_row.content_text = item.content
                    doc_row.summary = item.content[:500]
                    doc_row.version = item.version
                    doc_row.effective_date = item.effective_date
                    doc_row.vector_status = "pending"
                    doc_row.is_active = 1
                    doc_row.updated_at = now
                    old_chunks = (
                        session.execute(
                            select(KnowledgeChunkModel).where(KnowledgeChunkModel.document_id == doc_row.id)
                        )
                        .scalars()
                        .all()
                    )
                    for old_chunk in old_chunks:
                        session.delete(old_chunk)
                    session.flush()

                chunk_texts = _split_chunks(item.content, payload.chunk_size)
                vector_ids: list[str] = []
                vector_docs: list[str] = []
                vector_metas: list[ChromaMetadata] = []
                keyword_text = ",".join(item.keywords) if item.keywords else ""
                language = item.language or ""
                department = item.department or ""
                effective_date = item.effective_date.isoformat() if item.effective_date is not None else ""

                for chunk_no, chunk_text in enumerate(chunk_texts, start=1):
                    vector_id = f"{doc_no}:{chunk_no}"
                    chunk_row = KnowledgeChunkModel(
                        document_id=int(doc_row.id),
                        chunk_no=chunk_no,
                        chunk_text=chunk_text,
                        keywords=keyword_text or None,
                        vector_id=vector_id,
                        token_count=len(_tokenize(chunk_text)),
                        created_at=now,
                    )
                    session.add(chunk_row)
                    vector_ids.append(vector_id)
                    vector_docs.append(chunk_text)
                    metadata: ChromaMetadata = {
                        "doc_no": doc_no,
                        "title": item.title,
                        "source_type": item.source_type,
                        "department": department,
                        "language": language,
                        "source_name": _safe_string(item.source_name),
                        "source_url": _safe_string(item.source_url),
                        "author_org": _safe_string(item.author_org),
                        "effective_date": effective_date,
                        "keywords": keyword_text,
                        "chunk_no": chunk_no,
                        "namespace": namespace,
                    }
                    vector_metas.append(metadata)

                self._collection.delete(where={"doc_no": doc_no})
                if vector_ids:
                    self._collection.upsert(
                        ids=vector_ids,
                        documents=vector_docs,
                        metadatas=vector_metas,
                    )

                doc_row.chunk_count = len(chunk_texts)
                doc_row.vector_status = "completed"
                doc_row.updated_at = now
                accepted_count += 1

            session.commit()

        return RagIndexResponse(job_id=str(uuid4()), accepted_count=accepted_count)

    def retrieve(self, payload: RagRetrieveRequest) -> RagRetrieveResponse:
        """在 ChromaDB 中按向量相似度检索。"""
        where = _build_where(payload)
        query_result = cast(
            QueryResult,
            self._collection.query(
                query_texts=[payload.query],
                n_results=payload.top_k,
                where=where,
                include=["documents", "metadatas", "distances"],
            ),
        )

        documents_2d = query_result.get("documents")
        metadatas_2d = query_result.get("metadatas")
        distances_2d = query_result.get("distances")

        documents: list[Document] = []
        metadatas: list[ChromaMetadata] = []
        distances: list[float] = []
        if documents_2d and len(documents_2d) > 0:
            documents = documents_2d[0]
        if metadatas_2d and len(metadatas_2d) > 0:
            metadatas = metadatas_2d[0]
        if distances_2d and len(distances_2d) > 0:
            distances = distances_2d[0]

        department_tokens = (
            _tokenize(payload.filters.department) if payload.filters and payload.filters.department else set()
        )

        chunks: list[RagChunkResult] = []
        for document, metadata, distance in zip(documents, metadatas, distances):
            if metadata is None:
                continue
            if department_tokens:
                searchable = " ".join(
                    [
                        _safe_string(metadata.get("department")),
                        _safe_string(metadata.get("keywords")),
                        _safe_string(document),
                        _safe_string(metadata.get("title")),
                    ]
                )
                if not department_tokens.intersection(_tokenize(searchable)):
                    continue

            chunk_no = _safe_int(metadata.get("chunk_no"), default=0)
            chunks.append(
                RagChunkResult(
                    source_id=_safe_string(metadata.get("doc_no")),
                    title=_safe_string(metadata.get("title")),
                    section=f"chunk_{chunk_no}",
                    snippet=_safe_string(document),
                    score=_distance_to_score(float(distance)),
                    source_type=_safe_string(metadata.get("source_type")),
                    published_at=_safe_optional_string(metadata.get("effective_date")),
                )
            )

        return RagRetrieveResponse(chunks=chunks)
