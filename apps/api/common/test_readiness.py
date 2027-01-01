from datetime import timedelta
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from django.core.cache import cache
from django.db import OperationalError, connection
from django.test import Client
from django.utils import timezone
from redis.exceptions import ConnectionError as RedisConnectionError

from common import jobs
from common.models import PendingJob


@pytest.mark.django_db
def test_remote_heartbeat(client: Client, settings: Any) -> None:
    settings.MEDIA_ROOT = Path.cwd()
    settings.BACKUP_MARKER = "latest"
    with patch.object(Path, "read_text", side_effect=FileNotFoundError):
        assert client.get("/v1/ready").status_code == 503
    now = int(timezone.now().timestamp())
    with patch.object(Path, "read_text", return_value=str(now - 901)):
        assert client.get("/v1/ready").status_code == 503
    with patch.object(Path, "read_text", return_value=str(now)):
        assert client.get("/v1/ready").status_code == 200


@pytest.mark.django_db
@pytest.mark.parametrize("value", [None, "nan", "inf", "junk", [], 0, 10**40])
def test_bad_worker_heartbeat_is_redacted(client: Client, settings: Any, value: Any) -> None:
    settings.CELERY_TASK_ALWAYS_EAGER = False
    settings.MEDIA_ROOT = Path.cwd()
    with patch.object(cache, "get", return_value=value):
        reply = client.get("/v1/ready")
    assert reply.status_code == 503
    assert not reply.content
    assert "no-store" in reply["Cache-Control"]


@pytest.mark.django_db
def test_worker_heartbeat_and_cache_outage(client: Client, settings: Any) -> None:
    settings.MEDIA_ROOT = Path.cwd()
    settings.CELERY_TASK_ALWAYS_EAGER = False
    with patch.object(cache, "get", side_effect=RedisConnectionError("private service name")):
        reply = client.get("/v1/ready")
    assert reply.status_code == 503
    assert not reply.content
    now = timezone.now().timestamp()
    for stamp, expected in [(now, 200), (now - 61, 503), (now + 30, 503)]:
        with patch.object(cache, "get", return_value=stamp):
            assert client.get("/v1/ready").status_code == expected


@pytest.mark.django_db
def test_health_redacts_database_unavailability(client: Client) -> None:
    with patch.object(connection, "cursor", side_effect=OperationalError("internal host")):
        reply = client.get("/v1/health")
    assert reply.status_code == 503
    assert not reply.content
    assert "no-store" in reply["Cache-Control"]
    assert client.get("/v1/health").json() == {"status": "ok"}


@pytest.mark.django_db
def test_drain_heartbeat_needs_a_successful_database_poll() -> None:
    with patch.object(cache, "set") as heartbeat:
        with (
            patch.object(PendingJob.objects, "select_for_update", side_effect=OperationalError),
            pytest.raises(OperationalError),
        ):
            jobs.drain()
        heartbeat.assert_not_called()
        assert jobs.drain() == 0
        heartbeat.assert_called_once()


@pytest.mark.django_db
def test_delivery_backlog_blocks_readiness(client: Client, settings: Any) -> None:
    settings.MEDIA_ROOT = Path.cwd()
    PendingJob.objects.create(task="test", due=timezone.now(), arguments=[])
    assert client.get("/v1/ready").status_code == 200
    PendingJob.objects.update(created_at=timezone.now() - timedelta(minutes=11))
    assert client.get("/v1/ready").status_code == 503


@pytest.mark.django_db
def test_live_requires_marker_even_when_sign_in_works(client: Client, settings: Any) -> None:
    settings.MEDIA_ROOT = Path.cwd()
    settings.SITE_STAGE = "live"
    settings.BACKUP_MARKER = ""
    with patch("modules.identity.services.sign_in_methods", return_value=["email"]):
        response = client.get("/v1/ready")
    assert response.status_code == 503
    assert not response.content
