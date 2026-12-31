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
    assert captured.captured_queries[-1]["sql"].upper().count("SELECT") == 1


@pytest.mark.parametrize("area", ["rampura", "uttara"])
def test_area_and_other_filters_do_not_shadow_the_area_column(
    make_listing: MakeListing, area: str, django_assert_num_queries: Any
) -> None:
    make_listing(features=["wifi"])
    make_listing(category="room", features=["wifi"])
    make_listing()
    query = Query(areas=(area,), categories=("seat",), features=("wifi",), max_monthly=6500)
    with django_assert_num_queries(2):
        summary = services.summary(query, timezone.now())
    in_area = int(area == "rampura")
    assert summary.counts_without == {
        "area": 1,
        "type": 2 * in_area,
        "max": in_area,
        "wifi": 2 * in_area,
    }
