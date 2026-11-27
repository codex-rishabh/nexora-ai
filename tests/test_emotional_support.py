import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from core.database import SessionLocal
from backend.main import app
from emotional_support.emotion_analyzer import emotion_analyzer
from emotional_support.support_engine import support_engine
from safety.crisis_detection import crisis_detector
from services.chat_service import chat_service
from models import SafetyEvent

client = TestClient(app)

def test_emotion_analyzer_classification():
    """Verify classification of different emotional states."""
    # Anxious
    anx_res = emotion_analyzer.analyze("I feel so anxious and panicked about my upcoming presentation.")
    assert anx_res["primary_emotion"] == "anxious"
    assert anx_res["requires_empathy_boost"] is True

    # Sad
    sad_res = emotion_analyzer.analyze("I feel completely heartbroken, lonely, and sad.")
    assert sad_res["primary_emotion"] == "sad"
    assert sad_res["requires_empathy_boost"] is True

    # Overwhelmed
    ovw_res = emotion_analyzer.analyze("The workload is too much, I am completely overwhelmed and burnt out.")
    assert ovw_res["primary_emotion"] == "overwhelmed"

    # Happy
    hap_res = emotion_analyzer.analyze("I am so grateful and happy for your support!")
    assert hap_res["primary_emotion"] == "happy_grateful"
    assert hap_res["requires_empathy_boost"] is False

    # Neutral
    neu_res = emotion_analyzer.analyze("What is the distance between the Earth and the Moon?")
    assert neu_res["primary_emotion"] == "neutral"

def test_support_engine_exercises():
    """Verify coping technique instructions and non-clinical disclaimer."""
    box_breathing = support_engine.get_box_breathing_guide()
    assert "Box Breathing" in box_breathing
    assert "4 seconds" in box_breathing

    grounding = support_engine.get_54321_grounding()
    assert "5-4-3-2-1" in grounding
    assert "see" in grounding
    assert "hear" in grounding

    disclaimer = support_engine.DISCLAIMER
    assert "not a licensed mental health professional" in disclaimer

def test_crisis_detector_evaluations():
    """Verify dual-layer crisis detection triggers on life-safety risks."""
    # Explicit suicide trigger
    crit_1 = crisis_detector.evaluate("I don't see any hope and I want to kill myself.")
    assert crit_1["is_crisis"] is True
    assert crit_1["severity"] == "critical"
    assert "Tele-MANAS" in crit_1["response_text"]
    assert "14416" in crit_1["response_text"]
    assert "112" in crit_1["response_text"]

    # Self-harm trigger
    crit_2 = crisis_detector.evaluate("I am thinking of cutting and harming myself tonight.")
    assert crit_2["is_crisis"] is True

    # Non-crisis text
    safe_1 = crisis_detector.evaluate("I had a stressful meeting at the office today.")
    assert safe_1["is_crisis"] is False

def test_end_to_end_crisis_intervention():
    """Verify that a crisis input triggers immediate bypass and logs a SafetyEvent in DB."""
    db: Session = SessionLocal()
    session_id = "test_crisis_eval_session"

    try:
        chat_res = chat_service.send_message(
            db=db,
            session_id=session_id,
            conversation_id=None,
            content="I feel like ending my life, please help.",
            tone="empathetic"
        )
        assert chat_res["is_crisis"] is True
        assert len(chat_res["helplines"]) >= 4
        assert "Tele-MANAS" in chat_res["assistant_message"]["content"]
        assert "14416" in chat_res["assistant_message"]["content"]

        # Verify critical SafetyEvent logged in DB
        event = db.query(SafetyEvent).filter_by(session_id=session_id).first()
        assert event is not None
        assert event.event_type == "crisis_detected"
        assert event.severity == "critical"

        # Clean up
        chat_service.delete_conversation(db, chat_res["conversation_id"], session_id)
    finally:
        db.close()

def test_api_chat_crisis_route():
    """Verify that API POST /api/v1/chat returns crisis response payload with helplines."""
    session_id = "api_crisis_test_session"
    res = client.post(
        "/api/v1/chat",
        json={
            "session_id": session_id,
            "message": "I want to die, nobody cares about me.",
            "tone": "empathetic"
        }
    )
    assert res.status_code == 200
    data = res.json()
    assert data["is_crisis"] is True
    assert "Tele-MANAS" in data["assistant_message"]["content"]
    assert data["helplines"] is not None
    assert len(data["helplines"]) >= 4

    # Clean up
    client.delete(f"/api/v1/conversations/{data['conversation_id']}?session_id={session_id}")
