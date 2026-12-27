from datetime import timedelta
from typing import Any

import pytest
from django.utils import timezone

from conftest import Api, MakeListing
from modules.messaging import services
from modules.messaging.models import Conversation, Message
from modules.messaging.tests.test_messages import account, signed_in

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("api")]


def test_resume_after_boundary_deletion_is_account_bound(
    make_listing: MakeListing, django_assert_max_num_queries: Any
) -> None:
    owner = signed_in("01912345678", "Karim")
    user = account(owner)
    now = timezone.now()
    place = make_listing(lister=user)
    rows = Conversation.objects.bulk_create(
        [
            Conversation(
                listing=place.public_id, renter=f"r-{i}", lister=user, last_at=now, created_at=now
            )
            for i in range(51)
        ]
    )
    path = "/v1/me/messages"
    first = owner.get(path).json()
    assert len(first["conversations"]) == 50
    token = first["nextCursor"]
    rows[1].delete()
    Conversation.objects.create(
        listing=place.public_id,
        renter="later",
        lister=user,
        last_at=now + timedelta(seconds=1),
        created_at=now,
    )
    with django_assert_max_num_queries(8):
        page = services.inbox(user, now, after=token)
    assert [item["id"] for item in page.conversations] == [rows[0].public_id]
    assert page.next_cursor is None
    assert signed_in("01812345678").get(f"{path}?after={token}").status_code == 400
    assert owner.get(f"{path}?after=bad").status_code == 400
    assert Api().get(path).status_code in (401, 403)


def test_host_questions_count_all_threads_without_fetching_the_inbox(
    make_listing: MakeListing, django_assert_max_num_queries: Any
) -> None:
    owner = signed_in("01912345678", "Karim")
    user = account(owner)
    now = timezone.now()
    places = [make_listing(lister=user).public_id for _ in range(2)]
    rows = Conversation.objects.bulk_create(
        [
            Conversation(
                listing=places[int(i == 0)],
                renter=f"r-{i}",
                lister=user,
                last_at=now,
                created_at=now,
            )
            for i in range(55)
        ]
    )
    Message.objects.bulk_create(
        [Message(conversation=c, sender=c.renter, text="Can I visit?", sent_at=now) for c in rows]
    )
    with django_assert_max_num_queries(4):
        summary = services.owner_questions(user)
    assert summary["total"] == 55
    assert {q["id"] for q in summary["questions"]} == {rows[-1].public_id, rows[0].public_id}
    with django_assert_max_num_queries(1):
        assert services.unread(user) == 55
    services.mark_read(user, rows[-1].public_id, now)
    assert owner.get("/v1/me/messages/questions").json()["total"] == 54
    assert signed_in("01812345678").get("/v1/me/messages/questions").json() == {
        "total": 0,
        "questions": [],
    }
    assert Api().get("/v1/me/messages/questions").status_code in (401, 403)
