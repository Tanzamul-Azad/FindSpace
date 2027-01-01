"""Explicit opt-in benchmark. Run this file with pytest -s, outside normal test discovery."""

from math import ceil
from statistics import median
from time import perf_counter
from typing import Any

import pytest
from django.db import connection
from django.utils import timezone
from psycopg import sql

from conftest import MakeListing
from modules.discovery import insights, services
from modules.discovery.models import DiscoverableUnit
from modules.discovery.query import Query


@pytest.mark.django_db
@pytest.mark.parametrize("size", [1_000, 10_000, 100_000])
def test_summary_at_scale(
    size: int, make_listing: MakeListing, django_assert_num_queries: Any
) -> None:
    """Amplify four generated listings on a transaction-scoped test table only."""
    assert str(connection.settings_dict["NAME"]).startswith("test_")
    assert not DiscoverableUnit.objects.exists()
    make_listing(features=["wifi"])
    make_listing(category="room")
    make_listing(rent=9500, features=["wifi"])
    make_listing(service_charge=None, features=["wifi"])
    now = timezone.now()
    columns = sql.SQL(", ").join(
        sql.Identifier(f.column)
        for f in DiscoverableUnit._meta.concrete_fields
        if not f.primary_key
    )
    with connection.cursor() as cursor:
        cursor.execute(
            "CREATE TEMP TABLE discoverable_units "
            "(LIKE public.discoverable_units INCLUDING ALL) ON COMMIT DROP"
        )
        # Only column names from the model enter SQL. Force writes to the temporary schema.
        cursor.execute(
            sql.SQL("""INSERT INTO pg_temp.discoverable_units (public_id, {columns})
                SELECT 't-scale-' || n, {columns}
                FROM generate_series(1, %s) n
                JOIN (SELECT row_number() OVER (ORDER BY public_id) AS row_num, *
                      FROM public.discoverable_units) seed ON (n - 1) %% 4 + 1 = row_num""")
            .format(columns=columns)
            .as_string(connection.connection),
            [size],
        )
        cursor.execute("ANALYZE pg_temp.discoverable_units")
    assert DiscoverableUnit.objects.count() == size
    cases = [
        ("all", Query(), size),
        ("budget", Query(max_monthly=8500), size // 2),
        ("seat+wifi", Query(categories=("seat",), max_monthly=8500, features=("wifi",)), size // 4),
    ]
    for label, query, expected in cases:
        with django_assert_num_queries(2):
            baseline = services.summary(query, now)
        assert sum(baseline.availability.values()) == expected
        assert sum(marker.count for marker in baseline.blocks) == expected
        durations = []
        for _ in range(20):
            start = perf_counter()
            result = services.summary(query, now)
            durations.append((perf_counter() - start) * 1000)
            assert result == baseline
        p95 = sorted(durations)[ceil(len(durations) * 0.95) - 1]
        print(f"{size} {label} p50={median(durations):.2f}ms p95={p95:.2f}ms")
    # Operator diagnostics have a separate budget, off the renter request path.
    start = perf_counter()
    with django_assert_num_queries(2):
        matches = insights.recommendations(
            insights.population(now),
            Query(categories=("seat",), max_monthly=8500),
            now,
            prefer=["wifi"],
            family=False,
            limit=5,
        )
    assert matches["eligible"] == size // 4
    assert len(matches["matches"]) == 5
    assert all(row["points"]["wifi"] == 4 for row in matches["matches"])
    print(f"{size} staff ranking + facets {(perf_counter() - start) * 1000:.2f}ms")
