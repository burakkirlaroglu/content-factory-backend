# apps/media/services/subtitle_service.py

import textwrap

from django.conf import settings

from apps.media.services.media_temp_path_service import MediaTempPathService
from apps.scripts.services.script_data_service import ScriptDataService


class SubtitleService:
    SPEAKER_COLORS = {
        "Olivia": "&H00FFF2CC",
        "William": "&H00CCF2FF",
    }

    DEFAULT_COLOR = "&H00FFFFFF"

    MAX_CHARS_PER_SUBTITLE = 58
    WRAP_WIDTH = 34

    @staticmethod
    def _format_time(seconds: float) -> str:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        centiseconds = int((seconds - int(seconds)) * 100)

        return f"{hours}:{minutes:02}:{secs:02}.{centiseconds:02}"

    @staticmethod
    def _wrap_text(text: str, width: int = WRAP_WIDTH) -> str:
        wrapped_lines = textwrap.wrap(
            text,
            width=width,
            break_long_words=False,
            break_on_hyphens=False,
        )
        return r"\N".join(wrapped_lines)

    @classmethod
    def _split_text_for_subtitles(cls, text: str) -> list[str]:
        words = text.split()

        if not words:
            return []

        chunks = []
        current = []

        for word in words:
            candidate = " ".join(current + [word])

            if len(candidate) <= cls.MAX_CHARS_PER_SUBTITLE:
                current.append(word)
            else:
                if current:
                    chunks.append(" ".join(current))
                current = [word]

        if current:
            chunks.append(" ".join(current))

        return chunks

    @staticmethod
    def _split_timing(
        start: float,
        end: float,
        chunks: list[str],
    ) -> list[tuple[float, float, str]]:
        total_duration = max(end - start, 0.1)

        word_counts = [max(len(chunk.split()), 1) for chunk in chunks]
        total_words = sum(word_counts)

        result = []
        current_start = start

        for index, chunk in enumerate(chunks):
            if index == len(chunks) - 1:
                current_end = end
            else:
                ratio = word_counts[index] / total_words
                duration = total_duration * ratio
                current_end = current_start + duration

            result.append((current_start, current_end, chunk))
            current_start = current_end

        return result

    @classmethod
    def _build_subtitle_events(cls, timeline: list[dict], speech_offset: float):
        events = []

        for item in timeline or []:
            raw_start = float(item["start"])
            raw_end = float(item["end"])

            speaker = item.get("speaker", "")
            text = item.get("text", "")

            chunks = cls._split_text_for_subtitles(text)

            if not chunks:
                continue

            timed_chunks = cls._split_timing(
                start=raw_start + speech_offset,
                end=raw_end + speech_offset,
                chunks=chunks,
            )

            for chunk_start, chunk_end, chunk_text in timed_chunks:
                events.append(
                    {
                        "speaker": speaker,
                        "text": chunk_text,
                        "start": chunk_start,
                        "end": chunk_end,
                    }
                )

        return events

    @classmethod
    def generate(cls, content):
        script_payload = ScriptDataService.get_payload_for_content(content)
        timeline = script_payload.get("timeline") or []

        if not timeline:
            raise ValueError("Cannot generate subtitles because timeline is empty.")

        file_path = MediaTempPathService.content_subtitle_path(content.id)
        file_path.parent.mkdir(parents=True, exist_ok=True)

        if file_path.exists():
            file_path.unlink()

        intro_duration = float(getattr(settings, "INTRO_DURATION_SECONDS", 5.0))
        speech_offset = float(
            getattr(settings, "SPEECH_START_OFFSET_SECONDS", intro_duration)
        )

        lines = [
            "[Script Info]",
            "ScriptType: v4.00+",
            "Collisions: Normal",
            "PlayDepth: 0",
            "",
            "[V4+ Styles]",
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
            "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
            "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
            "Style: Default,Arial,28,&H00FFFFFF,&H000000FF,&H00000000,&H64000000,"
            "0,0,0,0,100,100,0,0,1,2,1,8,40,40,30,1",
            "Style: Title,Arial,42,&H00FFFFFF,&H000000FF,&H00000000,&H64000000,"
            "1,0,0,0,100,100,0,0,1,2,1,5,60,60,40,1",
            "Style: TitleSub,Arial,26,&H00FFF2CC,&H000000FF,&H00000000,&H64000000,"
            "0,0,0,0,100,100,0,0,1,2,1,5,60,60,90,1",
            "",
            "[Events]",
            "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
        ]

        title_text = cls._wrap_text(content.title, width=30)
        subtitle_text = cls._wrap_text(
            f"{content.language.title()} Conversation • Level {content.level}",
            width=40,
        )

        lines.append(
            f"Dialogue: 0,0:00:00.00,{cls._format_time(intro_duration)},Title,,0,0,0,,{title_text}"
        )
        lines.append(
            f"Dialogue: 0,0:00:00.60,{cls._format_time(intro_duration)},TitleSub,,0,0,0,,{subtitle_text}"
        )

        subtitle_events = cls._build_subtitle_events(
            timeline=timeline,
            speech_offset=speech_offset,
        )

        for event in subtitle_events:
            speaker = event.get("speaker", "")
            text = event.get("text", "")

            color = cls.SPEAKER_COLORS.get(speaker, cls.DEFAULT_COLOR)
            wrapped_text = cls._wrap_text(text, width=cls.WRAP_WIDTH)

            subtitle_text = f"{{\\c{color}}}{wrapped_text}"

            lines.append(
                f"Dialogue: 0,{cls._format_time(event['start'])},{cls._format_time(event['end'])},Default,,0,0,0,,{subtitle_text}"
            )

        file_path.write_text("\n".join(lines), encoding="utf-8")

        return str(file_path)