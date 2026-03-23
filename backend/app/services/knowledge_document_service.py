"""知识库文档业务服务模块。"""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Optional
from uuid import uuid4

from ..models import KnowledgeDocumentModel
from ..repositories import KnowledgeDocumentRepository, RagRepository
from ..schemas import (
    KnowledgeDocumentCreateRequest,
    KnowledgeDocumentResponse,
    KnowledgeDocumentUploadResponse,
    KnowledgeDocumentUpdateRequest,
    RagDocumentCreate,
    RagIndexRequest,
)


class KnowledgeDocumentService:
    """负责知识库文档 CRUD 业务编排。"""

    def __init__(
        self,
        repository: Optional[KnowledgeDocumentRepository] = None,
        rag_repository: Optional[RagRepository] = None,
    ) -> None:
        self._repository = repository or KnowledgeDocumentRepository()
        self._rag_repository = rag_repository or RagRepository()

    @staticmethod
    def _to_response(row: KnowledgeDocumentModel) -> KnowledgeDocumentResponse:
        """将知识库文档实体转换为响应模型。"""
        return KnowledgeDocumentResponse(
            id=int(row.id),
            doc_no=row.doc_no,
            title=row.title,
            doc_type=row.doc_type,
            source_name=row.source_name,
            source_url=row.source_url,
            author_org=row.author_org,
            content_text=row.content_text,
            summary=row.summary,
            version=row.version,
            effective_date=row.effective_date,
            vector_status=row.vector_status,
            chunk_count=int(row.chunk_count),
            is_active=int(row.is_active),
            created_at=row.created_at,
            updated_at=row.updated_at,
        )

    def create_document(self, payload: KnowledgeDocumentCreateRequest) -> KnowledgeDocumentResponse:
        """创建知识库文档。"""
        if payload.doc_no is not None:
            existing = self._repository.get_by_doc_no(doc_no=payload.doc_no)
            if existing is not None:
                raise ValueError("Document number already exists.")

        row = self._repository.create_document(payload)
        return self._to_response(row)

    def list_documents(self) -> list[KnowledgeDocumentResponse]:
        """查询知识库文档列表。"""
        rows = self._repository.list_documents()
        return [self._to_response(row) for row in rows]

    def get_document(self, *, document_id: int) -> Optional[KnowledgeDocumentResponse]:
        """按 ID 查询知识库文档。"""
        row = self._repository.get_by_id(document_id=document_id)
        if row is None:
            return None
        return self._to_response(row)

    def update_document(
        self,
        *,
        document_id: int,
        payload: KnowledgeDocumentUpdateRequest,
    ) -> Optional[KnowledgeDocumentResponse]:
        """按 ID 更新知识库文档。"""
        if payload.doc_no is not None:
            existing = self._repository.get_by_doc_no(doc_no=payload.doc_no)
            if existing is not None and int(existing.id) != document_id:
                raise ValueError("Document number already exists.")

        row = self._repository.update_document(
            document_id=document_id,
            payload=payload,
        )
        if row is None:
            return None
        return self._to_response(row)

    def delete_document(self, *, document_id: int) -> bool:
        """按 ID 删除知识库文档。"""
        return self._repository.delete_document(document_id=document_id)

    @staticmethod
    def _extract_text_from_file(*, filename: str, content: bytes) -> str:
        """从上传文件中提取文本内容。"""
        suffix = Path(filename).suffix.lower()
        allowed_suffixes = {
            ".txt",
            ".md",
            ".markdown",
            ".json",
            ".csv",
            ".tsv",
            ".log",
            ".xml",
            ".yaml",
            ".yml",
        }
        if suffix not in allowed_suffixes:
            raise ValueError("Unsupported file type. Only text files are supported.")
        text = content.decode("utf-8")
        if not text.strip():
            raise ValueError("Uploaded file is empty.")
        return text

    def upload_and_index_document(
        self,
        *,
        filename: str,
        content: bytes,
        doc_no: Optional[str],
        title: Optional[str],
        doc_type: Optional[str],
        department: Optional[str],
        language: Optional[str],
        source_name: Optional[str],
        source_url: Optional[str],
        author_org: Optional[str],
        version: Optional[str],
        effective_date: Optional[date],
        keywords: list[str],
        namespace: Optional[str],
        chunk_size: int,
        embedding_model: Optional[str],
    ) -> KnowledgeDocumentUploadResponse:
        """上传文本文件并完成 RAG 索引。"""
        text = self._extract_text_from_file(filename=filename, content=content)
        final_title = title or Path(filename).stem
        final_doc_type = doc_type or "manual"
        target_doc_no = doc_no or f"DOC-{uuid4().hex[:24]}"

        index_response = self._rag_repository.index_documents(
            RagIndexRequest(
                documents=[
                    RagDocumentCreate(
                        source_id=target_doc_no,
                        title=final_title,
                        content=text,
                        source_type=final_doc_type,
                        department=department,
                        language=language,
                        source_name=source_name,
                        source_url=source_url,
                        author_org=author_org,
                        version=version,
                        effective_date=effective_date,
                        keywords=keywords,
                    )
                ],
                embedding_model=embedding_model,
                namespace=namespace,
                chunk_size=chunk_size,
            )
        )

        row = self._repository.get_by_doc_no(doc_no=target_doc_no)
        if row is None:
            raise ValueError("Failed to locate indexed document.")

        return KnowledgeDocumentUploadResponse(
            job_id=index_response.job_id,
            accepted_count=index_response.accepted_count,
            document=self._to_response(row),
        )
