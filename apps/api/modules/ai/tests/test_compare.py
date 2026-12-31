from datetime import timedelta
from typing import Any

import pytest
from django.utils import timezone

from conftest import MakeListing
from modules.discovery import services as discovery

from .. import rules
from ..reply import Ask, Turn

pytestmark = pytest.mark.django_db


def question(text: str, *shown: str) -> Ask:
    return Ask(turns=(Turn("person", text),), lang="en", shown=shown)


@pytest.mark.parametrize("text", ["Compare these homes", "এই বাসাগুলো তুলনা করুন", "tulona"])
def test_comparison_preserves_display_order_and_partial_costs(
    text: str, make_listing: MakeListing
) -> None:
    first = make_listing()
    other = make_listing(advance_months=None, service_charge=None)
    now = timezone.now()
    answer = rules.answer(question(text, other.public_id, first.public_id, other.public_id), now)
    assert answer.topic == "compare"
    assert [p["id"] for p in answer.places] == [other.public_id, first.public_id]
    assert answer.places[0]["advanceMonths"] is None
    assert "lister" not in answer.places[0]
    assert not rules.answer(question(text, first.public_id), now).places


def test_no_substitute_for_missing_home_and_no_unrequested_third(make_listing: MakeListing) -> None:
    ids = [make_listing().public_id for _ in range(3)]
    now = timezone.now()
    answer = rules.answer(question("compare first and third", *ids), now)
    assert [p["id"] for p in answer.places] == [ids[0], ids[2]]
    for when, shown in [(now, [ids[1], "unavailable"]), (now + timedelta(days=15), ids)]:
        reply = rules.answer(question("compare these homes", *shown), when)
        assert reply.topic == "gone"
        assert not reply.places


def test_comparison_loads_only_public_cards_once(
    make_listing: MakeListing, django_assert_num_queries: Any
) -> None:
    ids = [make_listing().public_id for _ in range(3)]
    with django_assert_num_queries(1):
        assert len(discovery.cards(ids, timezone.now())) == 3
