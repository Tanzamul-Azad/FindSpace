import json
from http.client import IncompleteRead
from io import StringIO
from typing import Any
from unittest.mock import patch

import pytest
from django.core.exceptions import ImproperlyConfigured
from django.core.management import call_command
from django.core.management.base import CommandError
from django.utils import timezone

from common.problems import ApiProblem

from .. import apps, checkout, promotion
from ..models import Entry, Fee
from ..tasks import reconcile

pytestmark = pytest.mark.django_db


@pytest.fixture
def gateway(settings: Any) -> Any:
    settings.SITE_STAGE = "live"
    settings.CHECKOUT_START = timezone.localdate().isoformat()
    settings.CHECKOUT_URL = "https://example.invalid/gateway"
    settings.CHECKOUT_ORIGIN = "https://pay.example.invalid"
    settings.CHECKOUT_TOKEN = "test-only"
    settings.BOOST_OFFER = ""
    return settings


def pending(listing: str) -> Fee:
    return Fee.objects.create(
        listing=listing,
        payer="u-owner",
        amount=200,
        days=3,
        offer=promotion.VERSION,
        state="pending",
    )


def paid(reference: str) -> dict[str, str]:
    return {"status": "paid", "settlement": reference, "method": "bank"}


def snapshot() -> dict[str, Any]:
    output = StringIO()
    call_command("checkout_health", stdout=output)
    result: dict[str, Any] = json.loads(output.getvalue())
    return result


def test_one_poll_per_order_including_same_sweep_settlement(gateway: Any) -> None:
    first = pending("l-paid")
    checkout._settle(first, paid("existing"))
    other = pending("l-pending")
    assert not promotion.selling()
    with patch.object(checkout, "_request", side_effect=[paid("existing"), paid("next")]) as send:
        assert reconcile() == 0
        assert [(call.args[0].pk, call.args[1]) for call in send.call_args_list] == [
            (first.pk, "status"),
            (other.pk, "status"),
        ]
    assert Entry.objects.count() == 2
    assert snapshot()["inconsistencies"] == 0


def test_provider_failure_does_not_block_other_orders(gateway: Any) -> None:
    first, second = pending("l-first"), pending("l-second")
    with (
        patch.object(
            checkout,
            "_request",
            side_effect=[ApiProblem(502, "CHECKOUT_UNAVAILABLE"), paid("settled")],
        ),
        pytest.raises(RuntimeError, match="1 payments"),
    ):
        reconcile()
    assert Fee.objects.filter(checked_at__isnull=False).count() == 2
    assert set(Fee.objects.values_list("state", flat=True)) == {"pending", "paid"}
    assert set(Fee.objects.values_list("pk", flat=True)) == {first.pk, second.pk}
    assert Entry.objects.count() == 1


def test_gateway_payload_must_be_unambiguous_and_complete(gateway: Any) -> None:
    fee = pending("l-test")
    body = json.dumps({"reference": str(fee.pk), "currency": "BDT", "amount": 200, **paid("first")})
    with patch.object(checkout, "build_opener") as opener:
        response = opener.return_value.open.return_value.__enter__.return_value
        response.status = 200
        for payload in (
            '{"amount": 1,' + body[1:],
            '{"status": "failed",' + body[1:],
            " " * 16384 + body,
        ):
            response.read.return_value = payload.encode()
            with pytest.raises(ApiProblem, match="CHECKOUT_UNAVAILABLE"):
                checkout.sync(fee)
        response.read.side_effect = IncompleteRead(b"partial")
        with pytest.raises(ApiProblem, match="CHECKOUT_UNAVAILABLE"):
            checkout.sync(fee)
    fee.refresh_from_db()
    assert fee.state == "pending"
    assert not Entry.objects.exists()


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("CHECKOUT_URL", "https://example.invalid:0/gateway"),
        ("CHECKOUT_URL", "https://example.invalid:abc/gateway"),
        ("CHECKOUT_ORIGIN", "https://@example.invalid"),
        ("CHECKOUT_ORIGIN", "https://example.invalid:"),
        ("CHECKOUT_TOKEN", "not valid"),
        ("CHECKOUT_START", "20270101"),
    ],
)
def test_launch_rejects_invalid_credentials_or_origin(gateway: Any, field: str, value: str) -> None:
    setattr(gateway, field, value)
    with pytest.raises(ImproperlyConfigured):
        checkout.start_date()


def test_no_sale_without_an_explicit_version_and_date(gateway: Any) -> None:
    assert not apps.checkout_configuration()
    gateway.BOOST_OFFER = "unknown"
    assert [error.id for error in apps.checkout_configuration()] == ["commerce.E001"]
    gateway.BOOST_OFFER = promotion.VERSION
    assert not apps.checkout_configuration()
    gateway.CHECKOUT_START = ""
    assert [error.id for error in apps.checkout_configuration()] == ["commerce.E001"]


def test_health_never_starts_a_session_or_exposes_a_reference(gateway: Any) -> None:
    fee = pending("l-test")
    with patch.object(checkout, "build_opener") as opener:
        report = snapshot()
        assert report["pending"] == report["neverPolled"] == 1
        assert not report["selling"]
        assert report["reconciliationEnabled"]
        assert report["oldestAttemptSeconds"] is None
        for value in [fee.listing, fee.payer, str(fee.pk), gateway.CHECKOUT_TOKEN]:
            assert value not in json.dumps(report)
        gateway.CHECKOUT_START = ""
        assert snapshot()["outstandingWhilePaused"]
        with pytest.raises(CommandError):
            call_command("checkout_health", strict=True, stdout=StringIO())
        opener.assert_not_called()
    assert not Entry.objects.exists()


def test_health_tracks_full_refunds_without_rewriting_receipts(gateway: Any) -> None:
    fee = pending("l-refund")
    checkout._settle(fee, {**paid("same"), "status": "refunded"})
    assert snapshot()["inconsistencies"] == 0
    assert Entry.objects.count() == 2
    # A bad import must not silently pass the release check or be fixed by it.
    Fee.objects.filter(pk=fee.pk).update(amount=201)
    assert snapshot()["inconsistencies"] == 1
    with pytest.raises(CommandError):
        call_command("checkout_health", strict=True, stdout=StringIO())
    assert Entry.objects.count() == 2
    fee.refresh_from_db()
    assert fee.amount == 201
