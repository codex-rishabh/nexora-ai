import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from core.database import Base

def generate_uuid() -> str:
    return str(uuid.uuid4())

class SafetyEvent(Base):
    __tablename__ = "safety_events"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    session_id = Column(String(64), nullable=False, index=True)
    conversation_id = Column(String(36), ForeignKey("conversations.id", ondelete="CASCADE"), nullable=True, index=True)
    event_type = Column(String(50), nullable=False)  # crisis_detected, prompt_injection, toxic_input, unhandled_error
    severity = Column(String(20), nullable=False, default="medium")  # low, medium, high, critical
    sanitized_trigger_snippet = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    conversation = relationship("Conversation", back_populates="safety_events")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "session_id": self.session_id,
            "conversation_id": self.conversation_id,
            "event_type": self.event_type,
            "severity": self.severity,
            "sanitized_trigger_snippet": self.sanitized_trigger_snippet,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }
