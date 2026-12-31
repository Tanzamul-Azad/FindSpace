import json
from io import StringIO
from typing import Any

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from conftest import MakeListing

from .. import checkout, promotion, services
from ..models import Fee


@pytest.mark.django_db
def test_report_separates_saved_choices_from_receipts_and_returns() -> None:
    with pytest.raises(CommandError):
        call_command("promotion_report", month="2026-13")
    services.interest("sample-person", True)
    order = Fee.objects.create(
        listing="sample-place", payer="sample-person", amount=200, days=3, offer=promotion.VERSION
    )
    out = StringIO()
    call_command("promotion_report", stdout=out)
    preview = json.loads(out.getvalue())
    assert preview["bookedBDT"]["net"] == 0
    assert preview["current"]["proInterest"] == 1
    assert preview["current"]["savedThreeDays"] == 1
    assert "sample-person" not in out.getvalue()
    order.state = "pending"
    order.save(update_fields=["state"])
    checkout._settle(order, {"status": "refunded", "settlement": "r-2", "method": "bank"})
    out = StringIO()
    call_command("promotion_report", stdout=out)
    assert json.loads(out.getvalue())["bookedBDT"] == {
        "receipts": 1,
        "gross": 200,
        "refunds": 200,
        "net": 0,
    }


@pytest.mark.django_db
def test_report_distinguishes_monthly_actions_from_active_portfolios(
    make_listing: MakeListing,
) -> None:
    def report(**options: str) -> dict[str, Any]:
        out = StringIO()
        call_command("promotion_report", stdout=out, **options)
        assert "u-test-lister" not in out.getvalue()
        return dict(json.loads(out.getvalue()))

    first = make_listing()
    make_listing(review="draft")
    services.interest(first.lister, True)
    assert report()["proChanges"] == {"joined": 1, "withdrawn": 0}
    assert report(month="2001-01")["proChanges"] is None
    assert report()["current"]["proMultiHome"] == 0
    make_listing(availability="rented")
    assert report()["current"]["proMultiHome"] == 1
    services.interest(first.lister, False)
    assert report()["proChanges"] == {"joined": 1, "withdrawn": 1}
    assert report()["current"]["proMultiHome"] == 0
