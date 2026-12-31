import json
from io import StringIO

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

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
