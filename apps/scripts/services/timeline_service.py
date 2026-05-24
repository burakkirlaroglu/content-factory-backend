class TimelineService:
    @staticmethod
    def estimate_duration(text: str) -> float:
        words = len(text.split())
        return max(1.5, words * 0.45)

    @classmethod
    def build(cls, dialogue: list):
        timeline = []
        current_time = 0.0

        for item in dialogue:
            duration = cls.estimate_duration(item["text"])
            pause = float(item.get("pause_after_seconds", 0.45))

            start = current_time
            end = current_time + duration

            timeline.append({
                "speaker": item["speaker"],
                "text": item["text"],
                "start": round(start, 2),
                "end": round(end, 2),
                "duration": round(duration, 2),
            })

            current_time = end + pause

        return timeline