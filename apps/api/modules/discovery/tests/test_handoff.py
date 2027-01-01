"""Exercise the durable worker boundary with no live gateway."""

from datetime import timedelta
from typing import Any
from unittest.mock import patch

import pytest
from django.utils import timezone

from common import jobs
from common.models import PendingJob
from conftest import Api, MakeListing
from modules.discovery import renter
from modules.discovery.models import Alert, DiscoverableUnit
from modules.identity.models import Account
from modules.notifications import services as notifications

pytestmark = pytest.mark.django_db


def schedule(
    api: Api, make_listing: MakeListing, settings: Any, *, overlap: bool = False, two: bool = False
) -> Alert:
    account = api.sign_in()["user"]["id"]
    now = timezone.now()
    renter.set_alert(account, "type=seat&max=7000", True, False, "daily", now)
    if overlap:
        renter.set_alert(account, "max=9000", True, False, "daily", now)
    make_listing(public_id="first")
    if two:
        make_listing(public_id="second")
    settings.CELERY_TASK_ALWAYS_EAGER = False
    assert renter.send_due(timezone.now()) == 1 + int(overlap)
    job = PendingJob.objects.get()
    for private in ("01812345678", "max=", "East Rampura", "/listing/"):
        assert private not in str(job.arguments)
    return Alert.objects.get(query="type=seat&max=7000")


@pytest.mark.parametrize(
    "change",
    [
        "pause",
        "resume",
        "stop",
        "replace",
        "suspend",
        "phone",
        "channel",
        "rented",
        "consent",
        "evidence",
        "stale",
        "cost",
        "own",
    ],
)
def test_obsolete_job_is_consumed_without_contacting_gateway(
    api: Api, make_listing: MakeListing, settings: Any, change: str
) -> None:
    alert = schedule(api, make_listing, settings)
    now = timezone.now()
    if change in {"pause", "resume"}:
        renter.pause_alert(alert.account, alert.public_id, 7, 1, now)
        if change == "resume":
            renter.pause_alert(alert.account, alert.public_id, 0, 2, now)
    elif change == "stop":
        renter.stop_alert(alert.account, alert.public_id)
    elif change == "replace":
        renter.set_alert(alert.account, alert.query, True, False, "instant", now)
    elif change == "channel":
        Alert.objects.update(sms=False)
    elif change == "suspend":
        user = Account.objects.get(public_id=alert.account).user
        user.is_active = False
        user.save()
    elif change == "phone":
        Account.objects.filter(public_id=alert.account).update(phone="01912345678")
    elif change == "rented":
        DiscoverableUnit.objects.all().delete()
    elif change == "cost":
        DiscoverableUnit.objects.update(monthly_total=7001)
    elif change == "consent":
        DiscoverableUnit.objects.update(consent_until=now)
    elif change == "evidence":
        DiscoverableUnit.objects.update(evidence_until=now)
    elif change == "own":
        DiscoverableUnit.objects.update(lister=alert.account)
    else:
        DiscoverableUnit.objects.update(confirmed_at=now - timedelta(days=15))
    with patch.object(notifications, "deliver_sms") as sms:
        assert jobs.drain() == 1
        sms.assert_not_called()
    assert not PendingJob.objects.exists()


def test_surviving_match_gets_current_price_and_direct_link(
    api: Api, make_listing: MakeListing, settings: Any
) -> None:
    schedule(api, make_listing, settings, two=True)
    DiscoverableUnit.objects.filter(pk="second").delete()
    DiscoverableUnit.objects.update(monthly_total=6500)
    with patch.object(notifications, "deliver_sms") as sms:
        assert jobs.drain() == 1
        sms.assert_called_once()
        text = sms.call_args.args[1]
        assert "/listing/first" in text
        assert "6,500" in text
        assert "second" not in text


@pytest.mark.parametrize("pause", [True, False])
def test_overlapping_alerts_keep_one_valid_source(
    api: Api, make_listing: MakeListing, settings: Any, pause: bool
) -> None:
    alert = schedule(api, make_listing, settings, overlap=True)
    if pause:
        renter.pause_alert(alert.account, alert.public_id, 7, 1, timezone.now())
    else:
        DiscoverableUnit.objects.update(monthly_total=8000)
    with patch.object(notifications, "deliver_sms") as sms:
        assert jobs.drain() == 1
        sms.assert_called_once()


def test_retry_rechecks_pause(api: Api, make_listing: MakeListing, settings: Any) -> None:
    alert = schedule(api, make_listing, settings)
    with patch.object(notifications, "deliver_sms", side_effect=OSError) as sms:
        assert jobs.drain() == 0
        assert PendingJob.objects.get().attempts == 1
        renter.pause_alert(alert.account, alert.public_id, 7, 1, timezone.now())
        PendingJob.objects.update(due=timezone.now())
        assert jobs.drain() == 1
        sms.assert_called_once()
