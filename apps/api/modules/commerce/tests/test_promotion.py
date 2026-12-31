import json
from datetime import timedelta
from typing import Any
from unittest.mock import patch

import pytest
from django.utils import timezone

from common.problems import ApiProblem
from conftest import Api, MakeListing, person
from modules.discovery import services as discovery

from .. import checkout, promotion
from ..models import Entry, Fee

pytestmark = pytest.mark.django_db


def test_boost_requires_explicit_consent_and_matching_payment(
    api: Api, make_listing: MakeListing, settings: Any
) -> None:
    person("u-b", "Owner", phone="01812345678")
    owner = api.sign_in()["user"]["id"]
    place = make_listing(lister=owner)
    pid = place.public_id
    path = f"/v1/me/places/{pid}/boost"
    other = Api()
    assert other.get(path).status_code in (401, 403)
    other.sign_in("01712345678")
    assert other.get(path).status_code == 404
    offers = api.get(path).json()
    assert not offers["selling"]
    assert offers["eligible"]
    assert offers["plans"] == [{"days": 3, "amount": 200}, {"days": 7, "amount": 300}]
    choose = {"days": 3, "reference": None, "version": offers["version"], "amount": 1}
    assert api.call("POST", path, {**choose, "days": 4}).status_code == 400
    assert api.call("POST", path, {**choose, "version": "v0"}).status_code == 409
    saved = api.call("POST", path, choose, key="save-boost-1").json()
    assert api.call("POST", path, choose, key="save-boost-1").json() == saved
    assert saved["order"]["amount"] == 200
    assert api.call("POST", path, choose).status_code == 409
    assert (
        api.call(
            "POST", path, {**choose, "days": 0, "reference": saved["order"]["reference"]}
        ).json()["order"]
        is None
    )
    order = api.call("POST", path, {**choose, "days": 7}).json()["order"]
    ref = {"reference": order["reference"]}
    assert order["amount"] == 300
    assert api.call("POST", path + "/pay", ref).status_code == 503
    settings.SITE_STAGE = "live"
    settings.CHECKOUT_START = timezone.localdate().isoformat()
    settings.CHECKOUT_URL = "https://example.org/gateway"
    settings.CHECKOUT_ORIGIN = "https://pay.example.org"
    settings.CHECKOUT_TOKEN = "test-only"
    assert api.call("POST", path + "/pay", ref).status_code == 503
    settings.BOOST_OFFER = promotion.VERSION
    assert other.call("POST", path + "/pay", ref).status_code == 404
    assert api.call("POST", path + "/pay", {**ref, "amount": 1}).status_code == 400
    assert Fee.objects.get().state == "due"
    assert api.get("/v1/sponsored-matches").json() == []
    payload = {**ref, "currency": "BDT", "amount": 300}
    before = api.get("/v1/listings").json()
    with patch("modules.commerce.checkout.build_opener") as opener:
        send = opener.return_value.open
        response = send.return_value.__enter__.return_value
        response.status = 200
        send.side_effect = TimeoutError
        assert api.call("POST", path + "/pay", ref).status_code == 502
        assert Fee.objects.get().state == "pending"
        assert send.call_args.args[0].get_header("Idempotency-key") == ref["reference"]
        send.side_effect = None
        response.read.return_value = json.dumps(
            {**payload, "url": "https://wrong.example.org"}
        ).encode()
        assert api.call("POST", path + "/pay", ref).status_code == 502
        assert api.call("POST", path, {**choose, **ref, "days": 0}).status_code == 409
        url = "https://pay.example.org/pay"
        response.read.return_value = json.dumps({**payload, "url": url}).encode()
        assert api.call("POST", path + "/pay", ref).json()["url"] == url
        assert send.call_args.args[0].get_header("Idempotency-key") == ref["reference"]
        fee = Fee.objects.get()
        paid = {**payload, "method": "card", "status": "paid", "settlement": "boost-one"}
        response.read.return_value = json.dumps(paid).encode()
        checkout.sync(fee)
        first = api.get(path).json()["order"]
        checkout.sync(fee)
        assert first == api.get(path).json()["order"]
        assert first["endsAt"]
        assert Entry.objects.get().category == "boost"
        assert api.get("/v1/sponsored-matches?max=1").json() == []
        assert api.get("/v1/sponsored-matches?type=seat").json()[0]["listing"]["id"] == pid
        assert api.get("/v1/listings").json() == before
        assert not discovery.promoted(discovery.Query(), timezone.now() + timedelta(days=7))
        assert api.call("POST", path + "/pay", ref).status_code == 409
        response.read.return_value = json.dumps({**paid, "status": "refunded"}).encode()
        checkout.sync(fee)
        checkout.sync(fee)
        assert api.get("/v1/sponsored-matches").json() == []
        assert Entry.objects.count() == 2
        assert api.get(f"/v1/listings/{pid}").status_code == 200


def test_ineligible_home_cannot_reserve_boost(api: Api, make_listing: MakeListing) -> None:
    owner = api.sign_in()["user"]["id"]
    for listing in (
        make_listing(lister=owner, availability="rented"),
        make_listing(lister=owner, confirmed_at=timezone.now() - timedelta(days=20)),
    ):
        path = f"/v1/me/places/{listing.public_id}/boost"
        assert not api.get(path).json()["eligible"]
        assert (
            api.call(
                "POST", path, {"days": 3, "reference": None, "version": promotion.VERSION}
            ).status_code
            == 409
        )
    assert not Fee.objects.exists()


def test_terminal_failure_can_be_replaced_but_a_settlement_cannot_be_reused(
    api: Api, make_listing: MakeListing
) -> None:
    person("u-promo", "Owner", phone="01812345678")
    owner = api.sign_in()["user"]["id"]
    listing = make_listing(lister=owner).public_id
    first = Fee.objects.create(
        listing=listing, payer=owner, days=3, amount=200, offer=promotion.VERSION, state="pending"
    )
    checkout._settle(first, {"status": "failed"})
    overview = promotion.choose(listing, owner, 7, promotion.VERSION, first.pk)
    assert overview["order"]["days"] == 7
    first.refresh_from_db()
    assert not first.current
    assert first.state == "failed"
    second = Fee.objects.get(current=True)
    second.state = "pending"
    second.save(update_fields=["state"])
    paid = {"status": "paid", "settlement": "unique-ref", "method": "bkash"}
    checkout._settle(second, paid)
    checkout._settle(first, paid)
    other = Fee.objects.create(
        listing=make_listing(lister=owner).public_id,
        payer=owner,
        days=7,
        amount=300,
        offer=promotion.VERSION,
        state="pending",
    )
    with pytest.raises(ApiProblem, match="CHECKOUT_UNAVAILABLE"):
        checkout._settle(other, paid)
    assert Entry.objects.count() == 1
    assert Entry.objects.get().amount == 300
    other.refresh_from_db()
    assert other.state == "pending"


def test_hidden_inventory_stops_promotions_immediately(api: Api, make_listing: MakeListing) -> None:
    from modules.verification import services as verification

    person("u-promo", "Owner", phone="01812345678")
    owner = api.sign_in()["user"]["id"]
    listing = make_listing(lister=owner).public_id
    order = Fee.objects.create(
        listing=listing, payer=owner, days=3, amount=200, offer=promotion.VERSION, state="pending"
    )
    checkout._settle(order, {"status": "paid", "settlement": "vacancy-change", "method": "nagad"})
    assert len(api.get("/v1/sponsored-matches").json()) == 1
    verification.record_check(listing, "site_visit", False, timezone.now())
    assert api.get("/v1/sponsored-matches").json() == []
