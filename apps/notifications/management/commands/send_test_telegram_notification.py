from django.core.management.base import BaseCommand, CommandError

from apps.notifications.services.telegram_notification_service import (
    TelegramNotificationService,
)


class Command(BaseCommand):
    help = "Send a test Telegram notification."

    def handle(self, *args, **options):
        result = TelegramNotificationService.send_message(
            "✅ Content Factory Telegram notification test."
        )

        if result.skipped:
            self.stdout.write(
                self.style.WARNING(
                    "Telegram notification skipped. Check TELEGRAM_NOTIFICATIONS_ENABLED, TELEGRAM_BOT_TOKEN, and TELEGRAM_CHAT_ID."
                )
            )
            return

        if not result.sent:
            raise CommandError(
                result.error_message or "Telegram notification failed."
            )

        self.stdout.write(
            self.style.SUCCESS("Telegram notification sent successfully.")
        )