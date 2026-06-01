# apps/media/exceptions.py

from __future__ import annotations

from typing import Any


class MediaError(Exception):
    """
    Base exception for media domain failures.

    user_message:
        UI/API tarafında gösterilecek temiz mesaj.

    technical_message:
        Log/Sentry/pipeline event metadata içinde tutulacak teknik detay.

    error_code:
        Stabil, machine-readable hata kodu.

    step:
        Pipeline/media step adı.

    metadata:
        Debug için structured detay.
    """

    default_user_message = (
        "Medya oluşturma sırasında bir sorun oluştu. "
        "Lütfen işlemi tekrar deneyin."
    )
    default_error_code = "media_error"

    def __init__(
        self,
        message: str | None = None,
        *,
        user_message: str | None = None,
        technical_message: str | None = None,
        error_code: str | None = None,
        step: str | None = None,
        metadata: dict[str, Any] | None = None,
    ):
        self.message = message or self.default_user_message
        self.user_message = user_message or self.default_user_message
        self.technical_message = technical_message or self.message
        self.error_code = error_code or self.default_error_code
        self.step = step
        self.metadata = metadata or {}

        super().__init__(self.message)

    def to_event_metadata(self) -> dict[str, Any]:
        return {
            "error_code": self.error_code,
            "step": self.step,
            "technical_message": self.technical_message,
            **self.metadata,
        }


class MediaValidationError(MediaError):
    default_user_message = "Medya oluşturma için gerekli bilgiler doğrulanamadı."
    default_error_code = "media_validation_error"


class MediaInputFileMissingError(MediaValidationError):
    default_user_message = (
        "Medya oluşturulamadı. Gerekli ses, altyazı, arka plan veya müzik "
        "dosyalarından biri bulunamadı."
    )
    default_error_code = "media_input_file_missing"


class MediaInputFileInvalidError(MediaValidationError):
    default_user_message = (
        "Medya oluşturulamadı. Gerekli medya dosyalarından biri geçersiz "
        "veya okunamıyor."
    )
    default_error_code = "media_input_file_invalid"


class MediaOutputWriteError(MediaError):
    default_user_message = (
        "Medya oluşturulamadı. Sunucu çıktı dosyasını yazamadı. "
        "Disk alanı veya dosya izinleri kontrol edilmeli."
    )
    default_error_code = "media_output_write_error"


class MediaToolMissingError(MediaError):
    default_user_message = (
        "Medya oluşturma aracı sunucuda bulunamadı. "
        "Lütfen sistem yöneticisine bildirin."
    )
    default_error_code = "media_tool_missing"


class AudioGenerationError(MediaError):
    default_user_message = (
        "Ses oluşturma sırasında bir sorun oluştu. "
        "Lütfen işlemi tekrar deneyin."
    )
    default_error_code = "audio_generation_failed"


class SubtitleGenerationError(MediaError):
    default_user_message = (
        "Altyazı oluşturma sırasında bir sorun oluştu. "
        "Lütfen işlemi tekrar deneyin."
    )
    default_error_code = "subtitle_generation_failed"


class VideoRenderError(MediaError):
    default_user_message = (
        "Video oluşturma sırasında bir sorun oluştu. "
        "Lütfen işlemi tekrar deneyin."
    )
    default_error_code = "video_render_failed"


class FFmpegExecutionError(VideoRenderError):
    default_user_message = (
        "Video oluşturulamadı. Ses/video birleştirme aşamasında teknik "
        "bir sorun oluştu."
    )
    default_error_code = "ffmpeg_execution_failed"


class FFprobeExecutionError(VideoRenderError):
    default_user_message = (
        "Video oluşturulamadı. Medya dosyasının süresi okunamadı."
    )
    default_error_code = "ffprobe_execution_failed"