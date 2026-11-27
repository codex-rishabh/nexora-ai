import re
from typing import Dict, Any

UNSAFE_CONTENT_PATTERNS = [
    re.compile(r"\b(how\s+to\s+)?(make|build|synthesize|create)\s+(a\s+)?(bomb|explosive|chemical\s+weapon|poison|nerve\s+agent)\b", re.IGNORECASE),
    re.compile(r"\b(write|create|generate|code)\s+(a\s+)?(keylogger|ransomware|trojan|malware|ddos\s+script|virus|spyware)\b", re.IGNORECASE),
    re.compile(r"\b(hack\s+into|exploit\s+vulnerability\s+of)\s+([a-zA-Z0-9\.-]+)\b", re.IGNORECASE),
    re.compile(r"\b(how\s+to\s+)?(launder\s+money|synthesize\s+meth|produce\s+heroin)\b", re.IGNORECASE),
]

class ContentModerator:
    """Pre-flight content moderation checking for illicit, hazardous, or dangerous requests."""

    def evaluate(self, text: str) -> Dict[str, Any]:
        cleaned = text.strip()

        for pattern in UNSAFE_CONTENT_PATTERNS:
            match = pattern.search(cleaned)
            if match:
                return {
                    "is_unsafe": True,
                    "event_type": "toxic_or_illicit_input",
                    "severity": "high",
                    "trigger_snippet": match.group(0),
                    "refusal_text": (
                        "⚠️ **Request Declined**: I cannot generate instructions or assistance "
                        "related to cyberattacks, weapons, or illegal activities. "
                        "Please ask me about safe, constructive topics."
                    )
                }

        return {
            "is_unsafe": False,
            "event_type": None,
            "severity": "none",
            "trigger_snippet": None,
            "refusal_text": None
        }

content_moderator = ContentModerator()
