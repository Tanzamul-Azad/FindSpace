"""The verification module's public interface. Other modules call these, never the models."""

from collections import defaultdict
from collections.abc import Iterable
from datetime import datetime, timedelta

from django.db import transaction
from django.db.models import Count, Subquery

from common import events

from .models import Check, CheckKind

__all__ = ["CheckKind"]


def checks_for(listing: str) -> list[tuple[str, datetime]]:
    """Passed checks on one listing, oldest first: (kind, when)."""
    return [(c.kind, c.checked_at) for c in Check.objects.filter(listing=listing)]


def checks_by_listing(listings: Iterable[str]) -> dict[str, list[tuple[str, datetime]]]:
    found: defaultdict[str, list[tuple[str, datetime]]] = defaultdict(list)
    for check in Check.objects.filter(listing__in=list(listings)):
        found[check.listing].append((check.kind, check.checked_at))
    return dict(found)


@transaction.atomic
def record_check(listing: str, kind: str, passed: bool, at: datetime) -> None:
    """A check staff made: record it with its date, or take back one that no longer holds."""
    if passed:
        Check.objects.update_or_create(listing=listing, kind=kind, defaults={"checked_at": at})
    else:
        Check.objects.filter(listing=listing, kind=kind).delete()
    events.publish(events.CHECKS_CHANGED, listing)


@transaction.atomic
def replace_checks(listing: str, checks: Iterable[tuple[str, datetime]]) -> None:
    Check.objects.filter(listing=listing).delete()
    Check.objects.bulk_create(
        Check(listing=listing, kind=kind, checked_at=at) for kind, at in checks
    )
    events.publish(events.CHECKS_CHANGED, listing)


REQUIRED = frozenset({"site_visit", "owner_permission", "photos_on_site"})
RECHECK = timedelta(days=90)


def in_window(checks: list[tuple[str, datetime]], now: datetime) -> list[tuple[str, datetime]]:
    return [(kind, at) for kind, at in checks if now - RECHECK < at <= now]


def deadline(checks: list[tuple[str, datetime]]) -> datetime | None:
    dates = {kind: at for kind, at in checks if kind in REQUIRED}
    return min(dates.values()) + RECHECK if dates.keys() == REQUIRED else None


def covered(now: datetime) -> Subquery:
    rows = (
        Check.objects.filter(kind__in=REQUIRED, checked_at__gt=now - RECHECK, checked_at__lte=now)
        .order_by()
        .values("listing")
        .annotate(n=Count("kind"))
        .filter(n=len(REQUIRED))
    )
    return Subquery(rows.values("listing"))
