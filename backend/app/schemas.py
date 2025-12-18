from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class CaseBase(BaseModel):
    title: str
    description: Optional[str] = None


class CaseCreate(CaseBase):
    """Payload for creating or updating a case."""


class Case(CaseBase):
    id: int

    class Config:
        orm_mode = True


class MessageCreate(BaseModel):
    role: str  # e.g. "user" or "assistant"
    content: str


class Message(MessageCreate):
    id: int
    created_at: datetime


class RunResult(BaseModel):
    intake: list[str]
    differentials: list[str]
    next_steps: list[str]
    risk_flags: list[str]
    disclaimer: str

