"""Offer comparable, currently searchable listings using public block centres only."""

from datetime import datetime
from typing import Any

from django.db.models import Case, F, IntegerField, Value, When
from django.db.models.functions import Abs

from modules.geo import services as geo
from modules.inventory import services as inventory

from .fresh import fresh


def alternatives(public_id: str, now: datetime) -> dict[str, Any]:
    shown = fresh(now)
    current = (
        shown.filter(pk=public_id)
        .values_list("category", "block", "gender", "monthly_total")
        .first()
    )
    if current:
        category, block, gender, monthly = current
    else:
        hint = inventory.rented_hint(public_id)
        if not hint:
            return {"rented": False, "results": []}
        category, block, gender, monthly = hint.category, hint.block, hint.gender, hint.monthly
    source = geo.block(block)
    if not source:
        return {"rented": False, "results": []}
    # Dhaka's latitude. Bucket by approximate distance rather than implying door-to-door precision.
    distances: dict[str, int] = {}
    for area in geo.areas():
        for target in area.blocks:
            km = (
                (111 * (target.lat - source.lat)) ** 2 + (102 * (target.lng - source.lng)) ** 2
            ) ** 0.5
            if km <= 5:
                distances[target.slug] = 0 if target.slug == block else 1 + int(km)
    candidates = (
        shown.exclude(pk=public_id)
        .filter(
            category=category,
            block__in=distances,
            gender__in={gender, "any"},
            monthly_total__lte=monthly + monthly // 4,
        )
        .annotate(
            distance_band=Case(
                *(When(block=key, then=Value(value)) for key, value in distances.items()),
                default=Value(7),
                output_field=IntegerField(),
            ),
            over_budget=Case(When(monthly_total__gt=monthly, then=Value(1)), default=Value(0)),
            price_gap=Abs(F("monthly_total") - Value(monthly)),
        )
        .order_by(
            "over_budget", "monthly_is_partial", "distance_band", "price_gap", "-confirmed_at", "pk"
        )
    )
    return {
        "rented": current is None,
        "results": list(candidates.values_list("card", flat=True)[:3]),
    }
