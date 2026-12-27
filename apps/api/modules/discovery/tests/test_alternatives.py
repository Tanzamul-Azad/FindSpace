from datetime import timedelta

import pytest
from django.test import Client
from django.utils import timezone

from conftest import MakeListing
from modules.inventory import services as inventory
from modules.inventory.models import Listing

pytestmark = pytest.mark.django_db


def test_only_suitable_current_homes_and_no_rented_details(
    client: Client, make_listing: MakeListing
) -> None:
    target = make_listing(public_id="past", gender="female")
    make_listing(public_id="similar", rent=4800)
    make_listing(public_id="above", rent=5400)
    make_listing(public_id="stale", confirmed_at=timezone.now() - timedelta(days=90))
    make_listing(public_id="different", category="room")
    make_listing(public_id="over", rent=13000)
    make_listing(public_id="men", gender="male")
    path = "/v1/listings/past/alternatives"
    current = client.get(path).json()
    assert not current["rented"]
    assert [x["id"] for x in current["results"]] == ["similar", "above"]
    Listing.objects.filter(pk=target.pk).update(availability="rented")
    inventory.listing_changed("past")
    assert client.get("/v1/listings/past").status_code == 404
    assert client.get(path).json() == {**current, "rented": True}
    Listing.objects.filter(pk=target.pk).update(availability="paused")
    assert client.get(path).json() == {"rented": False, "results": []}
    assert client.get("/v1/listings/missing/alternatives").json() == client.get(path).json()
