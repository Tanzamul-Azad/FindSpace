"""Read-only staff analysis. No public ranking changes or automated enforcement."""

from datetime import datetime, timedelta
from typing import Any

from django.conf import settings
from django.contrib.postgres.fields import ArrayField
from django.db.models import (
    Aggregate,
    Case,
    Count,
    Expression,
    F,
    FloatField,
    Q,
    QuerySet,
    Value,
    When,
)

from .fresh import fresh
from .models import DiscoverableUnit
from .params import CATEGORIES, FEATURES
from .query import Query
from .services import _conditions

MIN_LISTERS = 5


class _Quartiles(Aggregate):
    """One ordered-set aggregate per cohort. PostgreSQL also supports FILTER here."""

    template = "PERCENTILE_CONT(ARRAY[0.25,0.5,0.75]) WITHIN GROUP (ORDER BY %(expressions)s)"
    output_field = ArrayField(FloatField())


def population(now: datetime, samples_only: bool = False) -> QuerySet[DiscoverableUnit]:
    rows = fresh(now).using("default")
    sample = Q(public_id__startswith="s-")
    if samples_only:
        if settings.SITE_STAGE != "preview":
            raise ValueError("Samples are available in preview only.")
        return rows.filter(sample)
    return rows.exclude(sample)


def _cohorts(rows: QuerySet[DiscoverableUnit]) -> dict[tuple[str, str], dict[str, Any]]:
    complete = Q(monthly_is_partial=False, monthly_total__gt=0) & ~Q(lister="")
    groups = rows.values("area", "category").annotate(
        visible=Count("pk"),
        blocks=Count("block", distinct=True),
        family_flats=Count("pk", filter=Q(category="flat", detail__suits__contains=["family"])),
        complete=Count("pk", filter=complete),
        listers=Count("lister", distinct=True, filter=complete),
        cuts=_Quartiles("monthly_total", filter=complete),
    )
    return {(row["area"], row["category"]): row for row in groups}


def coverage(
    rows: QuerySet[DiscoverableUnit], areas: set[str], categories: tuple[str, ...] = CATEGORIES
) -> list[dict[str, Any]]:
    """Include empty catalogue cells and suppress thin local markets without a city fallback."""
    groups = _cohorts(rows.filter(area__in=areas, category__in=categories))
    results = []
    for area in sorted(areas):
        for category in categories:
            group = groups.get((area, category), {})
            complete, listers = group.get("complete", 0), group.get("listers", 0)
            band = None
            if complete >= max(30, settings.RENT_GUIDE_MIN) and listers >= MIN_LISTERS:
                low, median, high = (round(cost / 100) * 100 for cost in group["cuts"])
                band = {"p25": low, "median": median, "p75": high}
            results.append(
                {
                    "area": area,
                    "category": category,
                    "visible": group.get("visible", 0),
                    "covered_blocks": group.get("blocks", 0),
                    "family_flats": group.get("family_flats", 0),
                    "complete": complete,
                    "listers": listers,
                    "monthly_asking_bdt": band,
                }
            )
    return results


def review(rows: QuerySet[DiscoverableUnit], target: str) -> dict[str, Any]:
    """Look for evidence to inspect. Reused URLs can be legitimate shared building photos."""
    unit = (
        rows.filter(pk=target)
        .exclude(lister="")
        .only("area", "category", "lister", "monthly_is_partial", "monthly_total", "card")
        .first()
    )
    if not unit:
        raise ValueError("No eligible target in this population.")
    others = rows.exclude(lister__in=[unit.lister, ""]).exclude(pk=target)
    comparison = coverage(others, {unit.area}, (unit.category,))[0]
    signals = []
    photo = unit.card.get("photoUrl")
    if isinstance(photo, str) and photo.strip() and others.filter(card__photoUrl=photo).exists():
        signals.append("cover_url_shared_across_listers")
    band = comparison["monthly_asking_bdt"]
    if band and not unit.monthly_is_partial:
        spread = band["p75"] - band["p25"]
        if spread > 0 and unit.monthly_total < band["p25"] - 1.5 * spread:
            signals.append("low_monthly_total")
    return {"target": target, "other_listers": comparison, "review_signals": signals}


def recommendations(
    rows: QuerySet[DiscoverableUnit],
    query: Query,
    now: datetime,
    *,
    prefer: list[str],
    family: bool,
    limit: int,
) -> dict[str, Any]:
    """Keep budget, travel and eligibility strict. A soft match wins over all tie-breakers."""
    matches = rows.filter(_conditions(query, query.include_unknown))
    if family:
        matches = matches.filter(category="flat", detail__suits__contains=["family"])
    # Offer optional refinements only from the eligible set. Never silently apply them.
    candidates = sorted(set(FEATURES).difference(prefer, query.features))
    counts = matches.aggregate(
        total=Count("pk"),
        **{key: Count("pk", filter=Q(features__contains=[key])) for key in candidates},
    )
    total = counts.pop("total")
    suggestions = [
        {"feature": key, "available": counts[key]}
        for key in sorted(candidates, key=lambda key: (-counts[key], key))
        if 2 <= counts[key] < total
    ]
    reasons = {
        "recent_72h": Q(confirmed_at__gte=now - timedelta(hours=72)),
        "complete_monthly": Q(monthly_is_partial=False),
        "reply_within_day": Q(
            detail__lister__repliesWithinHours__gte=0,
            detail__lister__repliesWithinHours__lte=24,
        ),
    }
    weights = dict.fromkeys(reasons, 1)
    for feature in sorted(set(prefer)):
        reasons[feature] = Q(features__contains=[feature])
        weights[feature] = 4
    score: Expression = Value(0)
    for key in reasons:
        score = score + F(key)
    ranked_rows = matches.annotate(
        **{
            key: Case(When(condition, then=weights[key]), default=0)
            for key, condition in reasons.items()
        }
    ).annotate(score=score)
    top = ranked_rows.order_by("-score", "-confirmed_at", "public_id").values(
        "public_id", "score", *reasons
    )[:limit]
    results = [
        {
            "listing": row["public_id"],
            "score": row["score"],
            "points": {key: row[key] for key in reasons if row[key]},
        }
        for row in top
    ]
    return {"eligible": total, "suggestions": suggestions, "matches": results}
