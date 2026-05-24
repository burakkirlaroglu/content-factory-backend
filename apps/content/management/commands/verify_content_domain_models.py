# apps/content/management/commands/verify_content_domain_models.py

from django.core.management.base import BaseCommand

from apps.content.models import Content


class Command(BaseCommand):
    help = "Verify that Content records with generated data have matching domain models."

    def handle(self, *args, **options):
        problems = []

        for content in Content.objects.all().order_by("id").iterator():
            self._verify_script(content, problems)
            self._verify_learning_data(content, problems)
            self._verify_media_asset(content, problems)
            self._verify_publication(content, problems)

        if not problems:
            self.stdout.write(
                self.style.SUCCESS(
                    "Content domain model verification passed. No problems found."
                )
            )
            return

        self.stdout.write(
            self.style.ERROR(
                f"Content domain model verification failed. Problems: {len(problems)}"
            )
        )

        for problem in problems:
            self.stdout.write(f"- {problem}")

        raise SystemExit(1)

    def _verify_script(self, content, problems):
        has_legacy_script_data = any(
            [
                getattr(content, "scene", None),
                getattr(content, "dialogue", None),
                getattr(content, "timeline", None),
                getattr(content, "manual_conversation_payload", None),
            ]
        )

        if not has_legacy_script_data:
            return

        script = getattr(content, "script", None)

        if script is None:
            problems.append(
                f"Content {content.id}: has legacy script data but no ContentScript."
            )

    def _verify_learning_data(self, content, problems):
        has_legacy_learning_data = any(
            [
                getattr(content, "vocabulary", None),
                getattr(content, "grammar_notes", None),
                getattr(content, "useful_expressions", None),
            ]
        )

        if not has_legacy_learning_data:
            return

        learning_data = getattr(content, "learning_data", None)

        if learning_data is None:
            problems.append(
                f"Content {content.id}: has legacy learning data but no ContentLearningData."
            )

    def _verify_media_asset(self, content, problems):
        has_legacy_media_data = any(
            [
                getattr(content, "audio_path", None),
                getattr(content, "subtitle_path", None),
                getattr(content, "video_path", None),
            ]
        )

        if not has_legacy_media_data:
            return

        media_asset = getattr(content, "media_asset", None)

        if media_asset is None:
            problems.append(
                f"Content {content.id}: has legacy media paths but no ContentMediaAsset."
            )

    def _verify_publication(self, content, problems):
        has_legacy_publication_data = any(
            [
                getattr(content, "youtube_title", None),
                getattr(content, "youtube_description", None),
                getattr(content, "youtube_tags", None),
                getattr(content, "youtube_video_id", None),
            ]
        )

        if not has_legacy_publication_data:
            return

        publication = getattr(content, "youtube_publication", None)

        if publication is None:
            problems.append(
                f"Content {content.id}: has legacy publication data but no ContentYouTubePublication."
            )