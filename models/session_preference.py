from datetime import datetime, timezone
from sqlalchemy import Column, String, Boolean, DateTime
from core.database import Base

class SessionPreference(Base):
    __tablename__ = "session_preferences"

    session_id = Column(String(64), primary_key=True, index=True)
    tone_preference = Column(String(50), nullable=False, default="empathetic")  # empathetic, concise, detailed
    audio_response_enabled = Column(Boolean, nullable=False, default=False)
    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    def to_dict(self) -> dict:
        return {
            "session_id": self.session_id,
            "tone_preference": self.tone_preference,
            "audio_response_enabled": self.audio_response_enabled,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }
