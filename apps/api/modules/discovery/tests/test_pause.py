from datetime import timedelta
from unittest.mock import patch

import pytest
from django.utils import timezone

from conftest import Api, MakeListing
from modules.discovery import renter, services
from modules.discovery.models import Alert
from modules.inventory import services as inventory
from modules.inventory.models import Availability, Listing

pytestmark = pytest.mark.django_db(transaction=True)
ALERT = {"query": "type=seat", "channels": {"sms": True, "email": False}, "frequency": "instant"}


def create(api: Api, frequency: str = "instant") -> str:
    api.sign_in()
    saved = api.call("POST", "/v1/me/alerts", {**ALERT, "frequency": frequency}).json()
    assert saved["version"] == 1
    assert saved["pausedUntil"] is None
    return f"/v1/me/alerts/{saved['id']}"


@pytest.mark.parametrize("frequency", ["instant", "daily"])
def test_no_delivery_until_resume_and_only_open_matches_catch_up(
    api: Api, make_listing: MakeListing, frequency: str
) -> None:
    path = create(api, frequency)
    paused = api.call("PUT", path, {"days": 7, "expectedVersion": 1})
    assert paused.status_code == 200
    assert paused.json()["version"] == 2
    make_listing(public_id="still-open", category="seat")
    closed = make_listing(public_id="closed", category="seat")
    Listing.objects.filter(pk=closed.pk).update(availability=Availability.RENTED)
    inventory.listing_changed("closed")
    assert renter.tell_waiting("still-open", timezone.now()) == 0
    assert renter.send_due(timezone.now()) == 0
    assert api.get("/v1/me/alerts").json()["alerts"][0]["newPlaces"] == []
    resumed = api.call("PUT", path, {"days": 0, "expectedVersion": 2})
    assert resumed.json() == {"pausedUntil": None, "version": 3}
    assert renter.send_due(timezone.now()) == 1
    assert renter.send_due(timezone.now()) == 0
    assert api.get("/v1/me/alerts").json()["alerts"][0]["newPlaces"] == ["still-open"]


def test_delivery_state_survives_edits_and_expires_at_boundary(
    api: Api, make_listing: MakeListing
) -> None:
    path = create(api)
    current = api.call("PUT", path, {"days": 30, "expectedVersion": 1}).json()
    updated = api.call("POST", "/v1/me/alerts", {**ALERT, "frequency": "daily"}).json()
    assert updated["pausedUntil"] == current["pausedUntil"]
    make_listing(public_id="on-return", category="seat")
    boundary = timezone.now()
    Alert.objects.update(paused_until=boundary)
    assert renter.send_due(boundary - timedelta(microseconds=1)) == 0
    assert renter.send_due(boundary) == 1


def test_pause_is_idempotent_versioned_and_account_scoped(api: Api) -> None:
    path = create(api)
    change = {"days": 7, "expectedVersion": 1}
    first = api.call("PUT", path, change, key="replay-test-0001")
    assert api.call("PUT", path, change, key="replay-test-0001").json() == first.json()
    stale = api.call("PUT", path, change)
    assert stale.status_code == 409
    assert stale.json()["code"] == "VERSION_CONFLICT"
    other = api.call("PUT", "/v1/me/alerts/missing", change)
    assert other.status_code == 404
    Alert.objects.update(account="someone-else")
    assert api.call("PUT", path, change).status_code == 404


def test_reject_invalid_pause_durations_and_versions(api: Api) -> None:
    path = create(api)
    for days, version in [(-1, 1), (1, 1), (90, 1), ("7", 1), (0, True), (None, 1)]:
        response = api.call("PUT", path, {"days": days, "expectedVersion": version})
        assert response.status_code == 400
    assert Alert.objects.get().version == 1


def test_recent_digest_does_not_search_until_due(api: Api, make_listing: MakeListing) -> None:
    create(api, "daily")
    make_listing(public_id="new-match", category="seat")
    now = timezone.now()
    Alert.objects.update(last_sent_at=now - timedelta(hours=23))
    with patch.object(renter, "_matching", wraps=services._matching) as lookup:
        assert renter.send_due(now - timedelta(microseconds=1)) == 0
        lookup.assert_not_called()
        assert renter.send_due(now) == 1
        # The scan and the eager worker each check once. No work on repeat.
        assert lookup.call_count == 2
        lookup.reset_mock()
        assert renter.send_due(now) == 0
        lookup.assert_not_called()
