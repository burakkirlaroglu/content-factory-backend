# apps/media/services/video_service.py

from __future__ import annotations

import json
import logging
import subprocess
import time
from pathlib import Path

from django.conf import settings

from apps.media.exceptions import (
    FFmpegExecutionError,
    FFprobeExecutionError,
    MediaInputFileInvalidError,
    MediaInputFileMissingError,
    MediaOutputWriteError,
    MediaToolMissingError,
)
from apps.media.services.media_asset_path_service import MediaAssetPathService
from apps.media.services.media_temp_path_service import MediaTempPathService

logger = logging.getLogger(__name__)


class VideoService:
    @classmethod
    def render(
            cls,
            content,
            *,
            speech_audio_path: str | Path,
            subtitle_path: str | Path,
    ):
        speech_audio_path = Path(speech_audio_path)
        subtitle_path = Path(subtitle_path)

        render_workdir = MediaTempPathService.get_content_workdir(content.id) / "video"
        render_workdir.mkdir(parents=True, exist_ok=True)

        background_path = MediaAssetPathService.get_background_video_path()
        intro_video_path = MediaAssetPathService.get_intro_video_path()
        intro_music_path = MediaAssetPathService.get_intro_music_path()
        outro_music_path = MediaAssetPathService.get_outro_music_path()

        if not intro_video_path.exists():
            intro_video_path = background_path

        cls._ensure_file_exists(background_path, "Background video")
        cls._ensure_file_exists(intro_music_path, "Intro music")
        cls._ensure_file_exists(outro_music_path, "Outro music")
        cls._ensure_media_readable(speech_audio_path, "Speech audio")
        cls._ensure_file_exists(subtitle_path, "Subtitle file")

        final_audio_path = render_workdir / "final_audio.mp3"
        output_path = MediaTempPathService.content_video_path(content.id)

        cls._ensure_output_directory_writable(final_audio_path.parent)
        cls._ensure_output_directory_writable(output_path.parent)

        for path in [final_audio_path, output_path]:
            if path.exists():
                path.unlink()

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

        FPS = 24
        VIDEO_WIDTH = 1280
        VIDEO_HEIGHT = 720

        X264_PRESET = "veryfast"
        X264_CRF = "26"
        X264_THREADS = "1"
        AUDIO_BITRATE = "128k"

        command = [
            # Small VPS friendly priority.
            # If "ionice" is not available in the Docker image, remove:
            # "ionice", "-c2", "-n7",
            "nice", "-n", "10",
            "ionice", "-c2", "-n7",

            "ffmpeg",
            "-y",

            # Background loop for main visual.
            "-stream_loop", "-1",
            "-i", str(background_path),

            # Intro video loop.
            "-stream_loop", "-1",
            "-i", str(intro_video_path),

            # Final audio.
            "-i", str(final_audio_path),

            "-filter_complex",
            (
                # Normalize intro video.
                f"[1:v]"
                f"fps={FPS},"
                f"scale={VIDEO_WIDTH}:{VIDEO_HEIGHT}:force_original_aspect_ratio=decrease,"
                f"pad={VIDEO_WIDTH}:{VIDEO_HEIGHT}:(ow-iw)/2:(oh-ih)/2,"
                f"trim=duration={intro_duration},"
                f"setpts=PTS-STARTPTS"
                f"[intro_v];"

                # Normalize main/background video.
                f"[0:v]"
                f"fps={FPS},"
                f"scale={VIDEO_WIDTH}:{VIDEO_HEIGHT},"
                f"trim=duration={main_visual_duration},"
                f"setpts=PTS-STARTPTS"
                f"[main_v];"

                # Combine intro + main visual.
                f"[intro_v][main_v]"
                f"concat=n=2:v=1:a=0"
                f"[base_v];"

                # Burn ASS subtitles into final video.
                f"[base_v]"
                f"ass={cls._escape_ass_path(subtitle_path)}"
                f"[final_v]"
            ),

            "-map", "[final_v]",
            "-map", "2:a",

            # Video encoding: small VPS friendly.
            "-c:v", "libx264",
            "-preset", X264_PRESET,
            "-crf", X264_CRF,
            "-threads", X264_THREADS,

            # Audio encoding.
            "-c:a", "aac",
            "-b:a", AUDIO_BITRATE,

            # YouTube/player compatibility.
            "-pix_fmt", "yuv420p",

            # Stop when the shortest stream ends.
            "-shortest",

            str(output_path),
        ]

        cls._run(command, step="render_video")

        cls._ensure_media_readable(output_path, "Rendered video output")

        return str(output_path)

    @classmethod
    def _ensure_file_exists(cls, path: Path, label: str) -> None:
        if not path.exists():
            raise MediaInputFileMissingError(
                f"{label} not found.",
                technical_message=f"{label} not found: {path}",
                step="render_video",
                metadata={
                    "label": label,
                    "path": cls._safe_path(path),
                },
            )

        if not path.is_file():
            raise MediaInputFileInvalidError(
                f"{label} is not a file.",
                technical_message=f"{label} is not a file: {path}",
                step="render_video",
                metadata={
                    "label": label,
                    "path": cls._safe_path(path),
                },
            )

        size = path.stat().st_size

        if size <= 0:
            raise MediaInputFileInvalidError(
                f"{label} is empty.",
                technical_message=f"{label} is empty: {path}",
                step="render_video",
                metadata={
                    "label": label,
                    "path": cls._safe_path(path),
                    "size": size,
                },
            )

    @classmethod
    def _ensure_media_readable(cls, path: Path, label: str) -> None:
        """
        Ensures a media file exists, is non-empty, and can be read by ffprobe.

        This is stronger than _ensure_file_exists().
        It catches cases where a file exists on disk but is still partial,
        corrupted, or not readable as a valid media container.
        """
        cls._ensure_file_exists(path, label)

        command = [
            "ffprobe",
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "json",
            str(path),
        ]

        try:
            result = cls._run(
                command,
                capture_output=True,
                text=True,
                step="validate_media_input",
            )

            data = json.loads(result.stdout or "{}")
            duration = data.get("format", {}).get("duration")

            if duration is None:
                raise ValueError("ffprobe output does not contain format.duration")

            duration_value = float(duration)

            if duration_value <= 0:
                raise ValueError(f"Invalid media duration: {duration_value}")

        except (json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
            raise MediaInputFileInvalidError(
                f"{label} is not a readable media file.",
                user_message=(
                    "Medya dosyası henüz hazır değil veya okunamıyor. "
                    "Lütfen birkaç saniye sonra tekrar deneyin."
                ),
                technical_message=f"{label} ffprobe validation failed: {exc}",
                error_code="media_input_file_invalid",
                step="validate_media_input",
                metadata={
                    "label": label,
                    "path": cls._safe_path(path),
                    "stdout_tail": cls._tail(
                        result.stdout if "result" in locals() else "",
                        limit=2000,
                    ),
                },
            ) from exc

    @staticmethod
    def _ensure_output_directory_writable(directory: Path) -> None:
        if not directory.exists():
            try:
                directory.mkdir(parents=True, exist_ok=True)
            except OSError as exc:
                raise MediaOutputWriteError(
                    "Output directory could not be created.",
                    technical_message=str(exc),
                    step="render_video",
                    metadata={
                        "directory": str(directory),
                    },
                ) from exc

        if not directory.is_dir():
            raise MediaOutputWriteError(
                "Output path parent is not a directory.",
                technical_message=f"Output path parent is not a directory: {directory}",
                step="render_video",
                metadata={
                    "directory": str(directory),
                },
            )

    @staticmethod
    def _escape_ass_path(path: Path) -> str:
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
        cls._ensure_media_readable(intro_music_path, "Intro music")
        cls._ensure_media_readable(speech_audio_path, "Speech audio")
        cls._ensure_media_readable(outro_music_path, "Outro music")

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

        max_attempts = 2

        for attempt in range(1, max_attempts + 1):
            try:
                if output_path.exists():
                    output_path.unlink()

                cls._run(command, step="build_final_audio")
                cls._ensure_media_readable(output_path, "Final audio output")
                return

            except FFmpegExecutionError as exc:
                error_code = getattr(exc, "error_code", None)

                should_retry = (
                        attempt < max_attempts
                        and error_code in {
                            "media_input_file_invalid",
                            "media_input_file_missing",
                            "ffmpeg_execution_failed",
                        }
                )

                if not should_retry:
                    raise

                logger.warning(
                    (
                        "Retrying build_final_audio after transient media error. "
                        "attempt=%s max_attempts=%s error_code=%s output_path=%s"
                    ),
                    attempt,
                    max_attempts,
                    error_code,
                    cls._safe_path(output_path),
                )

                time.sleep(2)

                cls._ensure_media_readable(intro_music_path, "Intro music")
                cls._ensure_media_readable(speech_audio_path, "Speech audio")
                cls._ensure_media_readable(outro_music_path, "Outro music")

    @classmethod
    def _get_media_duration(cls, path: Path) -> float:
        cls._ensure_media_readable(path, "Media duration input")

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
            step="probe_media_duration",
        )

        try:
            data = json.loads(result.stdout)
            return float(data["format"]["duration"])
        except (json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
            raise FFprobeExecutionError(
                "Media duration could not be parsed.",
                technical_message=f"Invalid ffprobe output: {result.stdout}",
                step="probe_media_duration",
                metadata={
                    "path": cls._safe_path(path),
                    "stdout_tail": cls._tail(result.stdout),
                },
            ) from exc

    @classmethod
    def _run(
            cls,
            command: list[str],
            capture_output: bool = True,
            text: bool = True,
            *,
            step: str = "media_command",
    ):
        try:
            return subprocess.run(
                command,
                check=True,
                capture_output=capture_output,
                text=text,
            )

        except FileNotFoundError as exc:
            tool_name = command[0] if command else "media_tool"

            logger.exception(
                "Media command tool not found. step=%s tool=%s",
                step,
                tool_name,
            )

            raise MediaToolMissingError(
                f"Media tool not found: {tool_name}",
                technical_message=str(exc),
                step=step,
                metadata={
                    "tool": tool_name,
                    "command": cls._safe_command(command),
                },
            ) from exc

        except subprocess.CalledProcessError as exc:
            stdout = exc.stdout or ""
            stderr = exc.stderr or ""
            error_code = cls._detect_command_error_code(stderr=stderr, stdout=stdout)

            logger.exception(
                "Media command failed. step=%s returncode=%s error_code=%s stderr_tail=%s",
                step,
                exc.returncode,
                error_code,
                cls._tail(stderr),
            )

            exception_class = cls._get_execution_exception_class(command)

            raise exception_class(
                "Media command failed.",
                user_message=cls._build_user_friendly_message(error_code),
                technical_message=cls._tail(stderr) or cls._tail(stdout) or str(exc),
                error_code=error_code,
                step=step,
                metadata={
                    "command": cls._safe_command(command),
                    "returncode": exc.returncode,
                    "stdout_tail": cls._tail(stdout, limit=2000),
                    "stderr_tail": cls._tail(stderr, limit=4000),
                },
            ) from exc

    @staticmethod
    def _get_execution_exception_class(command: list[str]):
        executable = command[0] if command else ""

        if executable == "ffprobe":
            return FFprobeExecutionError

        # Handles commands wrapped like: nice -n 10 ionice ... ffmpeg
        if "ffprobe" in command:
            return FFprobeExecutionError

        return FFmpegExecutionError

    @classmethod
    def _build_user_friendly_message(cls, error_code: str) -> str:
        messages = {
            "media_input_file_missing": (
                "Video oluşturulamadı. Gerekli ses, altyazı, arka plan veya "
                "müzik dosyalarından biri bulunamadı."
            ),
            "media_input_file_invalid": (
                "Video oluşturulamadı. Medya dosyalarından biri okunamadı "
                "veya geçersiz formatta."
            ),
            "media_permission_denied": (
                "Video oluşturulamadı. Sunucu dosya izinleri nedeniyle "
                "işlemi tamamlayamadı."
            ),
            "media_output_write_error": (
                "Video oluşturulamadı. Sunucu çıktı dosyasını yazamadı. "
                "Disk alanı veya dosya yolu kontrol edilmeli."
            ),
            "ffmpeg_filter_error": (
                "Video oluşturulamadı. Ses/video birleştirme aşamasında "
                "teknik bir sorun oluştu."
            ),
            "ffmpeg_execution_failed": (
                "Video oluşturulamadı. Video işleme aracı işlemi tamamlayamadı. "
                "Lütfen tekrar deneyin."
            ),
            "ffprobe_execution_failed": (
                "Video oluşturulamadı. Medya dosyasının süresi okunamadı."
            ),
        }

        return messages.get(
            error_code,
            "Video oluşturulamadı. Lütfen pipeline’ı tekrar deneyin. "
            "Sorun devam ederse teknik loglar kontrol edilmeli.",
        )

    @staticmethod
    def _detect_command_error_code(*, stderr: str, stdout: str = "") -> str:
        normalized = f"{stderr or ''}\n{stdout or ''}".lower()

        if "no such file or directory" in normalized:
            return "media_input_file_missing"

        if (
                "invalid data found when processing input" in normalized
                or "moov atom not found" in normalized
                or "header missing" in normalized
                or "could not find codec parameters" in normalized
        ):
            return "media_input_file_invalid"

        if "permission denied" in normalized:
            return "media_permission_denied"

        if (
                "no space left on device" in normalized
                or "error writing" in normalized
                or "failed to write" in normalized
                or "could not write header" in normalized
        ):
            return "media_output_write_error"

        if (
                "error initializing complex filters" in normalized
                or "filter_complex" in normalized
                or "cannot find a matching stream" in normalized
                or "stream specifier" in normalized
                or "error while filtering" in normalized
        ):
            return "ffmpeg_filter_error"

        if "ffprobe" in normalized:
            return "ffprobe_execution_failed"

        return "ffmpeg_execution_failed"

    @staticmethod
    def _safe_path(path: Path) -> str:
        path_str = str(path)

        replacements = [
            "/app/outputs/",
            "/app/media/",
            "/tmp/",
        ]

        for prefix in replacements:
            if path_str.startswith(prefix):
                return f"{prefix}<redacted>/{path.name}"

        return path_str

    @classmethod
    def _safe_command(cls, command: list[str]) -> list[str]:
        safe_parts: list[str] = []

        for part in command:
            value = str(part)

            if value.startswith(("http://", "https://")):
                safe_parts.append("<url>")
                continue

            lowered = value.lower()

            if any(secret_word in lowered for secret_word in ["token", "secret", "apikey", "api_key", "key="]):
                safe_parts.append("<redacted>")
                continue

            path = Path(value)

            if value.startswith(("/app/outputs/", "/app/media/", "/tmp/")):
                safe_parts.append(cls._safe_path(path))
                continue

            safe_parts.append(value)

        return safe_parts

    @staticmethod
    def _tail(value: str | bytes | None, *, limit: int = 4000) -> str:
        if value is None:
            return ""

        if isinstance(value, bytes):
            value = value.decode(errors="replace")

        return value[-limit:]
