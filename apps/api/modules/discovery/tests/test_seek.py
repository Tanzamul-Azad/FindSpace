from datetime import timedelta

import pytest
from django.test import Client
from django.utils import timezone

from conftest import MakeListing
from modules.discovery.models import DiscoverableUnit

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize("sort", ["fresh", "price"])
def test_seek_survives_changes_and_equal_sort_keys(
    client: Client, make_listing: MakeListing, sort: str
) -> None:
    stamp = timezone.now() - timedelta(hours=1)
    for key in ("a", "b", "c", "d"):
        make_listing(public_id=key, confirmed_at=stamp)
    make_listing(public_id="e", confirmed_at=stamp - timedelta(minutes=1), rent=8000)
    params = {"sort": sort, "limit": "2"}
    first = client.get("/v1/listings", params).json()
    assert [item["id"] for item in first["results"]] == ["a", "b"]
    # The boundary disappears, while two new items enter ahead of it.
    DiscoverableUnit.objects.filter(pk="b").delete()
    make_listing(rent=3000, confirmed_at=timezone.now())
    make_listing(rent=4000, confirmed_at=timezone.now())
    second = client.get("/v1/listings", {**params, "after": first["nextCursor"]}).json()
    assert [item["id"] for item in second["results"]] == ["c", "d"]
    assert second["total"] == 6
    last = client.get("/v1/listings", {**params, "after": second["nextCursor"]}).json()
    assert [item["id"] for item in last["results"]] == ["e"]
    assert last["nextCursor"] is None
    for bad in (
        {"type": "seat", "after": first["nextCursor"]},
        {"after": "not-a-page"},
        {"after": "x" * 513},
    ):
        response = client.get("/v1/listings", {**params, **bad})
        assert response.status_code == 400
        assert response.json()["code"] == "INVALID_CURSOR"
