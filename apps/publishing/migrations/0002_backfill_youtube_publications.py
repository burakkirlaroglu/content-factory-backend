from django.db import migrations


def safe_tags(value):
    if isinstance(value, list):
        return value

    if isinstance(value, str):
        return [
            item.strip()
            for item in value.split(",")
            if item.strip()
        ]

    return []


def initial_status(content):
    if getattr(content, "youtube_video_id", None):
        return "uploaded"

    if getattr(content, "youtube_title", None) or getattr(content, "youtube_description", None):
        return "metadata_generated"

    return "draft"


def youtube_url(video_id):
    if not video_id:
        return None

    return f"https://www.youtube.com/watch?v={video_id}"


def backfill_youtube_publications(apps, schema_editor):
    Content = apps.get_model("content", "Content")
    ContentYouTubePublication = apps.get_model(
        "publishing",
        "ContentYouTubePublication",
    )

    for content in Content.objects.all().iterator():
        title = getattr(content, "youtube_title", None)
        description = getattr(content, "youtube_description", None)
        tags = getattr(content, "youtube_tags", None)
        video_id = getattr(content, "youtube_video_id", None)

        if not title and not description and not tags and not video_id:
            continue

        ContentYouTubePublication.objects.update_or_create(
            content_id=content.id,
            defaults={
                "title": title,
                "description": description,
                "tags": safe_tags(tags),
                "video_id": video_id,
                "url": youtube_url(video_id),
                "status": initial_status(content),
            },
        )


def reverse_backfill_youtube_publications(apps, schema_editor):
    ContentYouTubePublication = apps.get_model(
        "publishing",
        "ContentYouTubePublication",
    )
    ContentYouTubePublication.objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ("publishing", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(
            backfill_youtube_publications,
            reverse_backfill_youtube_publications,
        ),
    ]