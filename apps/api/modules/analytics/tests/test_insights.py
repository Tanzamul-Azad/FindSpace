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
    url = f"/v1/listings/{unit}/impression"
    path = "/v1/me/performance"
    assert Api().get(path).status_code in (401, 403)
    assert visitor.get(path).json() == []
    assert host.call("POST", url).status_code == 204
    assert not ListingDay.objects.exists()
    for browser in (visitor, visitor, Api()):
        assert browser.call("POST", url).status_code == 204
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
