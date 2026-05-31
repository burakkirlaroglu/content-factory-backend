import logging

from apps.notifications.services.telegram_notification_service import (
    TelegramNotificationService,
)

logger = logging.getLogger(__name__)


class ContentPipelineNotificationService:
    @classmethod
    def notify_video_rendered(cls, content) -> None:
        try:
            TelegramNotificationService.notify_video_rendered(
                content_id=content.id,
                title=content.title,
            )
        except Exception:
            logger.exception(
                "Video rendered Telegram notification failed.",
                extra={"content_id": getattr(content, "id", None)},
            )

    @classmethod
    def notify_pipeline_failed(
            cls,
            content,
            *,
            error_message: str | None = None,
    ) -> None:
        try:
            TelegramNotificationService.notify_pipeline_failed(
                content_id=content.id,
                title=content.title,
                error_message=error_message or getattr(content, "error_message", None),
            )
        except Exception:
            logger.exception(
                "Pipeline failed Telegram notification failed.",
                extra={"content_id": getattr(content, "id", None)},
            )

    @classmethod
    def notify_youtube_uploaded(
            cls,
            content,
            *,
            youtube_url: str | None = None,
    ) -> None:
        try:
            TelegramNotificationService.notify_youtube_uploaded(
                content_id=content.id,
                title=content.title,
                youtube_url=youtube_url,
            )
        except Exception:
            logger.exception(
                "YouTube uploaded Telegram notification failed.",
                extra={"content_id": getattr(content, "id", None)},
            )
