"""AI Growth Assistant routes."""
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user, is_admin
from app.db.session import get_db
from app.models.entities import AIConversation, AIMessage, User
from app.schemas.schemas import AIChatRequest, AIConversationResponse
from app.services.ai_service import generate_assistant_reply, get_ai_status
from app.services.website_service import get_owned_website

router = APIRouter(prefix="/ai", tags=["AI Growth Assistant"])


@router.get("/status")
def ai_status(_current_user: User = Depends(get_current_user)):
    return get_ai_status()


@router.get("/conversations", response_model=List[AIConversationResponse])
def list_conversations(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return (
        db.query(AIConversation)
        .options(joinedload(AIConversation.messages))
        .filter(AIConversation.user_id == current_user.id)
        .order_by(AIConversation.updated_at.desc())
        .limit(30)
        .all()
    )


@router.post("/chat", response_model=AIConversationResponse)
async def chat(
    payload: AIChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.website_id is not None:
        get_owned_website(db, payload.website_id, current_user.id, is_admin=is_admin(current_user))

    conv = None
    if payload.conversation_id:
        conv = (
            db.query(AIConversation)
            .filter(AIConversation.id == payload.conversation_id, AIConversation.user_id == current_user.id)
            .first()
        )
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation not found.")
    else:
        title = payload.message.strip()[:72] + ("..." if len(payload.message.strip()) > 72 else "")
        conv = AIConversation(
            user_id=current_user.id,
            website_id=payload.website_id,
            title=title,
        )
        db.add(conv)
        db.commit()
        db.refresh(conv)

    db.add(AIMessage(conversation_id=conv.id, role="user", content=payload.message.strip()))
    db.commit()

    reply_text, provider_used, model_name = await generate_assistant_reply(
        db,
        user_id=current_user.id,
        website_id=conv.website_id,
        message=payload.message.strip(),
        requested_provider=payload.provider,
    )
    conv.provider = provider_used
    conv.model_name = model_name
    db.add(
        AIMessage(
            conversation_id=conv.id,
            role="assistant",
            content=reply_text,
            provider_used=provider_used,
        )
    )
    db.commit()

    return (
        db.query(AIConversation)
        .options(joinedload(AIConversation.messages))
        .filter(AIConversation.id == conv.id)
        .first()
    )


@router.delete("/conversations/{conversation_id}")
def delete_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv = (
        db.query(AIConversation)
        .filter(AIConversation.id == conversation_id, AIConversation.user_id == current_user.id)
        .first()
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    db.delete(conv)
    db.commit()
    return {"message": "Conversation deleted."}
