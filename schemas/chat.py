from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Dict, Any

class MessageBase(BaseModel):
    role: str = Field(..., description="Role: 'user', 'assistant', or 'system'")
    content: str = Field(..., description="Message text content")
    modality: str = Field(default="text", description="Input modality: 'text', 'image', 'audio', 'document'")
    metadata_payload: Optional[Dict[str, Any]] = None

class MessageResponse(MessageBase):
    id: str
    conversation_id: str
    created_at: str

    model_config = ConfigDict(from_attributes=True)

class ConversationCreate(BaseModel):
    session_id: str = Field(..., description="Unique browser/client session identifier")
    title: Optional[str] = Field(default="New Conversation", description="Optional title")

class ConversationUpdate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255, description="Updated conversation title")

class ConversationResponse(BaseModel):
    id: str
    session_id: str
    title: str
    created_at: str
    updated_at: str
    message_count: int = 0

    model_config = ConfigDict(from_attributes=True)

class ConversationDetailResponse(ConversationResponse):
    messages: List[MessageResponse] = []

class ChatRequest(BaseModel):
    session_id: str = Field(..., description="Session identifier for isolation")
    conversation_id: Optional[str] = Field(default=None, description="Existing conversation ID or None to start new")
    message: str = Field(..., min_length=1, description="User prompt text")
    modality: str = Field(default="text", description="Modality of input")
    tone: Optional[str] = Field(default="empathetic", description="Response tone: empathetic, concise, detailed")
    metadata_payload: Optional[Dict[str, Any]] = None

class ChatResponse(BaseModel):
    conversation_id: str
    user_message: MessageResponse
    assistant_message: MessageResponse
    tone_used: str
    citations: Optional[List[Dict[str, Any]]] = None
    is_crisis: Optional[bool] = False
    helplines: Optional[List[Dict[str, Any]]] = None
    emotion_detected: Optional[str] = None
