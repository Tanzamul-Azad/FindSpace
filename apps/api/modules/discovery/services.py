"""Search over the public projection, and keeping that projection current."""

from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from typing import Any

from django.conf import settings
from django.db import connections
from django.db.models import Count, Min, Q, QuerySet, Window
from django.db.models.functions import RowNumber
from django.utils import timezone
from psycopg import sql

from common import events, paging
from modules.geo import services as geo
from modules.identity import services as identity
from modules.inventory import services as inventory
from modules.verification import services as verification

from .cache import projection_changed
from .describe import Described as Described
from .describe import understand as understand
from .fresh import fresh
from .models import DiscoverableUnit
from .params import CATEGORIES as CATEGORIES
from .params import FEATURES as FEATURES
from .params import known_params as known_params
from .params import read_query as read_query
from .query import NEAR_MINUTES
from .query import Query as Query
from .rent_guide import rent_guide as rent_guide

_RECENT = timedelta(hours=72)


def iso(moment: datetime) -> str:
    return moment.astimezone(UTC).isoformat().replace("+00:00", "Z")


# What decides whether a place suits a search.
_SUITS = (
    "category", "area", "gender", "monthly_total", "monthly_is_partial", "available_from",
    "features", "travel",
)  # fmt: skip


def _opens_to_more(before: DiscoverableUnit | None, after: DiscoverableUnit) -> bool:
    """Whether the place may now suit someone it did not a moment ago: it is new, back after a
    silence, or something people filter by has changed. A plain "still vacant" changes nothing."""
    if before is None:
        return True
    if before.confirmed_at < after.confirmed_at - settings.LISTING_CONFIRM_WINDOW:
        return True
    return any(getattr(before, name) != getattr(after, name) for name in _SUITS)


def refresh(public_id: str) -> None:
    """Rewrite or remove one place's row. Subscribed to inventory and verification events."""
    facts = inventory.public_facts(public_id)
    block = geo.block(facts.block) if facts else None
    lister = identity.lister(facts.lister) if facts and facts.lister else None
    if (
        facts is None
        or not facts.listed
        or facts.confirmed_at is None
        or block is None
        or lister is None
    ):
        if DiscoverableUnit.objects.filter(public_id=public_id).delete()[0]:
            projection_changed()
            events.publish(events.PLACE_CLOSED, public_id)
        return
    monthly_is_partial = facts.service_charge is None or facts.utilities_estimate is None
    first = facts.commutes[0]
    card: dict[str, Any] = {
        "id": facts.public_id,
        "category": facts.category,
        "block": facts.block,
        "gender": facts.gender,
        "rent": facts.rent,
        "serviceCharge": facts.service_charge,
        "utilitiesEstimate": facts.utilities_estimate,
        "advanceMonths": facts.advance_months,
        "availableFrom": facts.available_from.isoformat(),
        "commute": {
            "minutes": first.minutes,
            "to": first.to,
            "mode": first.mode,
            "source": first.source,
        },
        "features": list(facts.features),
        "photoUrl": facts.photos[0].url,
        "photoCount": len(facts.photos),
        "confirmedAt": iso(facts.confirmed_at),
        "checks": [{"kind": kind, "at": iso(at)} for kind, at in facts.checks],
    }
    detail: dict[str, Any] = {
        "photos": [{"url": photo.url, "kind": photo.kind} for photo in facts.photos],
        "floor": facts.floor,
        "floors": facts.floors,
        "bathroom": facts.bathroom,
        "roomShare": facts.room_share,
        "sizeSqft": facts.size_sqft,
        "availableFrom": facts.available_from.isoformat(),
        "minStayMonths": facts.min_stay_months,
        "gateClosesAt": facts.gate_closes_at.strftime("%H:%M") if facts.gate_closes_at else None,
        "rules": list(facts.rules),
        "suits": list(facts.suits),
        "amenities": list(facts.amenities),
        "calls": facts.calls and lister.has_phone,
        "whatsapp": facts.whatsapp and lister.has_phone,
        "lister": {
            "kind": facts.lister_kind,
            "firstName": {"bn": lister.first_name_bn, "en": lister.first_name_en},
            "avatarPath": lister.avatar_path,
            "sinceYear": lister.since_year,
            "repliesWithinHours": lister.replies_within_hours,
        },
        "commutes": [
            {
                "to": commute.to,
                "minutes": commute.minutes,
                "mode": commute.mode,
                "source": commute.source,
            }
            for commute in facts.commutes
        ],
    }
    # A replica can still show the previous vacancy. Alert decisions must
    # compare against the same database as the write.
    before = (
        DiscoverableUnit.objects.using("default")
        .filter(public_id=public_id)
        .only("confirmed_at", *_SUITS)
        .first()
    )
    unit, _ = DiscoverableUnit.objects.update_or_create(
        public_id=public_id,
        defaults={
            "category": facts.category,
            "area": block.area,
            "block": facts.block,
            "gender": facts.gender,
            "monthly_total": facts.rent
            + (facts.service_charge or 0)
            + (facts.utilities_estimate or 0),
            "monthly_is_partial": monthly_is_partial,
            "available_from": facts.available_from,
            "features": list(facts.features),
            "confirmed_at": facts.confirmed_at,
            "consent_until": facts.consent_until,
            "evidence_until": verification.deadline(list(facts.checks)),
            "travel": {commute.to: commute.minutes for commute in facts.commutes},
            "card": card,
            "detail": detail,
            "lister": facts.lister,
        },
    )
    projection_changed()
    if _opens_to_more(before, unit):
        events.publish(events.PLACE_OPENED, public_id)


