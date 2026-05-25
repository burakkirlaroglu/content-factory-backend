# apps/devtools/tests/test_healthcheck_api.py

import pytest
from django.urls import reverse

from apps.devtools.views import HealthCheckAPIView


@pytest.mark.django_db
def test_healthcheck_returns_ok(api_client, monkeypatch):
    monkeypatch.setattr(
        HealthCheckAPIView,
        "_check_redis",
        staticmethod(lambda: (True, None)),
    )

    response = api_client.get(reverse("health-check"))

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "ok"
    assert data["app"] == "content-factory"
    assert data["checks"]["database"] == "ok"
    assert data["checks"]["redis"] == "ok"
    assert "errors" not in data


@pytest.mark.django_db
def test_healthcheck_returns_503_when_redis_fails(api_client, monkeypatch):
    monkeypatch.setattr(
        HealthCheckAPIView,
        "_check_redis",
        staticmethod(lambda: (False, "redis down")),
    )

    response = api_client.get(reverse("health-check"))

    assert response.status_code == 503

    data = response.json()

    assert data["status"] == "degraded"
    assert data["app"] == "content-factory"
    assert data["checks"]["database"] == "ok"
    assert data["checks"]["redis"] == "error"
    assert data["errors"]["redis"] == "redis down"


@pytest.mark.django_db
def test_healthcheck_returns_503_when_database_fails(api_client, monkeypatch):
    monkeypatch.setattr(
        HealthCheckAPIView,
        "_check_database",
        staticmethod(lambda: (False, "database down")),
    )
    monkeypatch.setattr(
        HealthCheckAPIView,
        "_check_redis",
        staticmethod(lambda: (True, None)),
    )

    response = api_client.get(reverse("health-check"))

    assert response.status_code == 503

    data = response.json()

    assert data["status"] == "degraded"
    assert data["app"] == "content-factory"
    assert data["checks"]["database"] == "error"
    assert data["checks"]["redis"] == "ok"
    assert data["errors"]["database"] == "database down"