import logging
from dataclasses import dataclass

import requests
from django.conf import settings

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class TelegramNotificationResult:
    sent: bool
    skipped: bool = False
    error_message: str | None = None


class TelegramNotificationService:
    @classmethod
    def is_enabled(cls) -> bool:
        return bool(
            getattr(settings, "TELEGRAM_NOTIFICATIONS_ENABLED", False)
            and getattr(settings, "TELEGRAM_BOT_TOKEN", "")
            and getattr(settings, "TELEGRAM_CHAT_ID", "")
        )

    @classmethod
    def send_message(cls, text: str) -> TelegramNotificationResult:
        if not cls.is_enabled():
            logger.info("Telegram notification skipped because it is disabled.")
            return TelegramNotificationResult(sent=False, skipped=True)

        token = settings.TELEGRAM_BOT_TOKEN
        chat_id = settings.TELEGRAM_CHAT_ID

        url = f"https://api.telegram.org/bot{token}/sendMessage"

        payload = {
            "chat_id": chat_id,
            "text": text,
            "disable_web_page_preview": True,
        }

        try:
            response = requests.post(url, json=payload, timeout=10)
            response.raise_for_status()
        except requests.RequestException as exc:
            logger.exception("Telegram notification failed.")
            return TelegramNotificationResult(
                sent=False,
                error_message=str(exc),
            )

        return TelegramNotificationResult(sent=True)

    @classmethod
    def notify_video_rendered(
        cls,
        *,
        content_id: int,
        title: str,
    ) -> TelegramNotificationResult:
        return cls.send_message(
            "\n".join(
                [
                    "✅ Video rendered",
                    f"Content ID: {content_id}",
                    f"Title: {title}",
                ]
            )
        )

    @classmethod
    def notify_pipeline_failed(
        cls,
        *,
        content_id: int,
        title: str,
        error_message: str | None = None,
    ) -> TelegramNotificationResult:
        lines = [
            "❌ Pipeline failed",
            f"Content ID: {content_id}",
            f"Title: {title}",
        ]

        if error_message:
            lines.append(f"Error: {error_message[:500]}")

        return cls.send_message("\n".join(lines))

    @classmethod
    def notify_youtube_uploaded(
        cls,
        *,
        content_id: int,
        title: str,
        youtube_url: str | None = None,
    ) -> TelegramNotificationResult:
        lines = [
            "🚀 YouTube upload completed",
            f"Content ID: {content_id}",
            f"Title: {title}",
        ]

        if youtube_url:
            lines.append(f"URL: {youtube_url}")

        return cls.send_message("\n".join(lines))