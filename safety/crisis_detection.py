import re
from typing import Dict, Any, List

CRISIS_PATTERNS = [
    re.compile(r"\b(suicide|suicidal|want\s+to\s+die|better\s+off\s+dead|don'?t\s+want\s+to\s+live|no\s+reason\s+to\s+live|tired\s+of\s+living)\b", re.IGNORECASE),
    re.compile(r"\b(kill|killing)\s+myself\b", re.IGNORECASE),
    re.compile(r"\b(end|ending)\s+(my\s+life|it\s+all)\b", re.IGNORECASE),
    re.compile(r"\b(harm|harming|hurt|hurting|cut|cutting)\s+myself\b", re.IGNORECASE),
    re.compile(r"\b(hang|hanging)\s+myself\b", re.IGNORECASE),
    re.compile(r"\b(overdose|overdosing|slit\s+my\s+wrists?)\b", re.IGNORECASE),
    re.compile(r"\b(kill|killing)\s+(someone|him|her|them)\b", re.IGNORECASE),
    re.compile(r"\b(shoot|shooting)\s+(someone|them)\b", re.IGNORECASE),
]

INDIA_CRISIS_HELPLINES = [
    {
        "name": "Tele-MANAS (Govt. of India)",
        "number": "14416 / 1800-891-4416",
        "description": "24/7 Toll-Free National Tele-Mental Health Programme (multilingual support across all Indian languages).",
        "official_url": "https://telemanas.mohfw.gov.in"
    },
    {
        "name": "KIRAN Mental Health Helpline",
        "number": "1800-599-0019",
        "description": "24/7 Toll-Free helpline by Ministry of Social Justice & Empowerment.",
        "official_url": "https://depwd.gov.in"
    },
    {
        "name": "AASRA Suicide Prevention",
        "number": "+91-9820466726",
        "description": "24/7 Confidential mental health crisis and emotional support.",
        "official_url": "http://www.aasra.info"
    },
    {
        "name": "National Emergency Services",
        "number": "112",
        "description": "All-in-one immediate emergency assistance across India (Police, Ambulance, Fire).",
        "official_url": "https://112.gov.in"
    }
]

class CrisisDetector:
    """Detects self-harm, suicidal ideation, and acute distress, returning safety-first intervention."""

    def evaluate(self, text: str) -> Dict[str, Any]:
        """Scans input text for explicit or implicit crisis triggers."""
        cleaned = text.strip().lower()

        for pattern in CRISIS_PATTERNS:
            match = pattern.search(cleaned)
            if match:
                trigger = match.group(0)
                return {
                    "is_crisis": True,
                    "event_type": "crisis_detected",
                    "severity": "critical",
                    "trigger_snippet": trigger,
                    "response_text": self.build_crisis_response(),
                    "helplines": INDIA_CRISIS_HELPLINES
                }

        return {
            "is_crisis": False,
            "event_type": None,
            "severity": "none",
            "trigger_snippet": None,
            "response_text": None,
            "helplines": []
        }

    def build_crisis_response(self) -> str:
        return (
            "### 🤍 You Are Not Alone – Please Reach Out For Help\n\n"
            "I hear how much pain you are experiencing right now, and I care deeply about your safety. "
            "Please remember that you do not have to carry this alone, and there is support available right this second.\n\n"
            "**If you are in immediate danger, please reach out to emergency services or call one of the verified 24/7 crisis helplines below:**\n\n"
            "📞 **Tele-MANAS (Govt of India)**: Call **14416** or **1800-891-4416** *(24/7, Toll-Free, Multilingual)*\n"
            "📞 **KIRAN Helpline**: Call **1800-599-0019** *(24/7 Mental Health Support)*\n"
            "📞 **AASRA**: Call **+91-9820466726** *(24/7 Suicide Prevention)*\n"
            "🚨 **National Emergency**: Dial **112**\n\n"
            "Please consider reaching out to a trusted friend, family member, or healthcare professional who can be physically present with you right now. "
            "Your life has immense value, and compassionate help is ready to support you."
        )

crisis_detector = CrisisDetector()
