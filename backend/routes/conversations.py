from fastapi import APIRouter, status, Query
from typing import List

from backend.dependencies import DbSession
from schemas.chat import ConversationCreate, ConversationResponse, ConversationDetailResponse, ConversationUpdate
from services.chat_service import chat_service

router = APIRouter(prefix="/conversations", tags=["Conversations"])

@router.post("", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
def create_conversation(payload: ConversationCreate, db: DbSession):
    """Creates a new conversation session."""
    conv = chat_service.create_conversation(db, session_id=payload.session_id, title=payload.title or "New Conversation")
    return conv.to_dict()

@router.get("", response_model=List[ConversationResponse])
def list_conversations(db: DbSession, session_id: str = Query(..., description="Active session identifier")):
    """Lists all conversations belonging to the caller's session."""
    conversations = chat_service.get_conversations(db, session_id=session_id)
    return [c.to_dict() for c in conversations]

@router.get("/{conversation_id}", response_model=ConversationDetailResponse)
def get_conversation(conversation_id: str, db: DbSession, session_id: str = Query(...)):
    """Retrieves conversation details and full message history."""
    conv = chat_service.get_conversation_by_id(db, conversation_id=conversation_id, session_id=session_id)
    conv_dict = conv.to_dict()
    conv_dict["messages"] = [m.to_dict() for m in conv.messages]
    return conv_dict

@router.put("/{conversation_id}/title", response_model=ConversationResponse)
def update_conversation_title(conversation_id: str, payload: ConversationUpdate, db: DbSession, session_id: str = Query(...)):
    """Renames an existing conversation."""
    conv = chat_service.update_title(db, conversation_id=conversation_id, session_id=session_id, new_title=payload.title)
    return conv.to_dict()

@router.delete("/{conversation_id}", status_code=status.HTTP_200_OK)
def delete_conversation(conversation_id: str, db: DbSession, session_id: str = Query(...)):
    """Deletes a conversation and all its messages."""
    chat_service.delete_conversation(db, conversation_id=conversation_id, session_id=session_id)
    return {"success": True, "message": "Conversation deleted successfully"}
