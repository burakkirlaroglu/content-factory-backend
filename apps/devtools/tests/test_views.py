import pytest
from unittest.mock import patch

from django.urls import reverse
from rest_framework.test import APIClient


@pytest.fixture
def api_client():
    return APIClient()


@pytest.mark.django_db
def test_devtools_infra_endpoint_returns_service_data(api_client):
    mocked_data = {
        "postgresql": {
            "status": "ok",
            "database": "content_factory",
            "table_count": 21,
            "active_connections": 2,
            "has_pending_migrations": False,
            "pending_migration_count": 0,
        },
        "redis": {
            "status": "ok",
            "redis_version": "7.2.0",
            "role": "master",
            "used_memory_human": "1.82M",
            "used_memory_peak_human": "2.10M",
            "connected_clients": 3,
            "uptime_in_seconds": 100,
            "total_commands_processed": 50,
            "instantaneous_ops_per_sec": 1,
            "expired_keys": 0,
            "evicted_keys": 0,
            "key_count": 8,
        },
        "celery": {
            "status": "ok",
            "workers": ["celery@test-worker"],
            "worker_count": 1,
            "active_tasks": 0,
            "reserved_tasks": 0,
            "scheduled_tasks": 0,
            "registered_task_count": 2,
            "registered_tasks": [
                "apps.content.tasks.run_content_pipeline",
                "apps.content.tasks.apply_manual_conversation",
            ],
            "active_task_details": [],
            "worker_stats": {},
            "active_queues": [],
        },
        "queues": [
            {
                "name": "celery",
                "pending_tasks": 0,
            }
        ],
    }

    with patch(
        "apps.devtools.views.InfraStatusService.get_status",
        return_value=mocked_data,
    ) as mock_get_status:
        response = api_client.get(reverse("devtools-infra"))

    assert response.status_code == 200
    assert response.data == mocked_data

    mock_get_status.assert_called_once_with()


@pytest.mark.django_db
def test_devtools_infra_endpoint_returns_error_payload_from_service(api_client):
    mocked_data = {
        "postgresql": {
            "status": "error",
            "error": "database connection failed",
        },
        "redis": {
            "status": "ok",
        },
        "celery": {
            "status": "warning",
            "workers": [],
        },
        "queues": [],
    }

    with patch(
        "apps.devtools.views.InfraStatusService.get_status",
        return_value=mocked_data,
    ):
        response = api_client.get(reverse("devtools-infra"))

    assert response.status_code == 200
    assert response.data["postgresql"]["status"] == "error"
    assert response.data["postgresql"]["error"] == "database connection failed"
    assert response.data["celery"]["status"] == "warning"