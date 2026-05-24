# apps/content/management/commands/backfill_content_domain_models.py

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.content.models import Content
from apps.learning.models import ContentLearningData
from apps.media.models import ContentMediaAsset
from apps.publishing.models import ContentYouTubePublication
from apps.scripts.models import ContentScript


class BackfillStats:
    def __init__(self):
        self.contents_seen = 0

        self.scripts_created = 0
        self.scripts_updated = 0

        self.learning_created = 0
        self.learning_updated = 0

        self.media_created = 0
        self.media_updated = 0

        self.publications_created = 0
        self.publications_updated = 0

    def as_lines(self):
        return [
            f"Contents seen: {self.contents_seen}",
            f"Scripts created: {self.scripts_created}",
            f"Scripts updated: {self.scripts_updated}",
            f"Learning data created: {self.learning_created}",
            f"Learning data updated: {self.learning_updated}",
            f"Media assets created: {self.media_created}",
            f"Media assets updated: {self.media_updated}",
            f"YouTube publications created: {self.publications_created}",
            f"YouTube publications updated: {self.publications_updated}",
        ]


class Command(BaseCommand):
    help = (
        "Backfill canonical domain models from legacy Content artifact fields. "
        "Does not overwrite existing canonical data unless the canonical field is empty."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Show what would be changed without writing to the database.",
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        stats = BackfillStats()

        queryset = Content.objects.all().order_by("id")

        self.stdout.write(
            self.style.WARNING(
                "Running content domain model backfill"
                + (" in dry-run mode..." if dry_run else "...")
            )
        )

        if dry_run:
            self._run_backfill(queryset=queryset, stats=stats, dry_run=True)
        else:
            with transaction.atomic():
                self._run_backfill(queryset=queryset, stats=stats, dry_run=False)

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS("Backfill summary:"))

        for line in stats.as_lines():
            self.stdout.write(f"- {line}")

        if dry_run:
            self.stdout.write("")
            self.stdout.write(
                self.style.WARNING(
                    "Dry-run completed. No database changes were written."
                )
            )

    def _run_backfill(self, *, queryset, stats: BackfillStats, dry_run: bool):
        for content in queryset.iterator():
            stats.contents_seen += 1

            self._backfill_script(
                content=content,
                stats=stats,
                dry_run=dry_run,
            )
            self._backfill_learning_data(
                content=content,
                stats=stats,
                dry_run=dry_run,
            )
            self._backfill_media_asset(
                content=content,
                stats=stats,
                dry_run=dry_run,
            )
            self._backfill_publication(
                content=content,
                stats=stats,
                dry_run=dry_run,
            )

    def _backfill_script(self, *, content: Content, stats: BackfillStats, dry_run: bool):
        legacy_scene = getattr(content, "scene", None)
        legacy_dialogue = getattr(content, "dialogue", None)
        legacy_timeline = getattr(content, "timeline", None)
        legacy_manual_payload = getattr(content, "manual_conversation_payload", None)

        has_legacy_data = any(
            [
                legacy_scene,
                legacy_dialogue,
                legacy_timeline,
                legacy_manual_payload,
            ]
        )

        if not has_legacy_data:
            return

        script = getattr(content, "script", None)

        if script is None:
            stats.scripts_created += 1

            if dry_run:
                return

            ContentScript.objects.create(
                content=content,
                scene=legacy_scene or "",
                dialogue=self._safe_list(legacy_dialogue),
                timeline=self._safe_list(legacy_timeline),
                manual_conversation_payload=legacy_manual_payload or {},
            )
            return

        update_fields = []

        if not script.scene and legacy_scene:
            script.scene = legacy_scene
            update_fields.append("scene")

        if not script.dialogue and legacy_dialogue:
            script.dialogue = self._safe_list(legacy_dialogue)
            update_fields.append("dialogue")

        if not script.timeline and legacy_timeline:
            script.timeline = self._safe_list(legacy_timeline)
            update_fields.append("timeline")

        if not script.manual_conversation_payload and legacy_manual_payload:
            script.manual_conversation_payload = legacy_manual_payload
            update_fields.append("manual_conversation_payload")

        if update_fields:
            stats.scripts_updated += 1

            if dry_run:
                return

            update_fields.append("updated_at")
            script.save(update_fields=update_fields)

    def _backfill_learning_data(
        self,
        *,
        content: Content,
        stats: BackfillStats,
        dry_run: bool,
    ):
        legacy_vocabulary = getattr(content, "vocabulary", None)
        legacy_grammar_notes = getattr(content, "grammar_notes", None)
        legacy_useful_expressions = getattr(content, "useful_expressions", None)

        has_legacy_data = any(
            [
                legacy_vocabulary,
                legacy_grammar_notes,
                legacy_useful_expressions,
            ]
        )

        if not has_legacy_data:
            return

        learning_data = getattr(content, "learning_data", None)

        if learning_data is None:
            stats.learning_created += 1

            if dry_run:
                return

            ContentLearningData.objects.create(
                content=content,
                vocabulary=self._safe_list(legacy_vocabulary),
                grammar_notes=self._safe_list(legacy_grammar_notes),
                useful_expressions=self._safe_list(legacy_useful_expressions),
            )
            return

        update_fields = []

        if not learning_data.vocabulary and legacy_vocabulary:
            learning_data.vocabulary = self._safe_list(legacy_vocabulary)
            update_fields.append("vocabulary")

        if not learning_data.grammar_notes and legacy_grammar_notes:
            learning_data.grammar_notes = self._safe_list(legacy_grammar_notes)
            update_fields.append("grammar_notes")

        if not learning_data.useful_expressions and legacy_useful_expressions:
            learning_data.useful_expressions = self._safe_list(legacy_useful_expressions)
            update_fields.append("useful_expressions")

        if update_fields:
            stats.learning_updated += 1

            if dry_run:
                return

            update_fields.append("updated_at")
            learning_data.save(update_fields=update_fields)

    def _backfill_media_asset(
        self,
        *,
        content: Content,
        stats: BackfillStats,
        dry_run: bool,
    ):
        legacy_audio_path = getattr(content, "audio_path", None)
        legacy_subtitle_path = getattr(content, "subtitle_path", None)
        legacy_video_path = getattr(content, "video_path", None)

        has_legacy_data = any(
            [
                legacy_audio_path,
                legacy_subtitle_path,
                legacy_video_path,
            ]
        )

        if not has_legacy_data:
            return

        media_asset = getattr(content, "media_asset", None)

        if media_asset is None:
            stats.media_created += 1

            if dry_run:
                return

            ContentMediaAsset.objects.create(
                content=content,
                audio_path=legacy_audio_path or "",
                subtitle_path=legacy_subtitle_path or "",
                video_path=legacy_video_path or "",
            )
            return

        update_fields = []

        if not media_asset.audio_path and legacy_audio_path:
            media_asset.audio_path = legacy_audio_path
            update_fields.append("audio_path")

        if not media_asset.subtitle_path and legacy_subtitle_path:
            media_asset.subtitle_path = legacy_subtitle_path
            update_fields.append("subtitle_path")

        if not media_asset.video_path and legacy_video_path:
            media_asset.video_path = legacy_video_path
            update_fields.append("video_path")

        if update_fields:
            stats.media_updated += 1

            if dry_run:
                return

            update_fields.append("updated_at")
            media_asset.save(update_fields=update_fields)

    def _backfill_publication(
        self,
        *,
        content: Content,
        stats: BackfillStats,
        dry_run: bool,
    ):
        legacy_title = getattr(content, "youtube_title", None)
        legacy_description = getattr(content, "youtube_description", None)
        legacy_tags = getattr(content, "youtube_tags", None)
        legacy_video_id = getattr(content, "youtube_video_id", None)

        has_legacy_data = any(
            [
                legacy_title,
                legacy_description,
                legacy_tags,
                legacy_video_id,
            ]
        )

        if not has_legacy_data:
            return

        publication = getattr(content, "youtube_publication", None)

        if publication is None:
            stats.publications_created += 1

            if dry_run:
                return

            ContentYouTubePublication.objects.create(
                content=content,
                title=legacy_title or "",
                description=legacy_description or "",
                tags=self._safe_list(legacy_tags),
                video_id=legacy_video_id or "",
                status="uploaded" if legacy_video_id else "draft",
            )
            return

        update_fields = []

        if not publication.title and legacy_title:
            publication.title = legacy_title
            update_fields.append("title")

        if not publication.description and legacy_description:
            publication.description = legacy_description
            update_fields.append("description")

        if not publication.tags and legacy_tags:
            publication.tags = self._safe_list(legacy_tags)
            update_fields.append("tags")

        if not publication.video_id and legacy_video_id:
            publication.video_id = legacy_video_id
            publication.status = "uploaded"
            update_fields.extend(["video_id", "status"])

        if update_fields:
            stats.publications_updated += 1

            if dry_run:
                return

            update_fields.append("updated_at")
            publication.save(update_fields=update_fields)

    @staticmethod
    def _safe_list(value):
        if value is None:
            return []

        if isinstance(value, list):
            return value

        return []