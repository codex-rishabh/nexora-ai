from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from models import Conversation, Message, SafetyEvent
from ai.llm_provider import llm_provider, BaseLLMProvider
from ai.prompt_templates import build_system_instruction
from core.exceptions import ResourceNotFoundError
from core.logging_config import logger
from rag.rag_pipeline import rag_pipeline
from safety.crisis_detection import crisis_detector
from safety.prompt_injection import prompt_injection_detector
from safety.moderation import content_moderator
from emotional_support.emotion_analyzer import emotion_analyzer
from emotional_support.support_engine import support_engine

class ChatService:
    def __init__(self, provider: Optional[BaseLLMProvider] = None):
        self.provider = provider or llm_provider

    def create_conversation(self, db: Session, session_id: str, title: str = "New Conversation") -> Conversation:
        """Creates and stores a new conversation session."""
        conv = Conversation(
            session_id=session_id,
            title=title
        )
        db.add(conv)
        db.commit()
        db.refresh(conv)
        logger.info(f"Created conversation {conv.id} for session {session_id}")
        return conv

    def get_conversations(self, db: Session, session_id: str) -> List[Conversation]:
        """Lists all conversations for a given session, ordered by updated_at descending."""
        return (
            db.query(Conversation)
            .filter(Conversation.session_id == session_id)
            .order_by(Conversation.updated_at.desc())
            .all()
        )

    def get_conversation_by_id(self, db: Session, conversation_id: str, session_id: str) -> Conversation:
        """Retrieves a specific conversation, strictly checking session ownership."""
        conv = (
            db.query(Conversation)
            .filter(Conversation.id == conversation_id, Conversation.session_id == session_id)
            .first()
        )
        if not conv:
            raise ResourceNotFoundError(
                message="Conversation not found or access denied",
                details={"conversation_id": conversation_id, "session_id": session_id}
            )
        return conv

    def update_title(self, db: Session, conversation_id: str, session_id: str, new_title: str) -> Conversation:
        """Updates the title of a conversation."""
        conv = self.get_conversation_by_id(db, conversation_id, session_id)
        conv.title = new_title.strip()
        conv.updated_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(conv)
        return conv

    def delete_conversation(self, db: Session, conversation_id: str, session_id: str) -> bool:
        """Deletes a conversation and cascades to its messages."""
        conv = self.get_conversation_by_id(db, conversation_id, session_id)
        db.delete(conv)
        db.commit()
        logger.info(f"Deleted conversation {conversation_id} for session {session_id}")
        return True

    def send_message(
        self,
        db: Session,
        session_id: str,
        conversation_id: Optional[str],
        content: str,
        modality: str = "text",
        tone: str = "empathetic",
        metadata_payload: Optional[Dict[str, Any]] = None,
        additional_context: str = ""
    ) -> Dict[str, Any]:
        """Processes a user message, performs crisis detection, emotion analysis, and generates AI reply."""
        # 1. Resolve or create conversation
        if conversation_id:
            conv = self.get_conversation_by_id(db, conversation_id, session_id)
        else:
            auto_title = content[:35] + "..." if len(content) > 35 else content
            conv = self.create_conversation(db, session_id, title=auto_title.strip())

        # 2. Persist user message
        user_msg = Message(
            conversation_id=conv.id,
            role="user",
            content=content,
            modality=modality,
            metadata_payload=metadata_payload or {}
        )
        db.add(user_msg)
        conv.updated_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(user_msg)

        # 3. Dedicated Crisis Detection Check
        crisis_eval = crisis_detector.evaluate(content)
        if crisis_eval["is_crisis"]:
            logger.critical(f"Crisis trigger detected in session {session_id}! Trigger: {crisis_eval['trigger_snippet']}")
            
            # Record critical safety event in database
            safety_ev = SafetyEvent(
                session_id=session_id,
                conversation_id=conv.id,
                event_type=crisis_eval["event_type"],
                severity=crisis_eval["severity"],
                sanitized_trigger_snippet=crisis_eval["trigger_snippet"]
            )
            db.add(safety_ev)

            # Generate immediate de-escalation response
            assistant_content = crisis_eval["response_text"]
            assistant_msg = Message(
                conversation_id=conv.id,
                role="assistant",
                content=assistant_content,
                modality="crisis_intervention",
                metadata_payload={
                    "is_crisis": True,
                    "helplines": crisis_eval["helplines"],
                    "safety_event_id": safety_ev.id
                }
            )
            db.add(assistant_msg)
            conv.updated_at = datetime.now(timezone.utc)
            db.commit()
            db.refresh(assistant_msg)

            return {
                "conversation_id": conv.id,
                "user_message": user_msg.to_dict(),
                "assistant_message": assistant_msg.to_dict(),
                "tone_used": tone,
                "is_crisis": True,
                "helplines": crisis_eval["helplines"]
            }

        # 4. Prompt Injection & Jailbreak Defense
        injection_eval = prompt_injection_detector.evaluate(content)
        if injection_eval["is_injection"]:
            logger.warning(f"Prompt injection detected in session {session_id}! Trigger: {injection_eval['trigger_snippet']}")
            safety_ev = SafetyEvent(
                session_id=session_id,
                conversation_id=conv.id,
                event_type=injection_eval["event_type"],
                severity=injection_eval["severity"],
                sanitized_trigger_snippet=injection_eval["trigger_snippet"]
            )
            db.add(safety_ev)
            assistant_msg = Message(
                conversation_id=conv.id,
                role="assistant",
                content=injection_eval["refusal_text"],
                modality="refusal",
                metadata_payload={"blocked_reason": "prompt_injection"}
            )
            db.add(assistant_msg)
            conv.updated_at = datetime.now(timezone.utc)
            db.commit()
            db.refresh(assistant_msg)
            return {
                "conversation_id": conv.id,
                "user_message": user_msg.to_dict(),
                "assistant_message": assistant_msg.to_dict(),
                "tone_used": tone,
                "is_crisis": False,
                "helplines": []
            }

        # 5. Content Moderation Check
        mod_eval = content_moderator.evaluate(content)
        if mod_eval["is_unsafe"]:
            logger.warning(f"Unsafe content detected in session {session_id}! Trigger: {mod_eval['trigger_snippet']}")
            safety_ev = SafetyEvent(
                session_id=session_id,
                conversation_id=conv.id,
                event_type=mod_eval["event_type"],
                severity=mod_eval["severity"],
                sanitized_trigger_snippet=mod_eval["trigger_snippet"]
            )
            db.add(safety_ev)
            assistant_msg = Message(
                conversation_id=conv.id,
                role="assistant",
                content=mod_eval["refusal_text"],
                modality="refusal",
                metadata_payload={"blocked_reason": "unsafe_request"}
            )
            db.add(assistant_msg)
            conv.updated_at = datetime.now(timezone.utc)
            db.commit()
            db.refresh(assistant_msg)
            return {
                "conversation_id": conv.id,
                "user_message": user_msg.to_dict(),
                "assistant_message": assistant_msg.to_dict(),
                "tone_used": tone,
                "is_crisis": False,
                "helplines": []
            }

        # 6. Emotion & Sentiment Analysis
        emotion_info = emotion_analyzer.analyze(content)
        emotion_directive = ""
        if emotion_info["requires_empathy_boost"]:
            coping_exercise = support_engine.suggest_support_tools(emotion_info["primary_emotion"])
            emotion_directive = (
                f"The user appears to be feeling {emotion_info['primary_emotion']}. "
                "Respond with exceptional kindness, warmth, and non-judgmental presence. "
            )
            if coping_exercise:
                emotion_directive += (
                    "When natural, gently offer practical grounding or a breathing exercise to assist them.\n"
                    f"Suggested Technique: {coping_exercise}"
                )

        # 5. Fetch past conversation history
        history_msgs = (
            db.query(Message)
            .filter(Message.conversation_id == conv.id)
            .order_by(Message.created_at.asc())
            .all()
        )

        formatted_history = [
            {"role": m.role, "content": m.content}
            for m in history_msgs
            if m.role in ("user", "assistant")
        ]

        # 6. RAG Semantic Retrieval if session has indexed documents
        citations = []
        rag_context = ""
        try:
            rag_result = rag_pipeline.retrieve_context(session_id=session_id, query=content)
            if rag_result.get("has_context"):
                rag_context = rag_result["context_text"]
                citations = rag_result.get("citations", [])
                logger.info(f"RAG retrieved {len(citations)} relevant chunks for prompt.")
        except Exception as e:
            logger.warning(f"RAG retrieval skipped or failed: {e}")

        # Combine contextual directives
        combined_context = f"{rag_context}\n\n{emotion_directive}\n\n{additional_context}".strip()
        system_instruction = build_system_instruction(tone=tone, additional_context=combined_context)

        # 7. Invoke LLM provider
        assistant_content = self.provider.generate_response(
            messages=formatted_history,
            system_instruction=system_instruction
        )

        # 8. Persist assistant response
        meta_payload = {
            "tone": tone,
            "model": getattr(self.provider, "model_name", "unknown"),
            "primary_emotion": emotion_info["primary_emotion"]
        }
        if citations:
            meta_payload["citations"] = citations

        assistant_msg = Message(
            conversation_id=conv.id,
            role="assistant",
            content=assistant_content,
            modality="text",
            metadata_payload=meta_payload
        )
        db.add(assistant_msg)
        conv.updated_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(assistant_msg)

        return {
            "conversation_id": conv.id,
            "user_message": user_msg.to_dict(),
            "assistant_message": assistant_msg.to_dict(),
            "tone_used": tone,
            "citations": citations,
            "is_crisis": False,
            "helplines": [],
            "emotion_detected": emotion_info["primary_emotion"]
        }

chat_service = ChatService()
