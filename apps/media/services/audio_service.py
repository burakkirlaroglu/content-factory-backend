# apps/media/services/audio_service.py

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import requests
from django.conf import settings

from apps.media.services.media_temp_path_service import MediaTempPathService
from apps.scripts.services.script_data_service import ScriptDataService
from apps.settings.registry import AppSettingKeys, TTSMode
from apps.settings.services import AppSettingService


class AudioService:
    """
    Generates content audio from manual/AI dialogue payload.

    Main goals:
    - Keep timeline synchronized with generated audio.
    - Reduce robotic pauses between turns.
    - Make TTS more podcast-like and less lesson-reader-like.
    - Preserve the existing media pipeline structure.
    """

    # Toggle this off if you want 1 dialogue item = 1 exact TTS segment.
    # When True, only very safe same-speaker short turns are merged.
    MERGE_CONSECUTIVE_SAME_SPEAKER_TURNS = True

    SAMPLE_RATE = 44100
    CHANNELS = 2

    SILENT_MIN_SEGMENT_DURATION_SECONDS = 0.8

    # More natural than 0.78-0.88 heavy slow mode.
    # Still B1-friendly, but less robotic / sleepy.
    EMOTION_VOICE_SETTINGS = {
        # Core emotions
        "neutral": {
            "stability": 0.50,
            "similarity_boost": 0.75,
            "speed": 0.95,
        },
        "friendly": {
            "stability": 0.44,
            "similarity_boost": 0.75,
            "speed": 0.97,
        },
        "curious": {
            "stability": 0.42,
            "similarity_boost": 0.75,
            "speed": 0.96,
        },
        "explaining": {
            "stability": 0.52,
            "similarity_boost": 0.78,
            "speed": 0.94,
        },
        "thoughtful": {
            "stability": 0.58,
            "similarity_boost": 0.78,
            "speed": 0.90,
        },
        "excited": {
            "stability": 0.35,
            "similarity_boost": 0.72,
            "speed": 1.02,
        },

        # Common conversation/script emotions
        "professional": {
            "stability": 0.55,
            "similarity_boost": 0.78,
            "speed": 0.94,
        },
        "playful": {
            "stability": 0.38,
            "similarity_boost": 0.72,
            "speed": 1.00,
        },
        "warm": {
            "stability": 0.46,
            "similarity_boost": 0.76,
            "speed": 0.96,
        },
        "helpful": {
            "stability": 0.50,
            "similarity_boost": 0.77,
            "speed": 0.95,
        },
        "clear": {
            "stability": 0.52,
            "similarity_boost": 0.78,
            "speed": 0.95,
        },
        "confident": {
            "stability": 0.48,
            "similarity_boost": 0.76,
            "speed": 0.97,
        },
        "positive": {
            "stability": 0.42,
            "similarity_boost": 0.75,
            "speed": 0.98,
        },
        "engaged": {
            "stability": 0.43,
            "similarity_boost": 0.75,
            "speed": 0.97,
        },
        "balanced": {
            "stability": 0.54,
            "similarity_boost": 0.78,
            "speed": 0.94,
        },
        "awkward": {
            "stability": 0.48,
            "similarity_boost": 0.74,
            "speed": 0.93,
        },
        "slightly_nervous": {
            "stability": 0.44,
            "similarity_boost": 0.74,
            "speed": 0.96,
        },
        "summarizing": {
            "stability": 0.54,
            "similarity_boost": 0.78,
            "speed": 0.94,
        },
        "transition": {
            "stability": 0.52,
            "similarity_boost": 0.76,
            "speed": 0.95,
        },
        "recap": {
            "stability": 0.54,
            "similarity_boost": 0.78,
            "speed": 0.94,
        },
        "outro": {
            "stability": 0.50,
            "similarity_boost": 0.76,
            "speed": 0.94,
        },
    }

    SILENT_WORDS_PER_MINUTE_BY_EMOTION = {
        "excited": 155,
        "playful": 150,
        "positive": 148,
        "curious": 145,
        "friendly": 145,
        "engaged": 145,
        "warm": 140,
        "helpful": 138,
        "clear": 136,
        "neutral": 135,
        "professional": 132,
        "balanced": 130,
        "explaining": 128,
        "summarizing": 128,
        "thoughtful": 122,
        "awkward": 120,
        "slightly_nervous": 132,
        "transition": 132,
        "recap": 128,
        "outro": 125,
    }

    EMOTION_ALIASES = {
        "explain": "explaining",
        "explainer": "explaining",
        "summary": "summarizing",
        "summarize": "summarizing",
        "serious": "balanced",
        "calm": "balanced",
        "kind": "warm",
        "encouraging": "warm",
        "supportive": "warm",
        "light_laugh": "playful",
        "funny": "playful",
        "joke": "playful",
        "nervous": "slightly_nervous",
        "uncertain": "slightly_nervous",
    }

    @classmethod
    def generate(cls, content):
        script_payload = ScriptDataService.get_payload_for_content(content)
        dialogue = script_payload.get("dialogue") or []

        if not dialogue:
            raise ValueError("Cannot generate audio because dialogue is empty.")

        dialogue = cls._prepare_dialogue_for_tts(dialogue)

        if not dialogue:
            raise ValueError("Cannot generate audio because prepared dialogue is empty.")

        audio_workdir = MediaTempPathService.get_content_workdir(content.id) / "audio"
        segment_dir = audio_workdir / "segments"
        final_audio_path = MediaTempPathService.content_audio_path(content.id)
        final_wav_path = audio_workdir / "audio.wav"

        audio_workdir.mkdir(parents=True, exist_ok=True)

        if segment_dir.exists():
            shutil.rmtree(segment_dir)

        segment_dir.mkdir(parents=True, exist_ok=True)

        for path in [final_audio_path, final_wav_path]:
            if path.exists():
                path.unlink()

        audio_items: list[Path] = []
        synced_timeline: list[dict[str, Any]] = []

        current_time = 0.0
        is_silent_mode = cls._is_silent_mode()

        for index, item in enumerate(dialogue, start=1):
            speaker = item["speaker"]
            text = item["text"]
            emotion = cls._normalize_emotion(item.get("emotion", "neutral"))

            pause = cls._calculate_pause(
                text=text,
                emotion=emotion,
                requested_pause=item.get("pause_after_seconds"),
            )

            voice_id = None

            if not is_silent_mode:
                voice_id = cls._get_voice_id(speaker)

            raw_mp3_path = segment_dir / f"segment_{index:03}_raw.mp3"
            segment_wav_path = segment_dir / f"segment_{index:03}.wav"
            silence_wav_path = segment_dir / f"silence_{index:03}.wav"

            cls._generate_segment_audio_by_mode(
                text=text,
                voice_id=voice_id,
                output_path=raw_mp3_path,
                emotion=emotion,
                is_silent_mode=is_silent_mode,
            )

            cls._convert_to_wav(
                input_path=raw_mp3_path,
                output_path=segment_wav_path,
            )

            segment_duration = cls._get_audio_duration(segment_wav_path)

            start = current_time
            end = start + segment_duration

            audio_items.append(segment_wav_path)

            actual_silence_duration = 0.0

            if pause > 0:
                cls._generate_silence_wav(
                    duration=pause,
                    output_path=silence_wav_path,
                )

                actual_silence_duration = cls._get_audio_duration(silence_wav_path)
                audio_items.append(silence_wav_path)

            synced_timeline.append(
                {
                    "speaker": speaker,
                    "text": text,
                    "start": start,
                    "end": end,
                    "duration": segment_duration,
                    "pause_after_seconds": actual_silence_duration,
                    "emotion": emotion,
                    "source_indexes": item.get("source_indexes", [index]),
                }
            )

            current_time = end + actual_silence_duration

        cls._merge_wav_files(audio_items, final_wav_path)
        cls._convert_wav_to_mp3(final_wav_path, final_audio_path)

        timeline = [
            {
                **item,
                "start": round(item["start"], 3),
                "end": round(item["end"], 3),
                "duration": round(item["duration"], 3),
                "pause_after_seconds": round(item["pause_after_seconds"], 3),
            }
            for item in synced_timeline
        ]

        ScriptDataService.update_for_content(
            content=content,
            timeline=timeline,
        )

        return str(final_audio_path)

    @classmethod
    def _prepare_dialogue_for_tts(cls, dialogue: list[dict]) -> list[dict]:
        """
        Clean dialogue and optionally merge very short same-speaker consecutive turns.

        Why:
        - Separate TTS calls for tiny continuation turns can sound robotic.
        - Merging only same-speaker, short, same-emotion turns gives the TTS model
          a little more context without destroying the conversation structure.

        Safety:
        - Never merges different speakers.
        - Never merges long turns.
        - Never merges role-play answers with different emotion.
        """
        prepared: list[dict[str, Any]] = []

        for original_index, item in enumerate(dialogue, start=1):
            if not isinstance(item, dict):
                continue

            speaker = item.get("speaker")
            text = (item.get("text") or "").strip()
            emotion = cls._normalize_emotion(item.get("emotion", "neutral"))
            pause = item.get("pause_after_seconds")

            if not speaker or not text:
                continue

            cleaned_item = {
                **item,
                "speaker": speaker,
                "text": text,
                "emotion": emotion,
                "pause_after_seconds": pause,
                "source_indexes": [original_index],
            }

            if not cls.MERGE_CONSECUTIVE_SAME_SPEAKER_TURNS:
                prepared.append(cleaned_item)
                continue

            if prepared and cls._can_merge_tts_turns(prepared[-1], cleaned_item):
                previous = prepared[-1]
                previous["text"] = cls._join_tts_text(
                    previous["text"],
                    cleaned_item["text"],
                )
                previous["pause_after_seconds"] = cleaned_item["pause_after_seconds"]
                previous["source_indexes"].extend(cleaned_item["source_indexes"])
                continue

            prepared.append(cleaned_item)

        return prepared

    @staticmethod
    def _can_merge_tts_turns(previous: dict, current: dict) -> bool:
        previous_text = previous.get("text") or ""
        current_text = current.get("text") or ""

        previous_word_count = len(previous_text.split())
        current_word_count = len(current_text.split())

        same_speaker = previous.get("speaker") == current.get("speaker")
        same_emotion = previous.get("emotion") == current.get("emotion")

        if not same_speaker or not same_emotion:
            return False

        # Keep this conservative.
        if previous_word_count > 10:
            return False

        if current_word_count > 18:
            return False

        # Avoid very long merged blocks.
        if previous_word_count + current_word_count > 26:
            return False

        # Avoid merging if previous is clearly an ending / transition.
        if previous_text.rstrip().endswith(("?", "!", ":")):
            return False

        return True

    @staticmethod
    def _join_tts_text(previous_text: str, current_text: str) -> str:
        previous_text = previous_text.rstrip()
        current_text = current_text.lstrip()

        if not previous_text:
            return current_text

        if not current_text:
            return previous_text

        return f"{previous_text} {current_text}"

    @classmethod
    def _normalize_emotion(cls, emotion: str | None) -> str:
        emotion = (emotion or "neutral").strip().lower()
        emotion = emotion.replace("-", "_").replace(" ", "_")
        emotion = cls.EMOTION_ALIASES.get(emotion, emotion)

        if emotion not in cls.EMOTION_VOICE_SETTINGS:
            return "neutral"

        return emotion

    @classmethod
    def _is_silent_mode(cls) -> bool:
        tts_mode = AppSettingService.get_value(AppSettingKeys.TTS_MODE)
        return tts_mode == TTSMode.SILENT

    @classmethod
    def _generate_segment_audio_by_mode(
        cls,
        text: str,
        voice_id: str | None,
        output_path: Path,
        emotion: str,
        is_silent_mode: bool,
    ):
        if is_silent_mode:
            cls._generate_silent_segment_audio(
                text=text,
                output_path=output_path,
                emotion=emotion,
            )
            return

        if not voice_id:
            raise ValueError("voice_id is required for real TTS mode")

        cls._generate_segment_audio(
            text=text,
            voice_id=voice_id,
            output_path=output_path,
            emotion=emotion,
        )

    @staticmethod
    def _get_voice_id(speaker: str) -> str:
        voice_map = {
            "Olivia": settings.ELEVEN_VOICE_EMMA,
            "William": settings.ELEVEN_VOICE_DAVID,
        }

        voice_id = voice_map.get(speaker)

        if not voice_id:
            raise ValueError(f"No voice configured for speaker: {speaker}")

        return voice_id

    @classmethod
    def _get_voice_settings(cls, emotion: str) -> dict:
        emotion = cls._normalize_emotion(emotion)
        return cls.EMOTION_VOICE_SETTINGS.get(
            emotion,
            cls.EMOTION_VOICE_SETTINGS["neutral"],
        )

    @staticmethod
    def _calculate_pause(text: str, emotion: str, requested_pause=None) -> float:
        """
        Natural pause policy.

        Old problem:
        - Too many 0.7-0.8 pauses made the audio feel like separate clips.

        New behavior:
        - Quick reactions are very short.
        - Normal turns are 0.20-0.45.
        - Longer pauses are reserved for transition/recap/outro.
        """
        word_count = len((text or "").split())
        emotion = (emotion or "neutral").lower()

        try:
            requested = float(requested_pause) if requested_pause is not None else None
        except (TypeError, ValueError):
            requested = None

        if word_count <= 3:
            pause = 0.16
        elif word_count <= 7:
            pause = 0.22
        elif word_count <= 14:
            pause = 0.32
        elif word_count <= 28:
            pause = 0.42
        else:
            pause = 0.50

        # Respect explicit requested pause only as an upper limit for normal turns.
        # This prevents old JSON values like 0.8 from making every turn slow.
        if requested is not None:
            pause = min(requested, pause)

        if emotion in {
            "excited",
            "curious",
            "friendly",
            "playful",
            "positive",
            "engaged",
            "warm",
        }:
            pause *= 0.90

        if emotion in {
            "thoughtful",
            "professional",
            "explaining",
            "balanced",
            "summarizing",
            "clear",
        }:
            pause *= 1.03

        if emotion in {"transition", "recap"}:
            pause = max(pause, 0.62)

        if emotion == "outro":
            pause = max(pause, 0.80)

        return round(max(0.12, min(pause, 0.85)), 3)

    @classmethod
    def _generate_segment_audio(
        cls,
        text: str,
        voice_id: str,
        output_path: Path,
        emotion: str,
    ):
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"

        headers = {
            "xi-api-key": settings.ELEVENLABS_API_KEY,
            "Content-Type": "application/json",
        }

        payload = {
            "text": text,
            "model_id": "eleven_multilingual_v2",
            "voice_settings": cls._get_voice_settings(emotion),
        }

        response = requests.post(
            url,
            json=payload,
            headers=headers,
            timeout=60,
        )

        if response.status_code >= 400:
            raise RuntimeError(
                f"ElevenLabs TTS failed: {response.status_code} - {response.text}"
            )

        output_path.write_bytes(response.content)

    @classmethod
    def _generate_silent_segment_audio(
        cls,
        text: str,
        output_path: Path,
        emotion: str,
    ):
        duration = cls._estimate_silent_segment_duration(
            text=text,
            emotion=emotion,
        )

        command = [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"anullsrc=r={cls.SAMPLE_RATE}:cl=stereo",
            "-t",
            str(duration),
            "-q:a",
            "9",
            "-acodec",
            "libmp3lame",
            str(output_path),
        ]

        subprocess.run(command, check=True)

    @classmethod
    def _estimate_silent_segment_duration(
        cls,
        text: str,
        emotion: str,
    ) -> float:
        word_count = len((text or "").split())
        emotion = cls._normalize_emotion(emotion)

        words_per_minute = cls.SILENT_WORDS_PER_MINUTE_BY_EMOTION.get(
            emotion,
            cls.SILENT_WORDS_PER_MINUTE_BY_EMOTION["neutral"],
        )

        if word_count <= 0:
            return cls.SILENT_MIN_SEGMENT_DURATION_SECONDS

        duration = (word_count / words_per_minute) * 60

        return round(
            max(duration, cls.SILENT_MIN_SEGMENT_DURATION_SECONDS),
            3,
        )

    @classmethod
    def _convert_to_wav(cls, input_path: Path, output_path: Path):
        command = [
            "ffmpeg",
            "-y",
            "-i",
            str(input_path),
            "-ac",
            str(cls.CHANNELS),
            "-ar",
            str(cls.SAMPLE_RATE),
            "-acodec",
            "pcm_s16le",
            str(output_path),
        ]

        subprocess.run(command, check=True)

    @classmethod
    def _generate_silence_wav(cls, duration: float, output_path: Path):
        command = [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"anullsrc=r={cls.SAMPLE_RATE}:cl=stereo",
            "-t",
            str(duration),
            "-acodec",
            "pcm_s16le",
            str(output_path),
        ]

        subprocess.run(command, check=True)

    @staticmethod
    def _get_audio_duration(path: Path) -> float:
        command = [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "json",
            str(path),
        ]

        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=True,
        )

        data = json.loads(result.stdout)
        return float(data["format"]["duration"])

    @staticmethod
    def _merge_wav_files(audio_paths: list[Path], output_path: Path):
        if not audio_paths:
            raise ValueError("No audio files generated")

        list_file = output_path.parent / f"{output_path.stem}_wav_files.txt"

        list_file.write_text(
            "\n".join(
                [
                    f"file '{path.resolve()}'"
                    for path in audio_paths
                ]
            ),
            encoding="utf-8",
        )

        command = [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(list_file),
            "-acodec",
            "pcm_s16le",
            str(output_path),
        ]

        subprocess.run(command, check=True)

    @classmethod
    def _convert_wav_to_mp3(cls, input_path: Path, output_path: Path):
        command = [
            "ffmpeg",
            "-y",
            "-i",
            str(input_path),
            "-ac",
            str(cls.CHANNELS),
            "-ar",
            str(cls.SAMPLE_RATE),
            "-b:a",
            "192k",
            str(output_path),
        ]

        subprocess.run(command, check=True)