from datetime import timedelta
from email.message import Message
from smtplib import SMTPRecipientsRefused
from typing import Any
from unittest.mock import MagicMock, Mock
from urllib.error import HTTPError

import pytest
from django.core.mail import EmailMessage
from django.utils import timezone

from common import jobs
from common.models import PendingJob
from modules.notifications import services, tasks
from modules.notifications.models import Delivery

pytestmark = pytest.mark.django_db
ADDRESS = "reader@example.invalid"


def test_alerts_share_only_pending_identical_work(settings: Any, mailoutbox: list[Any]) -> None:
    settings.CELERY_TASK_ALWAYS_EAGER = False
    for body in ("same", "same", "different"):
        services.send_email(ADDRESS, "Match", body, "new_matches")
    assert jobs.drain() == 2
    services.send_email(ADDRESS, "Match", "same", "new_matches")
    assert jobs.drain() == 1
    assert len(mailoutbox) == 3
    assert len({message.extra_headers["Message-ID"] for message in mailoutbox}) == 3


def test_retry_keeps_message_id_and_redelivery_is_a_noop(
    settings: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings.CELERY_TASK_ALWAYS_EAGER = False
    services.send_email(ADDRESS, "Hi", "private body", "reply")
    job = PendingJob.objects.get()
    identifiers: list[str] = []

    def send(mail: Any) -> int:
        identifiers.append(mail.extra_headers["Message-ID"])
        if len(identifiers) == 1:
            raise SMTPRecipientsRefused({ADDRESS: (451, b"temporary")})
        return 1

    monkeypatch.setattr(EmailMessage, "send", send)
    assert jobs.drain() == 0
    assert PendingJob.objects.get().due > timezone.now()
    assert not Delivery.objects.exists()
    PendingJob.objects.update(due=timezone.now())
    assert jobs.drain() == 1
    tasks.deliver_email.apply(args=job.arguments, task_id=str(job.pk), throw=True)
    assert len(identifiers) == 2
    assert identifiers[0] == identifiers[1]
    assert Delivery.objects.get().job_id == job.pk


def test_rejections_and_expiry_leave_no_retry_payload(
    settings: Any, monkeypatch: pytest.MonkeyPatch, caplog: Any
) -> None:
    settings.CELERY_TASK_ALWAYS_EAGER = False
    services.send_email(ADDRESS, "Hello", "private text", "expired")
    PendingJob.objects.update(created_at=timezone.now() - timedelta(days=2))
    services.send_email(ADDRESS, "Hello", "private text", "bounced")
    send = Mock(side_effect=SMTPRecipientsRefused({ADDRESS: (550, b"unknown")}))
    monkeypatch.setattr(EmailMessage, "send", send)
    assert jobs.drain() == 0
    send.assert_called_once()
    assert not PendingJob.objects.exists()
    assert not Delivery.objects.exists()
    assert ADDRESS not in caplog.text
    assert "private text" not in caplog.text


def test_no_code_in_queue_even_with_reply_address(
    settings: Any, monkeypatch: pytest.MonkeyPatch, django_capture_on_commit_callbacks: Any
) -> None:
    settings.CELERY_TASK_ALWAYS_EAGER = False
    enqueue = Mock()
    monkeypatch.setattr(tasks.deliver_email, "apply_async", enqueue)
    with django_capture_on_commit_callbacks(execute=True):
        services.send_email(ADDRESS, "Code", "123456", "sign_in_code", reply_to=ADDRESS)
        assert not PendingJob.objects.exists()
        enqueue.assert_not_called()
    assert enqueue.call_args.kwargs["argsrepr"] == "(redacted)"
    assert enqueue.call_args.kwargs["expires"] == settings.AUTH_CODE_TTL


@pytest.mark.parametrize("status", [422, 429, 503])
def test_gateway_retries_preserve_key(
    status: int, settings: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings.SMS_BACKEND = "https"
    settings.SMS_URL = "https://example.invalid/sms"
    settings.SMS_TOKEN = "synthetic-test"
    settings.SMS_SEND_ENABLED = True
    settings.CELERY_TASK_ALWAYS_EAGER = False
    opener = Mock()
    response = MagicMock()
    response.__enter__.return_value.status = 202
    opener.open.side_effect = [
        HTTPError(settings.SMS_URL, status, "error", Message(), None),
        response,
    ]
    monkeypatch.setattr(services, "build_opener", lambda _: opener)
    services.send_sms("01700000000", "text", "new_matches")
    job = PendingJob.objects.get()
    assert jobs.drain() == 0
    if status == 422:
        assert not PendingJob.objects.exists()
        return
    PendingJob.objects.update(due=timezone.now())
    assert jobs.drain() == 1
    tasks.deliver_sms.apply(args=job.arguments, task_id=str(job.pk), throw=True)
    assert [call.args[0].get_header("Idempotency-key") for call in opener.open.call_args_list] == [
        str(job.pk)
    ] * 2
    assert Delivery.objects.get().to_masked != job.arguments[0]
