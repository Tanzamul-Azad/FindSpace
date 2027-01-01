import json
from datetime import timedelta
from io import StringIO
from unittest.mock import patch

import pytest
from django.contrib.sessions.models import Session
from django.core.management import call_command
from django.core.management.base import CommandError
from django.utils import timezone

from common.models import IdempotencyRecord


@pytest.mark.django_db
def test_audit_allows_one_sweep_without_exposing_or_mutating_records() -> None:
    now = timezone.now()
    secret = "secret-session"
    Session.objects.create(
        session_key=secret, session_data="hidden", expire_date=now - timedelta(days=1)
    )
    row = IdempotencyRecord.objects.create(
        scope=secret, key="abc", method="PUT", path="/private", status=204
    )
    IdempotencyRecord.objects.filter(pk=row.pk).update(created_at=now - timedelta(hours=25))
    output = StringIO()
    with patch("django.utils.timezone.now", return_value=now):
        call_command("audit_retention", "--strict", stdout=output)
    report = json.loads(output.getvalue())
    assert report["due"]["sessions"] == report["due"]["replays"] == 1
    assert not any(report["overdue_24h"].values())
    assert secret not in output.getvalue()
    output = StringIO()
    with pytest.raises(CommandError, match="Retention backlog"):
        call_command("audit_retention", "--strict", stdout=output)
    assert json.loads(output.getvalue())["overdue_24h"]["sessions"] == 1
    assert Session.objects.filter(pk=secret).exists()
    assert IdempotencyRecord.objects.filter(pk=row.pk).exists()
