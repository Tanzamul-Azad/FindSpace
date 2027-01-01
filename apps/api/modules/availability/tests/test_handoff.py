"""The durable queue never needs a working vacancy link or the owner's email."""

from datetime import timedelta
from typing import Any
from unittest.mock import patch

import pytest
from django.utils import timezone

from common import jobs
from common.models import PendingJob
from conftest import MakeListing, person
from modules.availability import services
from modules.identity.models import Account
from modules.inventory.models import Availability, Listing
from modules.notifications import services as notifications

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    "change", ["none", "version", "rented", "old", "suspended", "address", "removed"]
)
def test_queued_reminder_is_bound_to_destination_and_live_revision(
    make_listing: MakeListing, settings: Any, change: str
) -> None:
    email = "mina@example.com"
    owner = person("u-mina", "Mina", email=email, intent="list", language="en")
    listing = make_listing(lister=owner, confirmed_at=timezone.now() - timedelta(days=8))
    settings.CELERY_TASK_ALWAYS_EAGER = False
    with patch.object(services, "_token", wraps=services._token) as token:
        assert services.send_due(timezone.now()) == 1
        token.assert_not_called()
        job = PendingJob.objects.get()
        assert email not in str(job.arguments)
        assert "/confirm" not in str(job.arguments)
        row = Listing.objects.filter(pk=listing.pk)
        if change == "version":
            row.update(version=listing.version + 1)
        elif change == "old":
            row.update(confirmed_at=timezone.now() - timedelta(days=14))
        elif change == "rented":
            row.update(availability=Availability.RENTED)
        elif change == "removed":
            row.delete()
        elif change in {"suspended", "address"}:
            user = Account.objects.get(public_id=owner).user
            if change == "suspended":
                user.is_active = False
            else:
                user.email = "someone-else@example.com"
            user.save()
        with patch.object(notifications, "deliver_email") as send:
            assert jobs.drain() == 1
            if change == "none":
                token.assert_called_once()
                send.assert_called_once()
                assert send.call_args.args[0] == email
                assert "/confirm#" in send.call_args.args[2]
            else:
                token.assert_not_called()
                send.assert_not_called()
        assert not PendingJob.objects.exists()
