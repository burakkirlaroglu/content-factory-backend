# apps/media/services/audio_service.py

import json
import shutil
import subprocess
from pathlib import Path

import requests
from django.conf import settings

from apps.media.services.media_temp_path_service import MediaTempPathService
from apps.scripts.services.script_data_service import ScriptDataService
from apps.settings.registry import AppSettingKeys, TTSMode
from apps.settings.services import AppSettingService


class AudioService:
    EMOTION_VOICE_SETTINGS = {
        "curious": {"stability": 0.45, "similarity_boost": 0.75, "speed": 0.86},
        "explaining": {"stability": 0.60, "similarity_boost": 0.80, "speed": 0.82},
        "friendly": {"stability": 0.50, "similarity_boost": 0.75, "speed": 0.86},
        "excited": {"stability": 0.42, "similarity_boost": 0.75, "speed": 0.88},
        "thoughtful": {"stability": 0.65, "similarity_boost": 0.80, "speed": 0.78},
        "neutral": {"stability": 0.55, "similarity_boost": 0.75, "speed": 0.84},
    }

    SAMPLE_RATE = 44100
    CHANNELS = 2

    SILENT_MIN_SEGMENT_DURATION_SECONDS = 0.8

    SILENT_WORDS_PER_MINUTE_BY_EMOTION = {
        "excited": 150,
        "curious": 142,
        "friendly": 140,
        "neutral": 135,
        "explaining": 125,
        "thoughtful": 118,
    }

    @classmethod
    def generate(cls, content):
        script_payload = ScriptDataService.get_payload_for_content(content)
        dialogue = script_payload.get("dialogue") or []

        if not dialogue:
            raise ValueError("Cannot generate audio because dialogue is empty.")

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

        audio_items = []
        synced_timeline = []

        current_time = 0.0
        is_silent_mode = cls._is_silent_mode()

        for index, item in enumerate(dialogue, start=1):
            if not isinstance(item, dict):
                continue

            speaker = item.get("speaker")
            text = item.get("text", "")
            emotion = item.get("emotion", "neutral")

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
        emotion = (emotion or "neutral").lower()
        return cls.EMOTION_VOICE_SETTINGS.get(
            emotion,
            cls.EMOTION_VOICE_SETTINGS["neutral"],
        )

    @staticmethod
    def _calculate_pause(text: str, emotion: str, requested_pause=None) -> float:
        word_count = len(text.split())
        emotion = (emotion or "neutral").lower()

        try:
            pause = float(requested_pause) if requested_pause is not None else 0.38
        except (TypeError, ValueError):
            pause = 0.38

        if word_count <= 3:
            pause = min(pause, 0.24)
        elif word_count <= 7:
            pause = min(pause, 0.32)
        elif word_count <= 14:
            pause = min(pause, 0.42)
        else:
            pause = min(pause, 0.52)

        if emotion in ["excited", "curious", "friendly"]:
            pause *= 0.92

        if emotion in ["thoughtful", "explaining"]:
            pause *= 1.05

        return max(0.18, min(pause, 0.58))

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
        emotion = (emotion or "neutral").lower()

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