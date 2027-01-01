"""Exercise the actual transaction outbox, including retries after grant changes."""

from datetime import timedelta
from typing import Any
from unittest.mock import patch

import pytest
from django.utils import timezone

from common import jobs
from common.models import PendingJob
from conftest import person
from modules.identity import services as identity
from modules.notifications import services as notifications
from modules.notifications import tasks
from modules.notifications.models import Delivery

from . import services
from .models import Grant

pytestmark = pytest.mark.django_db
PHONE = "01712345678"


@pytest.fixture
def invitation(settings: Any) -> Grant:
    settings.CELERY_TASK_ALWAYS_EAGER = False
    person("u-agent", "Rina", phone="01812345678")
    services.invite("l-first", "u-agent", PHONE, "block", 9000, 2, timezone.now())
    grant = Grant.objects.get()
    assert PendingJob.objects.get().arguments == [PHONE, str(grant.pk), grant.version]
    return grant


def test_only_the_current_request_is_delivered(invitation: Grant) -> None:
    services.invite(invitation.listing, invitation.agent, PHONE, "block", 8000, 2, timezone.now())
    grant = Grant.objects.get(closed_at=None)
    current = PendingJob.objects.get(arguments__1=str(grant.pk))
    with patch(
        "modules.notifications.services.deliver_sms", wraps=notifications.deliver_sms
    ) as send:
        assert jobs.drain() == 2
        send.assert_called_once()
        to, body, template = send.call_args.args
        assert to == PHONE
        assert template == "owner_request"
        assert grant.listing in body
        assert timezone.localtime(grant.expires_at).strftime("%d-%m-%Y %H:%M") in body
    tasks.deliver_owner_request.apply(args=current.arguments, task_id=str(current.pk), throw=True)
    assert Delivery.objects.get().job_id == current.pk
    assert not PendingJob.objects.exists()


@pytest.mark.parametrize("reason", ["expired", "accepted", "revised", "suspended", "rerouted"])
def test_state_is_rechecked_at_handoff(invitation: Grant, reason: str) -> None:
    if reason == "expired":
        Grant.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
    elif reason == "accepted":
        Grant.objects.update(accepted_at=timezone.now())
    elif reason == "revised":
        Grant.objects.update(version=2)
    elif reason == "suspended":
        identity.set_suspended(invitation.agent, True, "staff", timezone.now())
    else:
        PendingJob.objects.update(arguments=["01612345678", str(invitation.pk), 1])
    assert jobs.drain() >= 1
    assert not Delivery.objects.filter(template="owner_request").exists()


def test_withdrawal_between_retries_cancels_the_delivery(invitation: Grant) -> None:
    with patch("modules.notifications.services.deliver_sms", side_effect=OSError) as send:
        assert jobs.drain() == 0
        assert PendingJob.objects.get().attempts == 1
        services.close(invitation.listing)
        PendingJob.objects.update(due=timezone.now())
        assert jobs.drain() == 1
        send.assert_called_once()
    assert not Delivery.objects.exists()


def test_erasure_clears_destination_and_legacy_jobs_fail_closed(invitation: Grant) -> None:
    jobs.discard_messages([PHONE])
    assert not PendingJob.objects.exists()
    tasks.deliver_sms(PHONE, "old text", "owner_request")
    assert not Delivery.objects.exists()
