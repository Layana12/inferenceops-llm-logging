from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    conversation_id: UUID | None = None
    provider: str | None = None
    model: str | None = None
    stream: bool = False


class ChatResponse(BaseModel):
    conversation_id: UUID
    message_id: UUID
    response: str
    status: str


class ConversationSummary(BaseModel):
    id: UUID
    title: str
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class MessageResponse(BaseModel):
    id: UUID
    conversation_id: UUID
    role: str
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ConversationDetail(ConversationSummary):
    messages: list[MessageResponse]


class InferenceLogIn(BaseModel):
    conversation_id: UUID | None = None
    provider: str = Field(min_length=1, max_length=40)
    model: str = Field(min_length=1, max_length=120)
    status: str = Field(pattern="^(success|error|cancelled)$")
    latency_ms: int | None = Field(default=None, ge=0)
    input_preview: str | None = None
    output_preview: str | None = None
    prompt_tokens: int | None = Field(default=None, ge=0)
    completion_tokens: int | None = Field(default=None, ge=0)
    total_tokens: int | None = Field(default=None, ge=0)
    error_message: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None


class InferenceLogOut(InferenceLogIn):
    id: UUID
    created_at: datetime

    model_config = {"from_attributes": True}


class MetricsSummary(BaseModel):
    total_requests: int
    successes: int
    errors: int
    cancelled: int
    average_latency_ms: float | None
    p95_latency_ms: float | None
    total_tokens: int
    requests_last_hour: int
