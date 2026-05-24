from django.db import migrations


def backfill_learning_data(apps, schema_editor):
    Content = apps.get_model("content", "Content")
    ContentLearningData = apps.get_model("learning", "ContentLearningData")

    for content in Content.objects.all().iterator():
        vocabulary = getattr(content, "vocabulary", None) or []
        grammar_notes = getattr(content, "grammar_notes", None) or []
        useful_expressions = getattr(content, "useful_expressions", None) or []

        ContentLearningData.objects.update_or_create(
            content_id=content.id,
            defaults={
                "vocabulary": vocabulary,
                "grammar_notes": grammar_notes,
                "useful_expressions": useful_expressions,
            },
        )


def reverse_backfill_learning_data(apps, schema_editor):
    ContentLearningData = apps.get_model("learning", "ContentLearningData")
    ContentLearningData.objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ("learning", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(
            backfill_learning_data,
            reverse_backfill_learning_data,
        ),
    ]