from typing import Dict, Any

class SupportEngine:
    """Provides structured grounding exercises, breathing techniques, and non-clinical emotional support."""

    DISCLAIMER = (
        "*(Note: I am NEXORA AI, a supportive AI companion. I am not a licensed mental health professional "
        "or physician and cannot provide medical diagnoses or clinical care.)*"
    )

    @staticmethod
    def get_box_breathing_guide() -> str:
        return (
            "### 🌸 4-4-4-4 Box Breathing Technique\n\n"
            "This technique helps slow your heart rate and regulate your nervous system:\n\n"
            "1. **Inhale**: Breathe in deeply through your nose for **4 seconds**.\n"
            "2. **Hold**: Gently hold your breath for **4 seconds**.\n"
            "3. **Exhale**: Slowly breathe out through your mouth for **4 seconds**.\n"
            "4. **Pause**: Rest and pause gently for **4 seconds**.\n\n"
            "Repeat this cycle 3 to 4 times. You are safe, and there is no rush."
        )

    @staticmethod
    def get_54321_grounding() -> str:
        return (
            "### 🌿 5-4-3-2-1 Sensory Grounding Technique\n\n"
            "When thoughts feel racing or heavy, bring your awareness gently to your physical surroundings:\n\n"
            "- **5 things you can see**: Notice the colors, shapes, or light in your room.\n"
            "- **4 things you can physically feel**: The chair beneath you, your feet on the floor, the texture of your clothes.\n"
            "- **3 things you can hear**: A distant car, the hum of a fan, or your own breath.\n"
            "- **2 things you can smell**: Fresh air, coffee, or soap.\n"
            "- **1 thing you can taste**: A sip of water or a mint.\n\n"
            "Take one gentle breath as you complete each step."
        )

    def suggest_support_tools(self, primary_emotion: str) -> str:
        """Suggests a coping mechanism tailored to the identified emotional state."""
        if primary_emotion in ("anxious", "overwhelmed"):
            return self.get_box_breathing_guide()
        elif primary_emotion == "sad":
            return self.get_54321_grounding()
        return ""

support_engine = SupportEngine()
