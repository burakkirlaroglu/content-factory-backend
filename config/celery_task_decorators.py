# config/celery_task_decorators.py

from celery import shared_task

from config.celery_queues import CeleryQueue


def default_task(**options):
    options.setdefault("queue", CeleryQueue.DEFAULT)
    return shared_task(**options)


def llm_task(**options):
    options.setdefault("queue", CeleryQueue.LLM)
    return shared_task(**options)


def audio_task(**options):
    options.setdefault("queue", CeleryQueue.AUDIO)
    return shared_task(**options)


def video_task(**options):
    options.setdefault("queue", CeleryQueue.VIDEO)
    return shared_task(**options)