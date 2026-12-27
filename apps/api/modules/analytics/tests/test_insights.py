from datetime import timedelta

import pytest
from django.utils import timezone

from conftest import Api
from modules.analytics.models import ListingDay
from modules.messaging.tests.test_messages import owner, place, renter  # noqa: F401
from modules.messaging.tests.test_visits import answer, ask, at

pytestmark = pytest.mark.django_db


def test_views_and_owner_statistics(request: pytest.FixtureRequest) -> None:
    host: Api = request.getfixturevalue("owner")
    visitor: Api = request.getfixturevalue("renter")
    unit: str = request.getfixturevalue("place")
    url = "/v1/listing-impressions"
    body = {"listing": unit}
    path = "/v1/me/performance"
    assert Api().get(path).status_code in (401, 403)
    assert visitor.get(path).json() == []
    assert host.call("POST", url, body).status_code == 204
    assert not ListingDay.objects.exists()
    for browser in (visitor, visitor, Api()):
        assert browser.call("POST", url, body).status_code == 204
    assert ListingDay.objects.get().views == 2
    ListingDay.objects.create(listing=unit, day=timezone.localdate() - timedelta(days=30), views=9)
    assert host.get(path).json()[0]["minutes"] is None
    thread = ask(visitor, unit, at()).json()
    assert answer(host, thread, "agreed").status_code == 200
    item = host.get(path).json()[0]
    assert (item["views"], item["inquiries"], item["answered"], item["visits"]) == (2, 1, 1, 1)
    assert item["minutes"] is not None
    assert answer(visitor, thread, "cancelled").status_code == 200
    assert host.get(path).json()[0]["visits"] == 0
    assert visitor.get(path + "?listing=" + unit).json() == []


def test_only_renters_can_report_attendance_after_the_visit(
    request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch
) -> None:
    host: Api = request.getfixturevalue("owner")
    visitor: Api = request.getfixturevalue("renter")
    unit: str = request.getfixturevalue("place")
    when = at(1)
    thread = ask(visitor, unit, when).json()
    assert answer(host, thread, "agreed").status_code == 200
    assert answer(visitor, thread, "attended").status_code == 409
    assert host.get("/v1/me/performance").json()[0]["attended"] == 0
    monkeypatch.setattr(timezone, "now", lambda: when + timedelta(minutes=30))
    assert answer(host, thread, "attended").status_code == 403
    assert answer(visitor, thread, "attended").status_code == 200
    assert answer(visitor, thread, "attended").status_code == 409
    item = host.get("/v1/me/performance").json()[0]
    assert item["attended"] == 1
    assert item["visits"] == 1
