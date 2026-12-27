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
