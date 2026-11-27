import re
from typing import Dict, Any

EMOTION_KEYWORDS = {
    "anxious": [
        "anxious", "anxiety", "panic", "worried", "nervous", "scared", "fear", "dread", "racing thoughts", "jittery"
    ],
    "sad": [
        "sad", "depressed", "unhappy", "crying", "miserable", "heartbroken", "down", "lonely", "hopeless", "empty"
    ],
    "overwhelmed": [
        "overwhelmed", "too much", "burnout", "burnt out", "exhausted", "cannot take it", "stress", "stressed", "breaking point"
    ],
    "happy_grateful": [
        "happy", "grateful", "joy", "excited", "relieved", "thankful", "glad", "wonderful", "peaceful", "calm"
    ],
    "angry": [
        "angry", "mad", "furious", "annoyed", "frustrated", "irritated", "betrayed", "rage"
    ]
}

class EmotionAnalyzer:
    """Classifies user emotional state and distress level to inform supportive persona adaptation."""

    def analyze(self, text: str) -> Dict[str, Any]:
        cleaned = text.lower()
        matched_emotions = []

        for emotion, keywords in EMOTION_KEYWORDS.items():
            for kw in keywords:
                if re.search(r"\b" + re.escape(kw) + r"\b", cleaned):
                    matched_emotions.append(emotion)
                    break

        primary_emotion = matched_emotions[0] if matched_emotions else "neutral"
        
        # Calculate approximate distress score
        distress_weight = {
            "overwhelmed": 0.8,
            "sad": 0.7,
            "anxious": 0.75,
            "angry": 0.6,
            "happy_grateful": 0.1,
            "neutral": 0.2
        }
        distress_level = distress_weight.get(primary_emotion, 0.2)

        return {
            "primary_emotion": primary_emotion,
            "detected_emotions": matched_emotions,
            "distress_score": distress_level,
            "requires_empathy_boost": distress_level >= 0.7
        }

emotion_analyzer = EmotionAnalyzer()
