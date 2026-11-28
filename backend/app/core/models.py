
from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, Field


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ConversationCreate(BaseModel):
    contact_name: str = Field(min_length=1, max_length=100)
    contact_id: Optional[str] = None


class MessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=10000)
    role: str = "user"


class SuggestRequest(BaseModel):
    conversation_id: str
    message: str = Field(min_length=1, max_length=10000)
    contact_name: Optional[str] = None


class SuggestResponse(BaseModel):
    conversation_id: str
    suggested_reply: str
    provider: str
    created_at: datetime = Field(default_factory=utc_now)


class MessageResponse(BaseModel):
    message_id: str
    conversation_id: str
    role: str
    content: str
    created_at: datetime = Field(default_factory=utc_now)


class ConversationResponse(BaseModel):
    conversation_id: str
    contact_name: str
    created_at: datetime = Field(default_factory=utc_now)