from typing import Any

import pytest
from django.utils import timezone

from conftest import MakeListing
from modules.discovery import services
from modules.discovery.query import Query

pytestmark = pytest.mark.django_db


def test_budget_page_uses_one_count_and_no_detail_payload(
    make_listing: MakeListing, django_assert_num_queries: Any
) -> None:
    make_listing()
    make_listing(utilities_estimate=None)
    now = timezone.now()
    with django_assert_num_queries(2) as captured:
        page = services.search(Query(max_monthly=6500), now, 0, 24)
    assert (page.total, page.hidden_by_unknown) == (1, 1)
    assert '"detail"' not in captured.captured_queries[-1]["sql"]
    with django_assert_num_queries(1):
        assert services.active_count(now) == (2, 2)


def test_relaxed_counts_use_one_pass_even_with_multiple_filters(
    make_listing: MakeListing, django_assert_num_queries: Any
) -> None:
    make_listing(features=["wifi"])
    make_listing(category="room", features=["wifi"])
    query = Query(categories=("seat",), features=("wifi",), max_monthly=6500)
    with django_assert_num_queries(2) as captured:
        summary = services.summary(query, timezone.now())
    assert summary.counts_without == {"type": 2, "wifi": 1, "max": 1}
    assert captured.captured_queries[0]["sql"].upper().count("SELECT") == 1


@pytest.mark.parametrize("area", ["rampura", "uttara"])
def test_area_and_other_filters_do_not_shadow_the_area_column(
    make_listing: MakeListing, area: str, django_assert_num_queries: Any
) -> None:
    make_listing(features=["wifi"])
    make_listing(category="room", features=["wifi"])
    make_listing()
    query = Query(areas=(area,), categories=("seat",), features=("wifi",), max_monthly=6500)
    in_area = int(area == "rampura")
    with django_assert_num_queries(1 + in_area):
        summary = services.summary(query, timezone.now())
    assert summary.counts_without == {
        "area": 1,
        "type": 2 * in_area,
        "max": in_area,
        "wifi": 2 * in_area,
    }


def test_empty_matches_skip_cards_and_map_but_keep_recovery_counts(
    make_listing: MakeListing, django_assert_num_queries: Any
) -> None:
    make_listing(utilities_estimate=None)
    query = Query(max_monthly=6500)
    now = timezone.now()
    with django_assert_num_queries(1):
        page = services.search(query, now, 0, 24)
    assert page.cards == []
    assert page.hidden_by_unknown == 1
    with django_assert_num_queries(1):
        result = services.summary(query, now)
    assert not result.blocks
    assert result.counts_without == {"max": 1}
    assert not any(result.availability.values())
    with django_assert_num_queries(1):
        beyond = services.search(Query(), now, 1, 24)
    assert beyond.total == 1
    assert not beyond.cards
