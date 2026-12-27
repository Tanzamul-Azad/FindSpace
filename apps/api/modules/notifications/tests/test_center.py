from datetime import timedelta

import pytest
from django.utils import timezone

from conftest import Api
from modules.messaging.tests.test_messages import account, owner, place, renter, write  # noqa: F401
from modules.messaging.tests.test_visits import ask, at
from modules.notifications import center
from modules.notifications.models import Notice

pytestmark = pytest.mark.django_db
PATH = "/v1/me/notifications"


def test_inbox_privacy_and_stale_actions(request: pytest.FixtureRequest) -> None:
    host: Api = request.getfixturevalue("owner")
    visitor: Api = request.getfixturevalue("renter")
    unit: str = request.getfixturevalue("place")
    assert Api().get(PATH).status_code in (401, 403)
    thread = write(visitor, unit).json()
    feed = host.get(PATH)
    assert "no-store" in feed.headers["Cache-Control"]
    first = feed.json()["items"][0]
    assert set(first) == {"id", "ref", "kind", "at", "read"}
    assert first["ref"] == thread["id"]
    assert visitor.get(PATH).json()["items"] == []
    assert visitor.call("POST", PATH, {"id": first["id"], "action": "dismiss"}).status_code == 204
    assert host.get(PATH).json()["items"] == [first]
    write(visitor, unit, "When can I come?")
    host.call("POST", PATH, {"id": first["id"], "action": "read_all"})
    latest = host.get(PATH + "?unread=true").json()["items"]
    assert len(latest) == 1
    assert latest[0]["id"] > first["id"]
    key = latest[0]["id"]
    for action in ["read", "unread", "dismiss"]:
        assert host.call("POST", PATH, {"id": key, "action": action}).status_code == 204
        assert len(host.get(PATH + "?unread=true").json()["items"]) == int(action == "unread")
    assert host.get(PATH).json()["items"] == []
    assert ask(visitor, unit, at()).status_code in (200, 201)
    assert host.get(PATH + "?kind=visit").json()["items"][0]["kind"] == "visit"


def test_retention_filters_and_pagination(request: pytest.FixtureRequest) -> None:
    host: Api = request.getfixturevalue("owner")
    person = account(host)
    now = timezone.now()
    for i in range(32):
        center.notify(person, "match", f"alert-{i}", now)
    center.notify(person, "review", "removed", now - timedelta(days=31))
    first = host.get(PATH).json()
    assert len(first["items"]) == 30
    assert host.get(PATH + "?before=invalid").status_code == 400
    second = host.get(PATH + "?before=" + str(first["next"])).json()
    assert len(second["items"]) == 2
    assert second["next"] is None
    assert first["items"][-1]["id"] > second["items"][0]["id"]
    center.expire(now)
    assert Notice.objects.filter(account=person).count() == 32
    host.call("POST", PATH, {"id": first["items"][0]["id"], "action": "read_all"})
    assert host.get(PATH + "?unread=true").json()["items"] == []
    center.forget(person)
    assert not Notice.objects.filter(account=person).exists()


def test_muting_a_topic_only_affects_new_notifications_for_that_account(
    request: pytest.FixtureRequest,
) -> None:
    host: Api = request.getfixturevalue("owner")
    visitor: Api = request.getfixturevalue("renter")
    unit: str = request.getfixturevalue("place")
    url = PATH + "/preferences"
    assert Api().call("POST", url, {"kind": "message", "muted": True}).status_code in (401, 403)
    assert host.call("POST", url, {"kind": "bogus", "muted": True}).status_code == 400
    assert (
        host.client.post(
            url, {"kind": "message", "muted": True}, content_type="application/json"
        ).status_code
        == 403
    )
    write(visitor, unit)
    initial = host.get(PATH).json()["items"]
    for _ in range(2):
        assert host.call("POST", url, {"kind": "message", "muted": True}).status_code == 204
    assert host.get(PATH).json()["muted"] == ["message"]
    assert visitor.get(PATH).json()["muted"] == []
    write(visitor, unit, "Are weekends possible?")
    assert host.get(PATH).json()["items"] == initial
    assert ask(visitor, unit, at()).status_code in (200, 201)
    assert host.get(PATH).json()["items"][0]["kind"] == "visit"
    assert host.call("POST", url, {"kind": "message", "muted": False}).status_code == 204
    write(visitor, unit, "Thank you")
    latest = host.get(PATH).json()
    assert latest["muted"] == []
    assert latest["items"][0]["kind"] == "message"
    assert latest["items"][0]["id"] > initial[0]["id"]