def refresh_lister(lister: str) -> None:
    """A lister's public name changed: rewrite each of their places."""
    for public_id in inventory.ids_listed_by(lister):
        refresh(public_id)


def rebuild() -> int:
    """Refresh every listing, for deploys and repairs. Returns how many places are listed."""
    public_ids = inventory.public_ids()
    for public_id in public_ids:
        refresh(public_id)
    DiscoverableUnit.objects.exclude(public_id__in=public_ids).delete()
    return DiscoverableUnit.objects.using("default").count()


@dataclass(frozen=True)
class Page:
    cards: list[dict[str, Any]]
    total: int
    hidden_by_unknown: int
    next_cursor: str | None = None


def _conditions(query: Query, include_unknown: bool) -> Q:
    matches = Q()
    if query.categories:
        matches &= Q(category__in=query.categories)
    if query.areas:
        matches &= Q(area__in=query.areas)
    if query.near:
        matches &= Q(**{f"travel__{query.near}__lte": NEAR_MINUTES})
    if query.max_monthly is not None:
        matches &= Q(monthly_total__lte=query.max_monthly)
        # A lower bound under budget may still be over it: left out unless asked for.
        if not include_unknown:
            matches &= Q(monthly_is_partial=False)
    if query.gender:
        suits: list[str] = [query.gender] if query.gender_only else [query.gender, "any"]
        matches &= Q(gender__in=suits)
    if query.available_by:
        matches &= Q(available_from__lte=query.available_by)
    if query.features:
        matches &= Q(features__contains=list(query.features))
    return matches


def _matching(query: Query, now: datetime, include_unknown: bool) -> QuerySet[DiscoverableUnit]:
    return fresh(now).filter(_conditions(query, include_unknown))


def _ordered(query: Query, now: datetime) -> QuerySet[DiscoverableUnit]:
    order = (
        ["monthly_total", "-confirmed_at", "public_id"]
        if query.sort == "price"
        else ["-confirmed_at", "public_id"]
    )
    return _matching(query, now, query.include_unknown).order_by(*order)


def housing_suggestions(query: Query, viewer: str, now: datetime) -> list[str]:
    """Match before limiting. Read only public IDs, never a page of unrelated cards."""
    return list(
        _ordered(query, now)
        .using("default")
        .filter(gender="any", monthly_is_partial=False)
        .exclude(lister=viewer)
        .values_list("public_id", flat=True)[:6]
    )


