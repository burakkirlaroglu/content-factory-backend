from django.db import migrations


def safe_list(value):
    if isinstance(value, list):
        return value

    return []


def safe_dict(value):
    if isinstance(value, dict):
        return value

    return {}


def source_type_for_content(content):
    if getattr(content, "pipeline_type", None) == "manual_conversation":
        return "manual"

    return "ai"


def backfill_content_scripts(apps, schema_editor):
    Content = apps.get_model("content", "Content")
    ContentScript = apps.get_model("scripts", "ContentScript")

    for content in Content.objects.all().iterator():
        scene = getattr(content, "scene", None)
        dialogue = getattr(content, "dialogue", None)
        timeline = getattr(content, "timeline", None)
        manual_payload = getattr(content, "manual_conversation_payload", None)

        if not scene and not dialogue and not timeline and not manual_payload:
            continue

        ContentScript.objects.update_or_create(
            content_id=content.id,
            defaults={
                "scene": scene,
                "dialogue": safe_list(dialogue),
                "timeline": safe_list(timeline),
                "manual_conversation_payload": safe_dict(manual_payload),
                "source_type": source_type_for_content(content),
            },
        )


def reverse_backfill_content_scripts(apps, schema_editor):
    ContentScript = apps.get_model("scripts", "ContentScript")
    ContentScript.objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ("scripts", "0002_contentscript"),
    ]

    operations = [
        migrations.RunPython(
            backfill_content_scripts,
            reverse_backfill_content_scripts,
        ),
    ]