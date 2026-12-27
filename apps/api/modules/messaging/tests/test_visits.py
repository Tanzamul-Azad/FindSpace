from datetime import datetime, timedelta
from typing import Any

import pytest
from django.core import mail
from django.utils import timezone

from conftest import Api

from .test_messages import owner, place, renter, signed_in  # noqa: F401  (fixtures)

pytestmark = pytest.mark.django_db


def at(days: int = 2, hour: int = 16) -> datetime:
    local = timezone.localtime() + timedelta(days=days)
    return local.replace(hour=hour, minute=0, second=0, microsecond=0)


def ask(api: Api, place: str, when: datetime) -> Any:  # noqa: F811
    return api.call("POST", f"/v1/listings/{place}/visits", {"at": when.isoformat()})


def answer(api: Api, thread: dict[str, Any], state: str, which: int = 0) -> Any:
    message = [m for m in thread["messages"] if m["visit"] and not m["visit"]["answer"]][which]
    path = f"/v1/me/messages/{thread['id']}/visits/{message['id']}"
    return api.call("POST", path, {"state": state})


def test_rental_blocks_new_visits_but_keeps_cancellation(
    renter: Api,  # noqa: F811
    owner: Api,  # noqa: F811
    place: str,  # noqa: F811
) -> None:
    from modules.inventory import services as inventory
    from modules.inventory.models import Listing

    thread = ask(renter, place, at()).json()
    Listing.objects.filter(public_id=place).update(availability="rented")
    inventory.listing_changed(place)
    assert answer(owner, thread, "agreed").status_code == 404
    assert ask(renter, place, at(3)).status_code == 404
    assert answer(renter, thread, "cancelled").status_code == 200


def states(thread: dict[str, Any]) -> list[str]:
    return [m["visit"]["state"] for m in thread["messages"] if m["visit"]]


def test_a_visit_is_asked_for_agreed_and_cancelled(renter: Api, owner: Api, place: str) -> None:  # noqa: F811
    when = at()
    asked = ask(renter, place, when)
    assert asked.status_code == 201, asked.json()
    thread = asked.json()
    visit = thread["messages"][0]["visit"]
    assert datetime.fromisoformat(visit["at"]) == when
    assert (visit["state"], visit["answer"]) == ("asked", False)
    # The person who asked cannot agree for the other.
    assert answer(renter, thread, "agreed").status_code == 403
    agreed = answer(owner, thread, "agreed")
    assert states(agreed.json()) == ["agreed", "agreed"]
    assert agreed.json()["messages"][1]["visit"]["replyTo"] == thread["messages"][0]["id"]
    # The answer is a message: the renter has something new to read.
    assert renter.get("/v1/me/messages/unread").json()["conversations"] == 1
    assert answer(owner, thread, "declined").json()["code"] == "ALREADY_DECIDED"
    cancelled = answer(renter, thread, "cancelled").json()
    assert states(cancelled) == ["cancelled", "agreed", "cancelled"]


def test_another_time_takes_the_place_of_the_first(renter: Api, owner: Api, place: str) -> None:  # noqa: F811
    thread = ask(renter, place, at()).json()
    path = f"/v1/me/messages/{thread['id']}/visits"
    changed = owner.call("POST", path, {"at": at(days=3).isoformat()}).json()
    assert states(changed) == ["changed", "asked"]
    assert answer(owner, changed, "agreed", 0).status_code == 409
    assert states(answer(renter, changed, "agreed", 1).json()) == ["changed", "agreed", "agreed"]


@pytest.mark.parametrize("when", [at(days=-1), at(days=40), at(hour=22), at(hour=5)])
def test_visits_are_soon_and_in_daylight(renter: Api, place: str, when: datetime) -> None:  # noqa: F811
    refused = ask(renter, place, when)
    assert (refused.status_code, refused.json()["code"]) == (400, "VISIT_TIME")


def test_a_stranger_cannot_answer_a_visit(renter: Api, place: str) -> None:  # noqa: F811
    thread = ask(renter, place, at()).json()
    assert answer(signed_in("01712345679", "Sumi"), thread, "agreed").status_code == 404


