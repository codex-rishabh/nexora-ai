import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from core.config import settings
from core.database import SessionLocal, check_db_connection
from backend.main import app
from models import Conversation, Message, Document, DocumentMetadata, SessionPreference, SafetyEvent

client = TestClient(app)

def test_settings_loaded():
    """Verify settings are correctly configured."""
    assert settings.PROJECT_NAME == "NEXORA AI - Multimodal AI Companion"
    assert settings.VERSION == "1.0.0"
    assert settings.API_V1_STR == "/api/v1"
    assert len(settings.ALLOWED_EXTENSIONS) > 0
    assert "pdf" in settings.ALLOWED_EXTENSIONS

def test_db_health_check_function():
    """Verify the database connectivity check returns healthy."""
    status = check_db_connection()
    assert status["status"] == "connected"
    assert status["result"] == 1

def test_api_root():
    """Verify the root endpoint responds with metadata."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "online"
    assert data["project"] == settings.PROJECT_NAME

def test_api_health_endpoint():
    """Verify /api/v1/health returns healthy."""
    response = client.get(f"{settings.API_V1_STR}/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "NEXORA AI Backend"

def test_api_db_check_endpoint():
    """Verify /api/v1/db-check returns database status."""
    response = client.get(f"{settings.API_V1_STR}/db-check")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["database"]["status"] == "connected"

def test_database_models_crud():
    """Verify creation, relationship, and cascade behavior of all ORM models."""
    db: Session = SessionLocal()
    try:
        # 1. Create Conversation
        conv = Conversation(
            session_id="test_session_123",
            title="Foundation Test Chat"
        )
        db.add(conv)
        db.commit()
        db.refresh(conv)
        assert conv.id is not None
        assert conv.session_id == "test_session_123"

        # 2. Create Message
        msg = Message(
            conversation_id=conv.id,
            role="user",
            content="Hello NEXORA AI Foundation",
            modality="text",
            metadata_payload={"test": True}
        )
        db.add(msg)
        db.commit()
        db.refresh(msg)
        assert msg.id is not None
        assert msg.conversation_id == conv.id
        assert len(conv.messages) == 1

        # 3. Create Document & Metadata
        doc = Document(
            session_id="test_session_123",
            filename="sample_policy.pdf",
            file_type="pdf",
            storage_path="storage/uploads/sample_policy.pdf",
            file_size_bytes=1024,
            processing_status="indexed"
        )
        db.add(doc)
        db.commit()
        db.refresh(doc)

        meta = DocumentMetadata(
            document_id=doc.id,
            chunk_count=5,
            sha256_hash="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
            extra_attributes={"author": "Test Author"}
        )
        db.add(meta)
        db.commit()
        db.refresh(doc)
        assert doc.meta is not None
        assert doc.meta.chunk_count == 5

        # 4. Create Session Preference
        pref = SessionPreference(
            session_id="test_session_123",
            tone_preference="empathetic",
            audio_response_enabled=True
        )
        pref = db.merge(pref)
        db.commit()

        queried_pref = db.query(SessionPreference).filter_by(session_id="test_session_123").first()
        assert queried_pref is not None
        assert queried_pref.tone_preference == "empathetic"
        assert queried_pref.audio_response_enabled is True

        # 5. Create Safety Event
        event = SafetyEvent(
            session_id="test_session_123",
            conversation_id=conv.id,
            event_type="crisis_detected",
            severity="critical",
            sanitized_trigger_snippet="test crisis trigger"
        )
        db.add(event)
        db.commit()
        db.refresh(event)
        assert event.id is not None
        assert event.severity == "critical"

        # 6. Verify Cascade Delete
        db.delete(conv)
        db.commit()

        # Messages and safety events tied to this conversation should cascade delete
        remaining_msg = db.query(Message).filter_by(conversation_id=conv.id).first()
        assert remaining_msg is None

        remaining_event = db.query(SafetyEvent).filter_by(conversation_id=conv.id).first()
        assert remaining_event is None

        # Clean up remaining document & preferences
        db.delete(doc)
        db.delete(queried_pref)
        db.commit()

    finally:
        db.close()
