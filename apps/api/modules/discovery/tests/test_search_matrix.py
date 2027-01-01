"""Independent reference for cards, marker anchors and relaxed filter counts."""

from dataclasses import replace
from datetime import timedelta
from itertools import product
from typing import Literal

import pytest
from django.utils import timezone

from conftest import MakeListing
from modules.discovery import services
from modules.discovery.models import DiscoverableUnit
from modules.discovery.query import Query


def _matches(q: Query, u: DiscoverableUnit) -> bool:
    return (
        (not q.categories or u.category in q.categories)
        and (not q.areas or u.area in q.areas)
        and (not q.gender or u.gender == q.gender)
        and set(q.features).issubset(u.features)
        and (
            q.max_monthly is None
            or (
                u.monthly_total <= q.max_monthly and (q.include_unknown or not u.monthly_is_partial)
            )
        )
    )


def _relaxed(q: Query) -> dict[str, Query]:
    filters = {}
    if q.categories:
        filters["type"] = replace(q, categories=())
    if q.gender:
        filters["women"] = replace(q, gender=None)
    if q.areas:
        filters["area"] = replace(q, areas=())
    if q.features:
        filters["wifi"] = replace(q, features=())
    if q.max_monthly:
        filters["max"] = replace(q, max_monthly=None)
    return filters


@pytest.mark.django_db
@pytest.mark.parametrize("sort", ["fresh", "price"])
@pytest.mark.parametrize("categories", [(), ("seat",), ("room",)])
def test_cards_map_and_totals_agree(
    make_listing: MakeListing, sort: Literal["fresh", "price"], categories: tuple[str, ...]
) -> None:
    now = timezone.now()
    today = timezone.localdate(now)
    for i in range(12):
        # Interleave duplicate prices and confirmation ties across blocks.
        make_listing(
            public_id=f"trial-{i:02d}",
            block="east-rampura" if i % 3 else "banasree-c",
            category="seat" if i % 2 else "room",
            gender="female" if i % 4 < 2 else "any",
            features=["wifi"] if i % 5 < 3 else [],
            confirmed_at=now - timedelta(hours=i % 3),
            available_from=today + timedelta(days=(0, 7, 8, -1)[i % 4]),
            rent=5500 if i % 4 == 0 else (6500 if i % 3 == 0 else 5000),
            service_charge=None if i % 4 == 0 else 500,
        )
    units = list(DiscoverableUnit.objects.all())
    assert len(units) == 12
    for area, wifi, budget, partial, women in product((True, False), repeat=5):
        q = Query(
            categories=categories,
            sort=sort,
            areas=("rampura",) if area else (),
            features=("wifi",) if wifi else (),
            max_monthly=6000 if budget else None,
            include_unknown=partial,
            gender="female" if women else None,
        )
        expected = sorted(
            (u for u in units if _matches(q, u)),
            key=lambda u: (
                u.monthly_total if sort == "price" else 0,
                -u.confirmed_at.timestamp(),
                u.pk,
            ),
        )
        page = services.search(q, now, 0, 2)
        assert page.total == len(expected), q
        assert page.hidden_by_unknown == sum(
            _matches(replace(q, include_unknown=True), u) for u in units
        ) - len(expected), q
        ids = [c["id"] for c in page.cards]
        while page.next_cursor:
            page = services.search(q, now, 0, 2, page.next_cursor)
            assert page.cards, q
            ids.extend(c["id"] for c in page.cards)
            assert len(ids) <= len(expected), q
        assert ids == [u.pk for u in expected], q
        summary = services.summary(q, now)
        assert summary.counts_without == {
            k: sum(_matches(loose, u) for u in units) for k, loose in _relaxed(q).items()
        }, q
        days = [(u.available_from - today).days for u in expected]
        assert summary.availability == {
            "today": sum(d <= 0 for d in days),
            "week": sum(0 < d <= 7 for d in days),
            "later": sum(d > 7 for d in days),
        }, q
        assert summary.oldest_confirmed_at == min(
            (u.confirmed_at for u in expected), default=None
        ), q
        assert sorted(b.block for b in summary.blocks) == sorted({u.block for u in expected}), q
        assert [b.first_index for b in summary.blocks] == sorted(
            b.first_index for b in summary.blocks
        )
        for b in summary.blocks:
            homes = [u for u in expected if u.block == b.block]
            best = min(homes, key=lambda u: (u.monthly_total, u.monthly_is_partial))
            assert b == services.BlockSummary(
                b.block,
                len(homes),
                best.monthly_total,
                best.monthly_is_partial,
                ids.index(best.pk),
                best.pk,
                max(u.confirmed_at for u in homes),
            ), q
