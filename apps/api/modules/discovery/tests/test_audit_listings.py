import json
from datetime import timedelta
from io import StringIO
from typing import Any

import pytest
from django.conf import settings
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import override_settings
from django.utils import timezone

from conftest import MakeListing
from modules.discovery.models import DiscoverableUnit

pytestmark = pytest.mark.django_db


def report() -> dict[str, Any]:
    output = StringIO()
    call_command("audit_listings", stdout=output)
    data: dict[str, Any] = json.loads(output.getvalue())
    return data


@override_settings(SITE_STAGE="preview")
def test_report_counts_only_visible_inventory_without_identifiers(
    make_listing: MakeListing,
) -> None:
    make_listing(public_id="s-example", service_charge=None)
    make_listing(public_id="test-unknown", advance_months=None, utilities_estimate=None)
    make_listing(
        public_id="test-zero",
        advance_months=0,
        available_from=timezone.localdate() + timedelta(days=1),
    )
    make_listing(public_id="test-hidden")
    now = timezone.now()
    DiscoverableUnit.objects.filter(pk="test-hidden").update(consent_until=now)
    DiscoverableUnit.objects.filter(pk="test-zero").update(
        confirmed_at=now - settings.LISTING_CONFIRM_WINDOW + timedelta(hours=23)
    )
    data = report()
    assert data["real_visible"] == 2
    assert data["real_vacant_today"] == 1
    assert data["real_areas"] == 1
    assert data["real_confirmation_due_24h"] == 1
    assert data["sample_visible"] == data["sample_partial_monthly"] == 1
    assert data["real_partial_monthly"] == data["real_unknown_advance"] == 1
    assert "test-unknown" not in str(data)
    call_command("audit_listings", "--require-real", stdout=StringIO())
    with override_settings(SITE_STAGE="live"):
        assert report()["sample_visible"] == 0


@override_settings(SITE_STAGE="preview")
def test_sample_inventory_cannot_pass_the_real_stock_gate(make_listing: MakeListing) -> None:
    make_listing(public_id="s-only")
    output = StringIO()
    with pytest.raises(CommandError, match="No current"):
        call_command("audit_listings", "--require-real", stdout=output)
    assert json.loads(output.getvalue())["real_visible"] == 0


@override_settings(SITE_STAGE="preview")
def test_pilot_requires_complete_real_inventory_with_headroom(make_listing: MakeListing) -> None:
    for _ in range(14):
        make_listing()
    make_listing(public_id="s-ignore")
    make_listing(public_id="t-soon")
    make_listing(service_charge=None)
    make_listing(advance_months=None)
    make_listing(available_from=timezone.localdate() + timedelta(days=1))
    DiscoverableUnit.objects.filter(pk="t-soon").update(
        consent_until=timezone.now() + timedelta(hours=12)
    )
    data = report()
    assert data["real_pilot_candidates"] == 14
    assert data["real_evidence_or_consent_due_24h"] == 1
    with pytest.raises(CommandError, match="Insufficient"):
        call_command("audit_listings", "--pilot-minimum", "15", stdout=StringIO())
    make_listing()
    call_command("audit_listings", "--pilot-minimum", "15", stdout=StringIO())
    with pytest.raises(CommandError):
        call_command("audit_listings", "--pilot-minimum", "14", stdout=StringIO())
