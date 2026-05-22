from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc
from sqlalchemy.orm import Session
from datetime import UTC, datetime
import time
from starlette.responses import StreamingResponse

from app import models
from app.config import Settings, get_settings
from app.db import get_db
from app.schemas import ChatRequest, ChatResponse
from app.services.llm_client import LLMRouter, call_llm_with_logging
from app.schemas import InferenceLogIn
from app.services.inference_logger import best_effort_log
from app.services.redaction import preview

router = APIRouter(prefix="/api/chat", tags=["chat"])


def _conversation_title(message: str) -> str:
    title = " ".join(message.strip().split())
    return title[:80] or "New conversation"


def _get_or_create_conversation(db: Session, conversation_id: UUID | None, message: str) -> models.Conversation:
    if conversation_id:
        conversation = db.get(models.Conversation, conversation_id)
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
        if conversation.status == "cancelled":
            raise HTTPException(status_code=409, detail="Conversation is cancelled")
        return conversation
    conversation = models.Conversation(title=_conversation_title(message))
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    return conversation


def _context_messages(db: Session, conversation_id: UUID) -> list[dict[str, str]]:
    messages = (
        db.query(models.ChatMessage)
        .filter(models.ChatMessage.conversation_id == conversation_id)
        .order_by(desc(models.ChatMessage.created_at))
        .limit(8)
        .all()
    )
    return [{"role": msg.role, "content": msg.content} for msg in reversed(messages)]


@router.post("", response_model=ChatResponse)
async def chat(request: ChatRequest, db: Session = Depends(get_db), settings: Settings = Depends(get_settings)):
    conversation = _get_or_create_conversation(db, request.conversation_id, request.message)
    user_message = models.ChatMessage(conversation_id=conversation.id, role="user", content=request.message)
    db.add(user_message)
    db.commit()

    provider = request.provider or settings.default_provider
    model = request.model or settings.default_model
    messages = _context_messages(db, conversation.id)
    result = await call_llm_with_logging(db, settings, conversation.id, messages, provider, model)

    assistant_message = models.ChatMessage(conversation_id=conversation.id, role="assistant", content=result.content)
    db.add(assistant_message)
    conversation.status = "active"
    db.commit()
    db.refresh(assistant_message)
    return ChatResponse(conversation_id=conversation.id, message_id=assistant_message.id, response=result.content, status="success")


@router.post("/stream")
async def stream_chat(request: ChatRequest, db: Session = Depends(get_db), settings: Settings = Depends(get_settings)):
    conversation = _get_or_create_conversation(db, request.conversation_id, request.message)
    db.add(models.ChatMessage(conversation_id=conversation.id, role="user", content=request.message))
    db.commit()
    provider = request.provider or settings.default_provider
    model = request.model or settings.default_model
    messages = _context_messages(db, conversation.id)
    router_client = LLMRouter(settings)
    started_at = datetime.now(UTC)
    start = time.perf_counter()
    input_text = "\n".join(f"{m['role']}: {m['content']}" for m in messages[-6:])

    async def event_stream():
        chunks: list[str] = []
        try:
            yield f"event: conversation\ndata: {conversation.id}\n\n"
            async for chunk in router_client.stream(provider, model, messages):
                chunks.append(chunk)
                yield f"event: token\ndata: {chunk}\n\n"
            text = "".join(chunks)
            db.add(models.ChatMessage(conversation_id=conversation.id, role="assistant", content=text))
            db.commit()
            best_effort_log(
                db,
                InferenceLogIn(
                    conversation_id=conversation.id,
                    provider=provider,
                    model=model,
                    status="success",
                    latency_ms=int((time.perf_counter() - start) * 1000),
                    input_preview=preview(input_text, settings.log_input_chars),
                    output_preview=preview(text, settings.log_output_chars),
                    prompt_tokens=len(input_text.split()),
                    completion_tokens=len(text.split()),
                    total_tokens=len(input_text.split()) + len(text.split()),
                    started_at=started_at,
                    completed_at=datetime.now(UTC),
                ),
            )
            yield "event: done\ndata: ok\n\n"
        except Exception as exc:
            best_effort_log(
                db,
                InferenceLogIn(
                    conversation_id=conversation.id,
                    provider=provider,
                    model=model,
                    status="error",
                    latency_ms=int((time.perf_counter() - start) * 1000),
                    input_preview=preview(input_text, settings.log_input_chars),
                    error_message=str(exc),
                    started_at=started_at,
                    completed_at=datetime.now(UTC),
                ),
            )
            yield f"event: error\ndata: {str(exc)}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
