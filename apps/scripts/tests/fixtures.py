def build_valid_manual_conversation_payload():
    return {
        "scene": "Podcast studio. Two hosts are having a natural English conversation.",
        "vocabulary": [
            {
                "word": "look forward to",
                "meaning": "to feel excited about something that will happen",
                "example": "I’m looking forward to the weekend.",
            }
        ],
        "grammar_notes": [
            {
                "title": "Present Continuous",
                "explanation": "Used for actions happening now.",
                "example": "I am studying English.",
            }
        ],
        "useful_expressions": [
            {
                "expression": "How’s it going?",
                "meaning": "A casual greeting.",
                "example": "Hey John, how’s it going?",
            }
        ],
        "dialogue": [
            {
                "speaker": "Olivia",
                "text": "Hello there!",
                "emotion": "happy",
                "pause_after_seconds": 0.4,
            },
            {
                "speaker": "William",
                "text": "Hello there!",
                "emotion": "happy",
                "pause_after_seconds": 0.4,
            },
        ],
    }