def search(query: Query, now: datetime, offset: int, limit: int, after: str | None = None) -> Page:
    units = _ordered(query, now)
    hidden = 0
    if query.max_monthly is not None and not query.include_unknown:
        totals = _matching(query, now, include_unknown=True).aggregate(
            known=Count("pk", filter=Q(monthly_is_partial=False)),
            partial=Count("pk", filter=Q(monthly_is_partial=True)),
        )
        total, hidden = totals["known"], totals["partial"]
    else:
        total = units.count()
    # Carry the actual boundary, not a reference to a listing which might have closed.
    scope = f"search:{query!r}"
    if after is not None:
        price, stamp, pk = paging.position(scope, after)
        confirmed = datetime.fromisoformat(stamp)
        later = Q(confirmed_at__lt=confirmed) | Q(confirmed_at=confirmed, pk__gt=pk)
        if query.sort == "price":
            later = Q(monthly_total__gt=price) | (Q(monthly_total=price) & later)
        units = units.filter(later)
        offset = 0
    if offset >= total:
        return Page(cards=[], total=total, hidden_by_unknown=hidden, next_cursor=None)
    fields = ["card", "monthly_total", "confirmed_at", "pk"]
    if query.near:
        fields.append("detail__commutes")
    rows = list(units.values_list(*fields)[offset : offset + limit + 1])
    more = len(rows) > limit
    rows = rows[:limit]
    cards = [
        {**row[0], "commute": next(trip for trip in row[4] if trip["to"] == query.near)}
        if query.near
        else row[0]
        for row in rows
    ]
    token = None
    if more and rows:
        _, cost, at, key = rows[-1][:4]
        token = paging.cursor(scope, cost, iso(at), key)
    return Page(cards=cards, total=total, hidden_by_unknown=hidden, next_cursor=token)


@dataclass
class BlockSummary:
    """The matching places in one block, for its map marker."""

    block: str
    count: int
    monthly: int
    """The cheapest monthly total in the block."""
    monthly_is_partial: bool
    """Every place at that price has an unknown part, so the price is a lower bound."""
    first_index: int
    """Position of the cheapest matching place in the block."""
    first_id: str
    confirmed_at: datetime
    """When an owner in the block last said a place is vacant."""


@dataclass(frozen=True)
class Summary:
    blocks: list[BlockSummary]
    oldest_confirmed_at: datetime | None
    availability: dict[str, int]
    counts_without: dict[str, int]
    """For each filter in use: how many places match without it."""


def _without_each(query: Query) -> dict[str, Query]:
    loosened: dict[str, Query] = {}
    if query.categories:
        loosened["type"] = replace(query, categories=())
    if query.areas:
        loosened["area"] = replace(query, areas=())
    if query.near:
        loosened["near"] = replace(query, near=None)
    if query.max_monthly is not None:
        loosened["max"] = replace(query, max_monthly=None)
    if query.gender:
        loosened["women" if query.gender == "female" else "men"] = replace(query, gender=None)
    if query.available_by:
        loosened["by"] = replace(query, available_by=None)
    for feature in query.features:
        rest = tuple(other for other in query.features if other != feature)
        loosened[feature] = replace(query, features=rest)
    return loosened


def _markers(units: QuerySet[DiscoverableUnit]) -> list[BlockSummary]:
    """Rank the filtered rows once, then reduce them to one marker per block."""
    order = [str(key) for key in units.query.order_by]
    ranked = (
        units.order_by()
        .annotate(position=Window(RowNumber(), order_by=order))
        .values(
            "block", "monthly_total", "monthly_is_partial", "public_id", "confirmed_at", "position"
        )
    )
    # PostgreSQL compares arrays left to right. Prefer the lowest price, then a complete
    # total at that price, then the first card in feed order. Its global position is unique.
    # Grouping the narrow projection avoids a second full sort and two partition windows.
    connection = connections[units.db]
    projection, params = ranked.query.get_compiler(connection=connection).as_sql()
    statement = sql.SQL("""
        WITH ranked AS MATERIALIZED ({}), markers AS (
            SELECT block, COUNT(*) AS size, MAX(confirmed_at) AS newest,
                   MIN(ARRAY[monthly_total, monthly_is_partial::integer, position]) AS choice
            FROM ranked GROUP BY block
        )
        SELECT ranked.block, markers.size, monthly_total, monthly_is_partial,
               position - 1, public_id, markers.newest
        FROM markers JOIN ranked ON ranked.position = markers.choice[3]
        ORDER BY ranked.position
    """).format(sql.SQL(projection))
    with connection.cursor() as cursor:
        # Only the ORM-generated statement is composed. All filter values stay bound.
        cursor.execute(statement.as_string(connection.connection), params)
        return [BlockSummary(*row) for row in cursor]


