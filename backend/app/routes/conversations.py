
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional

from app.services.conversation_engine import conversation_engine

router = APIRouter(
    prefix="/api/v1/conversations",
    tags=["Conversations"]
)


class CreateConversationRequest(BaseModel):
    contact_name: str = Field(min_length=1, max_length=100)
    contact_id: Optional[str] = None


class SendMessageRequest(BaseModel):
    content: str = Field(min_length=1, max_length=10000)
    role: str = "user"


@router.post("/")
async def create_conversation(request: CreateConversationRequest):
    try:
        return conversation_engine.create_conversation(
            contact_name=request.contact_name,
            contact_id=request.contact_id
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/")
async def list_conversations():
    return conversation_engine.list_conversations()


@router.get("/{conversation_id}/messages")
async def get_messages(conversation_id: str):
    try:
        return conversation_engine.get_history(conversation_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/{conversation_id}/messages")
async def send_message(
    conversation_id: str,
    request: SendMessageRequest
):
    try:
        return conversation_engine.send_message(
            conversation_id=conversation_id,
            content=request.content,
            role=request.role
        )
    except ValueError as exc:
        status_code = 404 if str(exc) == "Conversation not found" else 400
        raise HTTPException(status_code=status_code, detail=str(exc))


@router.delete("/{conversation_id}")
async def delete_conversation(conversation_id: str):
    deleted = conversation_engine.delete_conversation(conversation_id)

    if not deleted:
        raise HTTPException(status_code=404, detail="Conversation not found")

    return {"message": "Conversation deleted successfully"}