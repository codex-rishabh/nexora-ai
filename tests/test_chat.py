import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from core.database import SessionLocal
from backend.main import app
from ai.llm_provider import BaseLLMProvider, GeminiProvider
from ai.prompt_templates import build_system_instruction, get_temporal_context
from services.chat_service import ChatService
from models import Conversation, Message

client = TestClient(app)

class MockLLMProvider(BaseLLMProvider):
    """Deterministic mock provider for testing chat service workflows."""
    def __init__(self, fixed_reply: str = "This is a supportive and helpful AI response."):
        self.fixed_reply = fixed_reply
        self.model_name = "mock-gemini-test"

    def check_availability(self):
        return {
            "provider": "Mock Provider",
            "model": self.model_name,
            "configured": True,
            "capabilities": {"text": True, "vision": True, "audio": True},
            "status": "ready"
        }

    def generate_response(self, messages, system_instruction, **kwargs):
        assert len(messages) > 0
        assert "NEXORA" in system_instruction
        return self.fixed_reply

def test_prompt_template_builder():
    """Verify prompt builder includes safety boundaries, tones, and dynamic temporal grounding."""
    empathetic_prompt = build_system_instruction(tone="empathetic")
    assert "empathetic" in empathetic_prompt.lower()
    assert "NOT a licensed therapist" in empathetic_prompt
    assert "REAL-TIME CLOCK & CALENDAR CONTEXT" in empathetic_prompt
    assert "Today's Date:" in empathetic_prompt
    assert "Yesterday's Date" in empathetic_prompt
    assert "Tomorrow's Date" in empathetic_prompt

    concise_prompt = build_system_instruction(tone="concise")
    assert "concise" in concise_prompt.lower()

    detailed_prompt = build_system_instruction(tone="detailed")
    assert "detailed" in detailed_prompt.lower()

def test_temporal_context_generation():
    """Verify get_temporal_context produces accurate timestamps and relative dates."""
    ctx = get_temporal_context()
    assert "Exact Current Time:" in ctx
    assert "Today's Date:" in ctx
    assert "Yesterday's Date (Previous Day):" in ctx
    assert "Tomorrow's Date (Next Day):" in ctx
    assert "Temporal Guidelines:" in ctx

def test_gemini_provider_availability():
    """Verify GeminiProvider check_availability returns valid metadata."""
    provider = GeminiProvider(api_key="")
    status = provider.check_availability()
    assert status["provider"] == "Google Gemini"
    assert "capabilities" in status
    assert status["capabilities"]["text"] is True

def test_chat_service_conversation_lifecycle():
    """Verify conversation CRUD with session isolation."""
    db: Session = SessionLocal()
    chat_svc = ChatService(provider=MockLLMProvider())

    session_a = "session_user_alice"
    session_b = "session_user_bob"

    try:
        # Create conversation for Alice
        conv_a = chat_svc.create_conversation(db, session_id=session_a, title="Alice Chat")
        assert conv_a.id is not None
        assert conv_a.session_id == session_a

        # Create conversation for Bob
        conv_b = chat_svc.create_conversation(db, session_id=session_b, title="Bob Chat")
        assert conv_b.id is not None

        # Verify Alice only lists her conversations
        alice_convs = chat_svc.get_conversations(db, session_id=session_a)
        assert len(alice_convs) == 1
        assert alice_convs[0].id == conv_a.id

        # Verify Bob only lists his conversations
        bob_convs = chat_svc.get_conversations(db, session_id=session_b)
        assert len(bob_convs) == 1
        assert bob_convs[0].id == conv_b.id

        # Update title
        updated_conv = chat_svc.update_title(db, conversation_id=conv_a.id, session_id=session_a, new_title="Alice Mental Wellness")
        assert updated_conv.title == "Alice Mental Wellness"

        # Session isolation check: Alice cannot access Bob's conversation
        with pytest.raises(Exception):
            chat_svc.get_conversation_by_id(db, conversation_id=conv_b.id, session_id=session_a)

        # Delete conversation
        assert chat_svc.delete_conversation(db, conversation_id=conv_a.id, session_id=session_a) is True
        assert len(chat_svc.get_conversations(db, session_id=session_a)) == 0

        # Clean up Bob's conversation
        chat_svc.delete_conversation(db, conversation_id=conv_b.id, session_id=session_b)
    finally:
        db.close()