def summary(query: Query, now: datetime) -> Summary:
    """What a results page shows about all its matches at once: map markers, freshness, and
    which filter to drop when the list runs short."""
    today = timezone.localdate(now)
    # The relaxed counts already scan the fresh set. Compute availability in
    # that same statement so all totals use one snapshot and one round trip.
    matches = _conditions(query, query.include_unknown)
    week_end = today + timedelta(days=7)
    loose_filters = _without_each(query)
    rows = fresh(now)
    database = rows.db
    totals = rows.using(database).aggregate(
        oldest=Min("confirmed_at", filter=matches or None),
        today=Count("pk", filter=matches & Q(available_from__lte=today)),
        week=Count(
            "pk", filter=matches & Q(available_from__gt=today, available_from__lte=week_end)
        ),
        later=Count("pk", filter=matches & Q(available_from__gt=week_end)),
        **{
            f"without_{key}": Count("pk", filter=_conditions(loose, loose.include_unknown) or None)
            for key, loose in loose_filters.items()
        },
    )
    oldest = totals.pop("oldest")
    counts = {key: totals.pop(f"without_{key}") for key in loose_filters}
    if oldest is None:
        return Summary([], None, totals, counts)
    blocks = _markers(_ordered(query, now).using(database))
    return Summary(blocks, oldest, totals, counts)


def count(query: Query, now: datetime) -> int:
    """How many places a search finds, for the filter sheet as its choices change."""
    return _matching(query, now, query.include_unknown).count()


def active_count(now: datetime, *, include_samples: bool = True) -> tuple[int, int]:
    """(places renters can see, how many of them were confirmed in the last 72 hours)."""
    units = fresh(now).filter(available_from__lte=timezone.localdate(now))
    if not include_samples:
        units = units.using("default").exclude(public_id__startswith="s-")
    counts = units.aggregate(
        total=Count("pk"), recent=Count("pk", filter=Q(confirmed_at__gte=now - _RECENT))
    )
    return counts["total"], counts["recent"]


def detail(public_id: str, now: datetime) -> dict[str, Any] | None:
    """The public detail of a place search would show, or None."""
    row = fresh(now).filter(public_id=public_id).values_list("card", "detail").first()
    return {**row[0], **row[1]} if row else None


def card(public_id: str, now: datetime) -> dict[str, Any] | None:
    """The card of a place search would show, or None."""
    return fresh(now).filter(public_id=public_id).values_list("card", flat=True).first()


def cards(public_ids: list[str], now: datetime) -> list[dict[str, Any]]:
    """Fetch only currently visible cards, deduplicated in the order the renter saw."""
    found = dict(fresh(now).filter(public_id__in=public_ids).values_list("public_id", "card"))
    return [found[pid] for pid in dict.fromkeys(public_ids) if pid in found]


def details(public_ids: list[str], now: datetime) -> list[dict[str, Any]]:
    """The public details of those places still shown, in the order asked."""
    rows = fresh(now).filter(public_id__in=public_ids).values_list("pk", "card", "detail")
    found = {pk: {**card, **detail} for pk, card, detail in rows}
    return [found[i] for i in public_ids if i in found]


def shown_ids(ids: list[str], now: datetime) -> set[str]:
    return set(fresh(now).filter(public_id__in=ids).values_list("public_id", flat=True))


def is_shown(public_id: str, now: datetime) -> bool:
    return fresh(now).filter(public_id=public_id).exists()


def countable_view(public_id: str, viewer: str | None, now: datetime) -> bool:
    return fresh(now).filter(pk=public_id).exclude(lister=viewer or "").exists()


def promoted(query: Query, now: datetime) -> list[dict[str, Any]]:
    from modules.commerce import services as commerce

    # Only intersect the same filtered, fresh public cards. Organic order and cursors are untouched.
    cards = (
        _matching(query, now, query.include_unknown)
        .filter(public_id__in=commerce.promoted_ids(now))
        .annotate(paid_until=commerce.sponsored_until(now))
        .filter(paid_until__isnull=False)
        .order_by("?")
        .values_list("card", "paid_until")[:4]
    )
    return [{"listing": card, "endsAt": end.isoformat()} for card, end in cards]
