from datetime import timedelta
from typing import Any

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


def test_distance_cutoff_budget_boundary_and_result_cap(
    client: Client, make_listing: MakeListing
) -> None:
    make_listing(public_id="source")
    make_listing(public_id="far", block="mirpur-1")
    make_listing(public_id="at-cap", rent=6500)
    make_listing(public_id="over-cap", rent=6501)
    make_listing(public_id="partial", rent=5000, utilities_estimate=None)
    path = "/v1/listings/source/alternatives"
    assert [x["id"] for x in client.get(path).json()["results"]] == ["partial", "at-cap"]
    make_listing(public_id="nearby", block="west-rampura", rent=5000)
    make_listing(public_id="local", rent=4500)
    make_listing(public_id="almost", rent=4900)
    for _ in range(2):
        assert [x["id"] for x in client.get(path).json()["results"]] == [
            "almost",
            "local",
            "nearby",
        ]


def test_active_suggestions_have_a_fixed_query_budget(
    make_listing: MakeListing, django_assert_max_num_queries: Any
) -> None:
    from modules.discovery.alternatives import alternatives

    make_listing(public_id="source")
    for i in range(15):
        make_listing(rent=4500 + i)
    with django_assert_max_num_queries(3):
        result = alternatives("source", timezone.now())
    assert len(result["results"]) == 3
