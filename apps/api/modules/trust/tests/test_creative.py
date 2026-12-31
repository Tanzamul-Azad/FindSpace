"""Proposals can describe a sponsored post, never publish one or relay a file or link."""

from typing import Any

import pytest
from django.core import mail

from conftest import Api, staff
from modules.trust.models import Question

pytestmark = pytest.mark.django_db(transaction=True)
URL = "/v1/advertising-proposals"
BODY = {
    "organization": "Moving Co",
    "name": "Amina",
    "area": "Rampura",
    "email": "amina@example.com",
    "proposal": "New residents moving in February.",
}
VIDEO = {
    "kind": "video",
    "seconds": 15,
    "headline": "Moving to Rampura",
    "description": "A mover packs two boxes while the screen lists pickup times.",
    "rights": True,
}


def test_public_receipt_is_private_and_staff_retrieve_once(api: Api, settings: Any) -> None:
    settings.ADVERTISING_INBOX = "ads@example.com"
    body = {**BODY, "creative": {**VIDEO, "url": "https://example.invalid", "pixels": "unused"}}
    sent = api.call("POST", URL, body, key="new-video")
    assert sent.status_code == 201
    assert set(sent.json()) == {"reference"}
    assert api.call("POST", URL, body, key="new-video").json() == sent.json()
    assert Question.objects.get().creative == VIDEO
    assert len(mail.outbox) == 1
    assert "Format: video" in mail.outbox[0].body
    assert "example.invalid" not in mail.outbox[0].body
    assert api.get("/v1/staff/questions").status_code in (401, 403)
    staff(api, "Support")
    queued = api.get("/v1/staff/questions")
    assert queued.headers["Cache-Control"] == "no-store"
    assert queued.json()["questions"][0]["campaign"]["creative"] == VIDEO


@pytest.mark.parametrize(
    "bad",
    [
        {"kind": "html"},
        {"seconds": 5},
        {"seconds": 31},
        {"rights": False},
        {"headline": " "},
        {"description": "short"},
        {"headline": "site.example"},
        {"headline": "foo@example.org"},
        {"description": "যোগাযোগ করুন ০১৭০০ ১২৩৪৫৬"},
        {"description": "See <b>offer</b> for details"},
        {"kind": "image"},
    ],
)
def test_reject_invalid_creatives(api: Api, bad: dict[str, Any]) -> None:
    response = api.call("POST", URL, {**BODY, "creative": {**VIDEO, **bad}})
    assert response.status_code == 400
    assert response.json()["code"] == "VALIDATION"
    assert not Question.objects.exists()


def test_local_offer_accepts_text_or_image_only(api: Api) -> None:
    local = {**BODY, "placement": "local"}
    photo = {**VIDEO, "kind": "image"}
    del photo["seconds"]
    for invalid in (VIDEO, {**photo, "description": "a" * 161}):
        assert api.call("POST", URL, {**local, "creative": invalid}).status_code == 400
    for allowed in ({"kind": "text"}, photo):
        assert api.call("POST", URL, {**local, "creative": allowed}).status_code == 201
    assert Question.objects.count() == 2
