from apps.content.models import Content


def create_content(**kwargs):
    defaults = {
        "title": "Test Content",
        "topic": "Daily English Conversation",
        "language": "en",
    }

    defaults.update(kwargs)

    return Content.objects.create(**defaults)