"""A person's private schedule is derived from existing visits, never messages or phone data."""

from datetime import datetime, timedelta
from typing import Any

import pytest
from django.utils import timezone

from conftest import Api, MakeListing, person
from modules.identity.models import Account
from modules.messaging import services as messaging

pytestmark = pytest.mark.django_db

URL = "/v1/me/housing-portfolio"


@pytest.fixture
def account(api: Api, settings: Any) -> str:
    settings.DEBUG = True
    settings.SITE_STAGE = "preview"
    settings.HOUSING_NEEDS_PREVIEW = True
    public_id: str = api.sign_in()["user"]["id"]
    Account.objects.filter(public_id=public_id).update(first_name="Nila")
    return public_id


def book(owner: str, renter: str, listing: str, at: datetime) -> tuple[str, int]:
    now = timezone.now()
    ask = messaging.ask_visit(renter, listing, at, now)
    ref, message = ask["id"], ask["messages"][0]["id"]
    messaging.answer_visit(owner, ref, message, messaging.VisitState.AGREED, now)
    return ref, message


def test_schedule_groups_tours_flags_clashes_and_respects_cancellations_and_blocks(
    api: Api, account: str, make_listing: MakeListing
) -> None:
    at = (timezone.localtime() + timedelta(days=1)).replace(hour=12)
    a = make_listing(lister=account)
    b = make_listing(lister=account)
    make_listing(lister=account, confirmed_at=timezone.now() - timedelta(days=60))
    first = person("u-first", "One")
    second = person("u-second", "Two")
    third = person("u-third", "Three")
    book(account, first, a.public_id, at)
    to_block, _ = book(account, second, a.public_id, at)
    to_cancel, message = book(account, third, b.public_id, at)
    answer = api.get(URL).json()
    assert answer["listed"] == 3
    assert answer["visible"] == 2
    assert answer["reviewable"] == []
    slots = answer["visits"]
    assert len(slots) == 2
    assert [slot["bookings"] for slot in slots] == [2, 1]
    assert all(slot["conflict"] for slot in slots)
    assert all(datetime.fromisoformat(slot["at"]) == at for slot in slots)
    assert all(set(slot) == {"listing", "at", "bookings", "conflict"} for slot in slots)
    messaging.answer_visit(
        third, to_cancel, message, messaging.VisitState.CANCELLED, timezone.now()
    )
    messaging.set_blocked(account, to_block, True, timezone.now())
    remaining = api.get(URL).json()["visits"]
    assert remaining == [{**slots[0], "bookings": 1, "conflict": False}]


def test_review_candidate_requires_attendance_by_signed_in_renter(
    api: Api, account: str, make_listing: MakeListing, monkeypatch: pytest.MonkeyPatch
) -> None:
    home = make_listing()
    at = (timezone.localtime() + timedelta(days=1)).replace(hour=12)
    ref, message = book(home.lister, account, home.public_id, at)
    assert api.get(URL).json() == {"listed": 0, "visible": 0, "visits": [], "reviewable": []}
    now = at + timedelta(minutes=1)
    monkeypatch.setattr(timezone, "now", lambda: now)
    messaging.answer_visit(account, ref, message, messaging.VisitState.ATTENDED, now)
    assert api.get(URL).json()["reviewable"] == [home.public_id]
    assert messaging.attended_places(account, now + timedelta(days=30)) == []
    messaging.set_blocked(account, ref, True, now)
    assert api.get(URL).json()["reviewable"] == []
