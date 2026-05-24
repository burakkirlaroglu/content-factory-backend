# apps/media/services/video_service.py

import json
import subprocess
from pathlib import Path

from django.conf import settings

from apps.media.services.media_asset_service import MediaAssetService


class VideoService:
    @classmethod
    def render(cls, content):
        base_dir = Path(settings.BASE_DIR)

        output_dir = base_dir / "outputs" / "videos"
        output_dir.mkdir(parents=True, exist_ok=True)

        temp_dir = base_dir / "outputs" / "temp"
        temp_dir.mkdir(parents=True, exist_ok=True)

        background_path = base_dir / "outputs" / "backgrounds" / "bg.mp4"
        intro_video_path = base_dir / "outputs" / "intro" / "intro_silent.mp4"

        intro_music_path = base_dir / "outputs" / "music" / "intro.mp3"
        outro_music_path = base_dir / "outputs" / "music" / "outro.mp3"

        media_payload = MediaAssetService.get_payload_for_content(content)

        speech_audio_path = cls._resolve_media_path(
            media_payload.get("audio_path"),
            field_name="audio_path",
            content_id=content.id,
        )
        subtitle_path = cls._resolve_media_path(
            media_payload.get("subtitle_path"),
            field_name="subtitle_path",
            content_id=content.id,
        )

        cls._ensure_file_exists(background_path, "Background video")
        cls._ensure_file_exists(intro_video_path, "Intro video")
        cls._ensure_file_exists(intro_music_path, "Intro music")
        cls._ensure_file_exists(outro_music_path, "Outro music")
        cls._ensure_file_exists(speech_audio_path, "Speech audio")
        cls._ensure_file_exists(subtitle_path, "Subtitle file")

        final_audio_path = temp_dir / f"content_{content.id}_final_audio.mp3"
        output_path = output_dir / f"content_{content.id}.mp4"

        intro_duration = float(getattr(settings, "INTRO_DURATION_SECONDS", 5.0))
        outro_duration = float(getattr(settings, "OUTRO_DURATION_SECONDS", 6.0))

        cls._build_final_audio(
            intro_music_path=intro_music_path,
            speech_audio_path=speech_audio_path,
            outro_music_path=outro_music_path,
            output_path=final_audio_path,
            intro_duration=intro_duration,
            outro_duration=outro_duration,
        )

        total_audio_duration = cls._get_media_duration(final_audio_path)
        main_visual_duration = max(total_audio_duration - intro_duration, 0.1)

        command = [
            "ffmpeg",
            "-y",

            # background loop
            "-stream_loop", "-1",
            "-i", str(background_path),

            # intro visual loop
            "-stream_loop", "-1",
            "-i", str(intro_video_path),

            # final audio: intro music + speech + outro
            "-i", str(final_audio_path),

            "-filter_complex",
            (
                f"[1:v]"
                f"fps=30,"
                f"scale=1280:720:force_original_aspect_ratio=decrease,"
                f"pad=1280:720:(ow-iw)/2:(oh-ih)/2,"
                f"trim=duration={intro_duration},"
                f"setpts=PTS-STARTPTS"
                f"[intro_v];"

                f"[0:v]"
                f"fps=30,"
                f"scale=1280:720,"
                f"trim=duration={main_visual_duration},"
                f"setpts=PTS-STARTPTS"
                f"[main_v];"

                f"[intro_v][main_v]"
                f"concat=n=2:v=1:a=0"
                f"[base_v];"

                f"[base_v]"
                f"ass={cls._escape_ass_path(subtitle_path)}"
                f"[final_v]"
            ),

            "-map", "[final_v]",
            "-map", "2:a",
            "-c:v", "libx264",
            "-c:a", "aac",
            "-pix_fmt", "yuv420p",
            "-shortest",
            str(output_path),
        ]

        cls._run(command)

        return str(output_path)

    @staticmethod
    def _resolve_media_path(value, field_name: str, content_id: int) -> Path:
        if not value:
            raise ValueError(
                f"Cannot render video because {field_name} is empty. "
                f"content_id={content_id}"
            )

        path = Path(str(value))

        if path.is_absolute():
            return path

        base_dir = Path(settings.BASE_DIR)
        return (base_dir / path).resolve()

    @staticmethod
    def _ensure_file_exists(path: Path, label: str) -> None:
        if not path.exists():
            raise FileNotFoundError(f"{label} not found: {path}")

    @staticmethod
    def _escape_ass_path(path: Path) -> str:
        """
        ffmpeg ass filter path handling.

        Absolute paths can contain ':' or special chars.
        For our current Docker/Linux path usage, string path generally works.
        This keeps one place to adjust later if needed.
        """
        return str(path)

    @classmethod
    def _build_final_audio(
        cls,
        intro_music_path: Path,
        speech_audio_path: Path,
        outro_music_path: Path,
        output_path: Path,
        intro_duration: float,
        outro_duration: float,
    ):
        command = [
            "ffmpeg",
            "-y",

            "-i", str(intro_music_path),
            "-i", str(speech_audio_path),
            "-i", str(outro_music_path),

            "-filter_complex",
            (
                f"[0:a]atrim=0:{intro_duration + 2},"
                f"afade=t=out:st={intro_duration}:d=2,"
                f"volume=0.35[intro];"

                f"[1:a]adelay={int(intro_duration * 1000)}|{int(intro_duration * 1000)},"
                f"volume=1.25[speech];"

                f"[2:a]atrim=0:{outro_duration},"
                f"afade=t=in:st=0:d=1.5,"
                f"afade=t=out:st={max(0, outro_duration - 2)}:d=2,"
                f"volume=0.50[outro];"

                "[intro][speech]amix=inputs=2:duration=longest:dropout_transition=0[mixed_intro_speech];"
                "[mixed_intro_speech][outro]concat=n=2:v=0:a=1[final]"
            ),

            "-map", "[final]",
            "-ac", "2",
            "-ar", "44100",
            str(output_path),
        ]

        cls._run(command)

    @classmethod
    def _get_media_duration(cls, path: Path) -> float:
        command = [
            "ffprobe",
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "json",
            str(path),
        ]

        result = cls._run(
            command,
            capture_output=True,
            text=True,
        )

        data = json.loads(result.stdout)
        return float(data["format"]["duration"])

    @staticmethod
    def _run(
        command: list[str],
        capture_output: bool = False,
        text: bool = False,
    ):
        return subprocess.run(
            command,
            check=True,
            capture_output=capture_output,
            text=text,
        )