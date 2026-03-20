from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class ApiMeta(BaseModel):
    request_id: str
    timestamp: datetime


class ApiFieldViolation(BaseModel):
    field: str
    message: str
    code: Optional[str] = None


class ApiError(BaseModel):
    code: str
    message: str
    details: Optional[Dict[str, Any]] = None
    field_violations: List[ApiFieldViolation] = Field(default_factory=list)
    retryable: bool = False


class ApiEnvelope(BaseModel):
    success: bool
    meta: ApiMeta
    data: Optional[Dict[str, Any]] = None
    error: Optional[ApiError] = None