def test_chat_service_send_message():
    """Verify end-to-end message sending and persistence."""
    db: Session = SessionLocal()
    mock_provider = MockLLMProvider("I am here with you. Take a deep breath.")
    chat_svc = ChatService(provider=mock_provider)
    session_id = "test_chat_service_session"

    try:
        # Send message without pre-existing conversation (auto-creates)
        res = chat_svc.send_message(
            db=db,
            session_id=session_id,
            conversation_id=None,
            content="I am feeling a bit stressed today.",
            tone="empathetic"
        )
        assert "conversation_id" in res
        conv_id = res["conversation_id"]
        assert res["user_message"]["content"] == "I am feeling a bit stressed today."
        assert res["assistant_message"]["content"] == "I am here with you. Take a deep breath."

        # Verify messages in database
        saved_messages = db.query(Message).filter_by(conversation_id=conv_id).all()
        assert len(saved_messages) == 2
        assert saved_messages[0].role == "user"
        assert saved_messages[1].role == "assistant"

        # Send follow-up message in the same conversation
        res_followup = chat_svc.send_message(
            db=db,
            session_id=session_id,
            conversation_id=conv_id,
            content="Thank you, that helps.",
            tone="empathetic"
        )
        assert res_followup["conversation_id"] == conv_id
        saved_messages_after = db.query(Message).filter_by(conversation_id=conv_id).all()
        assert len(saved_messages_after) == 4

        # Clean up
        chat_svc.delete_conversation(db, conv_id, session_id)
    finally:
        db.close()

def test_api_conversations_routes():
    """Verify REST API endpoints for conversations."""
    session_id = "api_test_session_xyz"

    # 1. Create conversation
    create_res = client.post(
        "/api/v1/conversations",
        json={"session_id": session_id, "title": "API Test Chat"}
    )
    assert create_res.status_code == 201
    conv_data = create_res.json()
    conv_id = conv_data["id"]
    assert conv_data["title"] == "API Test Chat"

    # 2. List conversations
    list_res = client.get(f"/api/v1/conversations?session_id={session_id}")
    assert list_res.status_code == 200
    conv_list = list_res.json()
    assert len(conv_list) >= 1
    assert any(c["id"] == conv_id for c in conv_list)

    # 3. Get single conversation detail
    detail_res = client.get(f"/api/v1/conversations/{conv_id}?session_id={session_id}")
    assert detail_res.status_code == 200
    assert detail_res.json()["id"] == conv_id

    # 4. Update title
    update_res = client.put(
        f"/api/v1/conversations/{conv_id}/title?session_id={session_id}",
        json={"title": "Updated API Title"}
    )
    assert update_res.status_code == 200
    assert update_res.json()["title"] == "Updated API Title"

    # 5. Delete conversation
    del_res = client.delete(f"/api/v1/conversations/{conv_id}?session_id={session_id}")
    assert del_res.status_code == 200
    assert del_res.json()["success"] is True

def test_api_chat_route():
    """Verify POST /api/v1/chat endpoint returns structured response."""
    session_id = "api_chat_test_session"
    res = client.post(
        "/api/v1/chat",
        json={
            "session_id": session_id,
            "message": "Hello NEXORA API!",
            "tone": "empathetic"
        }
    )
    assert res.status_code == 200
    data = res.json()
    assert "conversation_id" in data
    assert "user_message" in data
    assert "assistant_message" in data
    assert data["user_message"]["content"] == "Hello NEXORA API!"

    # Clean up created conversation
    conv_id = data["conversation_id"]
    client.delete(f"/api/v1/conversations/{conv_id}?session_id={session_id}")

def test_api_chat_provider_status():
    """Verify GET /api/v1/chat/provider-status."""
    res = client.get("/api/v1/chat/provider-status")
    assert res.status_code == 200
    data = res.json()
    assert data["provider"] == "Google Gemini"
