from fastapi import APIRouter, status
from backend.dependencies import DbSession
from schemas.chat import ChatRequest, ChatResponse
from services.chat_service import chat_service
from ai.llm_provider import llm_provider

router = APIRouter(prefix="/chat", tags=["Chat"])

@router.post("", response_model=ChatResponse, status_code=status.HTTP_200_OK)
@router.post("/message", response_model=ChatResponse, status_code=status.HTTP_200_OK)
def send_chat_message(payload: ChatRequest, db: DbSession):
    """Processes a user message and generates an AI companion response."""
    result = chat_service.send_message(
        db=db,
        session_id=payload.session_id,
        conversation_id=payload.conversation_id,
        content=payload.message,
        modality=payload.modality,
        tone=payload.tone or "empathetic",
        metadata_payload=payload.metadata_payload
    )
    return result

@router.get("/provider-status", tags=["Chat"])
def get_provider_status():
    """Returns AI model provider readiness and capabilities."""
    return llm_provider.check_availability()
