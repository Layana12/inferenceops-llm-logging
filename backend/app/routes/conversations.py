from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc
from sqlalchemy.orm import Session, selectinload

from app import models
from app.db import get_db
from app.schemas import ConversationDetail, ConversationSummary

router = APIRouter(prefix="/api/conversations", tags=["conversations"])


@router.get("", response_model=list[ConversationSummary])
def list_conversations(db: Session = Depends(get_db)):
    return db.query(models.Conversation).order_by(desc(models.Conversation.updated_at)).limit(100).all()


@router.get("/{conversation_id}", response_model=ConversationDetail)
def get_conversation(conversation_id: UUID, db: Session = Depends(get_db)):
    conversation = (
        db.query(models.Conversation)
        .options(selectinload(models.Conversation.messages))
        .filter(models.Conversation.id == conversation_id)
        .first()
    )
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    conversation.messages.sort(key=lambda item: item.created_at)
    return conversation


@router.post("/{conversation_id}/cancel", response_model=ConversationSummary)
def cancel_conversation(conversation_id: UUID, db: Session = Depends(get_db)):
    conversation = db.get(models.Conversation, conversation_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    conversation.status = "cancelled"
    db.commit()
    db.refresh(conversation)
    return conversation
