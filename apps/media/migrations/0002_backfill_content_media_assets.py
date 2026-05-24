from django.db import migrations


def backfill_media_assets(apps, schema_editor):
    Content = apps.get_model("content", "Content")
    ContentMediaAsset = apps.get_model("media", "ContentMediaAsset")

    for content in Content.objects.all().iterator():
        audio_path = getattr(content, "audio_path", None)
        subtitle_path = getattr(content, "subtitle_path", None)
        video_path = getattr(content, "video_path", None)

        if not audio_path and not subtitle_path and not video_path:
            continue

        ContentMediaAsset.objects.update_or_create(
            content_id=content.id,
            defaults={
                "audio_path": audio_path,
                "subtitle_path": subtitle_path,
                "video_path": video_path,
            },
        )


def reverse_backfill_media_assets(apps, schema_editor):
    ContentMediaAsset = apps.get_model("media", "ContentMediaAsset")
    ContentMediaAsset.objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ("media", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(
            backfill_media_assets,
            reverse_backfill_media_assets,
        ),
    ]