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


@pytest.mark.parametrize(
    ("question", "choice", "expected", "home"),
    [
        ("How much advance for this one?", "The second one", "advance", "b"),
        ("মাসে মোট কত?", "প্রথমটা", "total", "a"),
        ("এটা কি এখনো খালি?", "দ্বিতীয়টা", "fresh", "b"),
        ("How much advance?", "Monthly cost for the second one", "total", "b"),
    ],
)
def test_a_clarification_keeps_the_request_but_an_explicit_question_wins(
    make_listing: MakeListing, question: str, choice: str, expected: str, home: str
) -> None:
    from modules.ai.reply import Ask, Turn

    make_listing(public_id="a")
    make_listing(public_id="b")
    now = timezone.now()
    first = ask(question, shown=("a", "b"))
    assert rules.answer(first, now).topic == "choose_home"
    selected = Ask(
        (*first.turns, Turn("assistant", "Which home?"), Turn("person", choice)),
        "en",
        shown=first.shown,
    )
    response = rules.answer(selected, now)
    assert response.topic == expected
    assert [card["id"] for card in response.places] == [home]


def test_follow_up_rechecks_the_only_home_and_never_invents_a_replacement(
    make_listing: MakeListing,
) -> None:
    make_listing(public_id="home")
    now = timezone.now()
    assert rules.answer(ask("মাসে কত?", shown=("home",)), now).places[0]["id"] == "home"
    gone = rules.answer(ask("How much advance?", shown=("unavailable",)), now)
    assert gone.topic == "gone"
    assert not gone.places
    # A subject with no previous request must never acquire one by accident.
    assert rules.answer(ask("The first one", shown=("home",)), now).topic == "place"
    assert rules.answer(ask("What is an advance?", shown=("home",)), now).places == []


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("Monthly total for this one?", "total"),
        ("এটার মাসিক খরচ কত?", "total"),
        ("এটা কি এখনো খালি?", "fresh"),
        ("Is listing on FindSpace free?", "fees"),
        ("ফাইন্ডস্পেসে পোস্ট কি ফ্রি?", "fees"),
        ("How do business ads work?", "advertise"),
        ("ব্যবসার বিজ্ঞাপন কীভাবে দেব?", "advertise"),
    ],
)
def test_bilingual_action_labels_work_as_plain_questions(
    make_listing: MakeListing, question: str, expected: str
) -> None:
    make_listing(public_id="shown")
    response = rules.answer(ask(question, shown=("shown",)), timezone.now())
    assert response.topic == expected
