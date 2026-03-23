"""RAG 业务服务。"""

from __future__ import annotations

from typing import Optional

from ..repositories import RagRepository
from ..schemas import RagIndexRequest, RagIndexResponse, RagRetrieveRequest, RagRetrieveResponse


class RagService:
    """负责 RAG 索引和检索编排。"""

    def __init__(self, rag_repository: Optional[RagRepository] = None) -> None:
        self._rag_repository = rag_repository or RagRepository()

    def index(self, payload: RagIndexRequest) -> RagIndexResponse:
        """执行文档索引。"""
        return self._rag_repository.index_documents(payload)

    def retrieve(self, payload: RagRetrieveRequest) -> RagRetrieveResponse:
        """执行知识检索。"""
        return self._rag_repository.retrieve(payload)
