import pytest
from django.utils import timezone

from conftest import MakeListing
from modules.ai import rules
from modules.ai.tests.test_rules import ask

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    ("text", "keep"),
    [
        ("remove lift", "wifi"),
        ("wifi lagbe na", "lift"),
        ("লিফট বাদ", "wifi"),
        ("without wi-fi", "lift"),
    ],
)
def test_one_correction_keeps_every_other_preference(
    text: str, keep: str, make_listing: MakeListing
) -> None:
    make_listing()
    reply = rules.answer(ask(text, params="type=seat&max=7000&has=lift,wifi"), timezone.now())
    assert reply.search
    assert dict_from(reply.search.params) == {"type": "seat", "max": "7000", "has": keep}


def dict_from(address: str) -> dict[str, str]:
    from urllib.parse import parse_qsl

    return dict(parse_qsl(address))


@pytest.mark.parametrize(
    ("text", "topic"),
    [
        ("how much advance for this one?", "choose_home"),
        ("তৃতীয়টা", "choose_home"),
        ("room near NSU or EWU", "choose_landmark"),
    ],
)
def test_clarify_before_choosing(text: str, topic: str, make_listing: MakeListing) -> None:
    make_listing()
    reply = rules.answer(ask(text, shown=("a", "b")), timezone.now())
    assert reply.topic == topic
    assert not reply.places
    assert not reply.go


def test_deictic_room_is_a_home_not_a_fresh_search(make_listing: MakeListing) -> None:
    make_listing(public_id="home", category="room")
    now = timezone.now()
    here = rules.answer(ask("How much advance for this room?", listing="home"), now)
    assert here.topic == "advance"
    assert [p["id"] for p in here.places] == ["home"]
    ambiguous = rules.answer(ask("how much advance for this room?", shown=("home", "other")), now)
    assert ambiguous.topic == "choose_home"
    floor = rules.answer(ask("second floor", shown=("other", "home")), now)
    assert not floor.places
    assert floor.topic != "choose_home"
    assert (
        rules.answer(ask("first or second one", shown=("home", "other")), now).topic
        == "choose_home"
    )
