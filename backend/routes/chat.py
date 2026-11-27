from datetime import datetime, timezone
from fastapi import APIRouter, status
from backend.dependencies import DbSession
from schemas.chat import ChatRequest, ChatResponse
from services.chat_service import chat_service
from ai.llm_provider import llm_provider
from core.logging_config import logger

router = APIRouter(prefix="/chat", tags=["Chat"])

@router.post("", response_model=ChatResponse, status_code=status.HTTP_200_OK)
@router.post("/message", response_model=ChatResponse, status_code=status.HTTP_200_OK)
def send_chat_message(payload: ChatRequest, db: DbSession):
    """Processes a user message and generates an AI companion response with graceful fallback."""
    try:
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
    except Exception as e:
        logger.error(f"Chat processing error: {e}", exc_info=True)
        # Always return HTTP 200 with clear message instead of crashing with 500
        now_str = datetime.now(timezone.utc).isoformat()
        conv_id = payload.conversation_id or f"sess_{payload.session_id}"
        return {
            "conversation_id": conv_id,
            "user_message": {
                "id": "msg_user_fallback",
                "conversation_id": conv_id,
                "role": "user",
                "content": payload.message,
                "modality": "text",
                "metadata_payload": {},
                "created_at": now_str
            },
            "assistant_message": {
                "id": "msg_asst_fallback",
                "conversation_id": conv_id,
                "role": "assistant",
                "content": f"⚠️ Notice: {str(e)}\n\n(Tip: Please ensure your GEMINI_API_KEY is configured in Vercel Environment Variables).",
                "modality": "text",
                "metadata_payload": {"error": str(e)},
                "created_at": now_str
            },
            "tone_used": payload.tone or "empathetic",
            "citations": [],
            "is_crisis": False,
            "helplines": []
        }

@router.get("/provider-status", tags=["Chat"])
def get_provider_status():
    """Returns AI model provider readiness and capabilities."""
    return llm_provider.check_availability()