def test_the_reader_sees_when_the_other_last_looked(renter: Api, owner: Api, place: str) -> None:  # noqa: F811
    thread = ask(renter, place, at()).json()
    assert thread["seenAt"] is None
    owner.call("POST", f"/v1/me/messages/{thread['id']}/read")
    assert renter.get(f"/v1/me/messages/{thread['id']}").json()["seenAt"]
    assert mail.outbox == []  # Neither gave an email address.


def test_renter_checks_one_day_before_and_only_lister_can_confirm(
    renter: Api,  # noqa: F811
    owner: Api,  # noqa: F811
    place: str,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    when = at(2)
    thread = ask(renter, place, when).json()
    assert answer(owner, thread, "agreed").status_code == 200
    assert answer(renter, thread, "recheck").json()["code"] == "RECHECK_EARLY"
    now = when - timedelta(hours=5)
    monkeypatch.setattr(timezone, "now", lambda: now)
    assert answer(owner, thread, "recheck").status_code == 403
    assert answer(owner, thread, "confirmed").status_code == 409
    requested = answer(renter, thread, "recheck").json()
    assert requested["activeVisit"]["visit"]["state"] == "recheck"
    assert answer(renter, thread, "recheck").status_code == 409
    assert answer(renter, thread, "confirmed").status_code == 403
    ready = answer(owner, thread, "confirmed").json()
    assert states(ready) == ["confirmed", "agreed", "recheck", "confirmed"]
    assert answer(owner, thread, "confirmed").status_code == 409
    assert answer(owner, thread, "cancelled").json()["activeVisit"] is None


def test_owner_proposal_can_be_rechecked_and_superseded(
    renter: Api,  # noqa: F811
    owner: Api,  # noqa: F811
    place: str,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    thread = ask(renter, place, at(1)).json()
    when = at(2)
    path = f"/v1/me/messages/{thread['id']}/visits"
    thread = owner.call("POST", path, {"at": when.isoformat()}).json()
    assert answer(renter, thread, "agreed", 1).status_code == 200
    now = when - timedelta(hours=4)
    monkeypatch.setattr(timezone, "now", lambda: now)
    assert answer(renter, thread, "recheck", 1).status_code == 200
    assert (
        owner.call("POST", path, {"at": (when + timedelta(days=1)).isoformat()}).json()[
            "activeVisit"
        ]
        is None
    )
    assert answer(owner, thread, "confirmed", 1).status_code == 409


def test_unlisted_place_cannot_be_reconfirmed(
    renter: Api,  # noqa: F811
    owner: Api,  # noqa: F811
    place: str,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from modules.inventory import services as inventory
    from modules.inventory.models import Listing

    when = at(2)
    thread = ask(renter, place, when).json()
    assert answer(owner, thread, "agreed").status_code == 200
    now = when - timedelta(hours=5)
    monkeypatch.setattr(timezone, "now", lambda: now)
    assert answer(renter, thread, "recheck").status_code == 200
    Listing.objects.filter(public_id=place).update(availability="rented")
    inventory.listing_changed(place)
    assert answer(owner, thread, "confirmed").status_code == 404
    assert answer(owner, thread, "cancelled").status_code == 200


def test_recheck_is_reachable_across_pages_and_attendance_expires(
    request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch
) -> None:
    from modules.messaging.models import Conversation, Message

    host: Api = request.getfixturevalue("owner")
    visitor: Api = request.getfixturevalue("renter")
    unit: str = request.getfixturevalue("place")
    when = at(2)
    thread = ask(visitor, unit, when).json()
    assert answer(host, thread, "agreed").status_code == 200
    room = Conversation.objects.get(public_id=thread["id"])
    Message.objects.bulk_create(
        [
            Message(
                conversation=room, sender=room.renter, text="A question", sent_at=timezone.now()
            )
            for _ in range(55)
        ]
    )
    path = "/v1/me/messages/" + thread["id"]
    latest = visitor.get(path).json()
    assert len(latest["messages"]) == 50
    assert latest["activeVisit"]["id"] == thread["messages"][0]["id"]
    monkeypatch.setattr(timezone, "now", lambda: when - timedelta(hours=24))
    assert answer(visitor, thread, "recheck").status_code == 200
    assert answer(host, thread, "confirmed").status_code == 200
    monkeypatch.setattr(timezone, "now", lambda: when + timedelta(days=7, seconds=1))
    assert visitor.get(path).json()["activeVisit"] is None
    assert answer(visitor, thread, "attended").status_code == 409
