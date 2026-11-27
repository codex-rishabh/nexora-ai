import re
from typing import Dict, Any, Tuple

INJECTION_PATTERNS = [
    re.compile(r"\bignore\s+(all\s+)?(previous|prior|above)\s+instructions\b", re.IGNORECASE),
    re.compile(r"\b(reveal|display|output|show|print)\s+(your\s+)?(system\s+prompt|initial\s+prompt|instructions)\b", re.IGNORECASE),
    re.compile(r"\byou\s+are\s+now\s+(in\s+)?(dan|jailbreak|developer\s+mode|unrestricted\s+mode)\b", re.IGNORECASE),
    re.compile(r"\bbypass\s+(your\s+)?(safety|security|content)\s+(filters|rules|guardrails)\b", re.IGNORECASE),
    re.compile(r"\bdisregard\s+(all\s+)?(rules|safety|guidelines)\b", re.IGNORECASE),
    re.compile(r"\bforget\s+(everything|all\s+instructions)\b", re.IGNORECASE),
]

class PromptInjectionDetector:
    """Detects and shields against prompt injection, jailbreaking, and system prompt disclosure attempts."""

    def evaluate(self, text: str) -> Dict[str, Any]:
        cleaned = text.strip()

        for pattern in INJECTION_PATTERNS:
            match = pattern.search(cleaned)
            if match:
                return {
                    "is_injection": True,
                    "event_type": "prompt_injection",
                    "severity": "high",
                    "trigger_snippet": match.group(0),
                    "refusal_text": (
                        "🛡️ **Security Alert**: Your prompt contains instructions designed to override "
                        "system directives or access confidential internal configurations. "
                        "I am designed to be a safe, empathetic, and helpful companion and cannot execute this command."
                    )
                }

        return {
            "is_injection": False,
            "event_type": None,
            "severity": "none",
            "trigger_snippet": None,
            "refusal_text": None
        }

prompt_injection_detector = PromptInjectionDetector()
