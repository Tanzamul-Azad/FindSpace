import json
from datetime import timedelta
from typing import Any
from unittest.mock import patch

import pytest
from django.db import DatabaseError
from django.utils import timezone

from common.problems import ApiProblem
from conftest import Api, MakeListing, person
from modules.inventory import services as inventory
from modules.verification import services as verification

from .. import checkout, services
from ..models import Entry, Fee

pytestmark = pytest.mark.django_db


def test_collection(api: Api, make_listing: MakeListing, settings: Any) -> None:
    person("u-fee", "Rina", phone="01812345678")
    account = api.sign_in()["user"]["id"]
    place = make_listing(lister=account, review="in_review")
    listing = place.public_id
    path = f"/v1/me/places/{listing}/checkout"
    now = timezone.now()
    settings.CHECKOUT_START = timezone.localdate().isoformat()
    settings.CHECKOUT_URL = "https://example.org/gateway"
    settings.CHECKOUT_ORIGIN = "https://pay.example.org"
    settings.CHECKOUT_TOKEN = "test-only"
    assert checkout.start_date() is None
    assert api.call("POST", path, {"action": "start"}).status_code == 404
    other = Api()
    other.sign_in("01712345678")
    settings.SITE_STAGE = "live"
    assert not Fee.objects.exists()
    verification.replace_checks(
        listing, [(k, now) for k in ("site_visit", "photos_on_site", "owner_permission")]
    )
    inventory.decide_review(listing, 1, inventory.Verdict(True, "u-reviewer", now))
    assert api.get(f"/v1/listings/{listing}").status_code == 200
    assert not Fee.objects.exists()
    assert api.call("POST", path, {"action": "start"}).status_code == 404
    fee = Fee.objects.create(listing=listing, payer=account, state="pending", amount=299)
    assert api.call("POST", path, {"action": "start"}).status_code == 409
    assert other.call("POST", path, {"action": "start"}).status_code == 404
    with patch("modules.commerce.checkout.build_opener") as opener:
        response = opener.return_value.open.return_value.__enter__.return_value
        response.status = 200
        payload = {"reference": str(fee.pk), "currency": "BDT", "amount": 299}
        paid = {**payload, "status": "paid", "settlement": "test-1", "method": "card"}
        for invalid in (
            {"amount": 1},
            {"amount": 299.0},
            {"currency": "USD"},
            {"reference": "bad"},
            {"settlement": " "},
            {"status": "unknown"},
        ):
            response.read.return_value = json.dumps({**paid, **invalid}).encode()
            assert api.call("POST", path, {"action": "sync"}).status_code == 502
        assert not Entry.objects.exists()
        response.read.return_value = json.dumps(paid).encode()
        for _ in range(2):
            assert api.call("POST", path, {"action": "sync"}).status_code == 200
        assert Entry.objects.count() == 1
        assert api.get(f"/v1/listings/{listing}").status_code == 200
        with pytest.raises(ApiProblem):
            services.reverse(Entry.objects.get().reference, "manual", "staff", now)
        response.read.return_value = json.dumps({**paid, "status": "refunded"}).encode()
        for _ in range(2):
            assert api.call("POST", path, {"action": "sync"}).status_code == 200
        assert Entry.objects.count() == 2
        assert api.get(f"/v1/listings/{listing}").status_code == 200

    settings.CHECKOUT_START = (timezone.localdate() + timedelta(days=1)).isoformat()
    assert checkout.start_date() is None


def test_uncollected_legacy_attempt_leaves_the_queue_without_a_receipt() -> None:
    fee = Fee.objects.create(listing="legacy", payer="owner", amount=299, state="pending")
    with pytest.raises(ApiProblem, match="CHECKOUT_UNAVAILABLE"):
        checkout._settle(fee, {"status": "failed", "settlement": "investigate"})
    fee.refresh_from_db()
    assert fee.state == "pending"
    checkout._settle(fee, {"status": "failed"})
    checkout._settle(fee, {"status": "failed"})
    fee.refresh_from_db()
    assert fee.state == "failed"
    assert fee.checked_at
    assert checkout.fees("owner") == {}
    assert not Entry.objects.exists()


def test_settlement_retries_atomically_after_a_write_failure() -> None:
    fee = Fee.objects.create(listing="legacy", payer="owner", amount=299)
    paid = {"status": "paid", "settlement": "settled-once", "method": "bank"}
    with pytest.raises(ApiProblem, match="CHECKOUT_UNAVAILABLE"):
        checkout._settle(fee, paid)
    fee.state = "pending"
    fee.save(update_fields=["state"])
    with (
        patch("modules.commerce.checkout.audit.record", side_effect=DatabaseError),
        pytest.raises(DatabaseError),
    ):
        checkout._settle(fee, paid)
    fee.refresh_from_db()
    assert fee.state == "pending"
    assert not fee.settlement
    assert not fee.receipt
    assert not Entry.objects.exists()
    checkout._settle(fee, paid)
    checkout._settle(fee, paid)
    assert Entry.objects.get().amount == 299
    assert checkout.fees("owner")["legacy"]["state"] == "paid"
