"""Private, expiring housing requests. Never give one account another person's data."""

from datetime import date, datetime, time, timedelta
from itertools import batched
from typing import Any

from django.db import transaction
from django.db.models import QuerySet
from django.utils import timezone

from common import locks
from common.problems import ApiProblem
from modules.discovery import services as discovery
from modules.geo import services as geo
from modules.identity import services as identity
from modules.inventory import services as inventory
from modules.messaging import services as messaging

from .models import HousingNeed


def _active(now: datetime) -> QuerySet[HousingNeed]:
    # Never bring back withdrawn consent from a lagging read replica.
    return HousingNeed.objects.using("default").filter(expires_at__gt=now)


@transaction.atomic
def forget(account: str) -> None:
    """Account deletion also removes expired requests, regardless of the preview switch."""
    locks.until_commit(f"housing-need:{account}")
    HousingNeed.objects.filter(account=account).delete()


@transaction.atomic
def replace(account: str, expected: int, data: dict[str, Any] | None, now: datetime) -> None:
    """A withdrawn or superseded request cannot be edited by a stale tab."""
    locks.until_commit(f"housing-need:{account}")
    if account not in identity.active_ids({account}):
        raise ApiProblem(401, "NOT_SIGNED_IN")
    current = _active(now).filter(account=account).values_list("pk", flat=True).first() or 0
    if expected != current:
        raise ApiProblem(409, "VERSION_CONFLICT", currentVersion=current)
    HousingNeed.objects.filter(account=account).delete()
    if data is None:
        return
    move_by: date = data["moveBy"]
    after_move = timezone.make_aware(datetime.combine(move_by + timedelta(days=1), time.min))
    HousingNeed.objects.create(
        account=account,
        area=data["area"],
        category=data["category"],
        max_monthly=data["maxMonthly"],
        move_by=move_by,
        owners=data["owners"],
        roommates=data["roommates"],
        expires_at=min(after_move, now + timedelta(days=14)),
    )


def _band(matches: QuerySet[HousingNeed], account: str) -> str | None:
    """A small cohort is indistinguishable from no matches. Each account counts once."""
    candidates = matches.exclude(account=account).values_list("account", flat=True)
    count = 0
    for batch in batched(candidates.iterator(chunk_size=50), 50, strict=False):
        count += len(identity.active_ids(set(batch)))
        if count >= 10:
            return "10+"
    return "3+" if count >= 3 else None


def _roommates(need: HousingNeed, now: datetime) -> str | None:
    if not need.roommates:
        return None
    # Symmetric test: the higher ceiling must be at most 120% of the lower one.
    week = timedelta(days=7)
    matches = _active(now).filter(
        roommates=True,
        area=need.area,
        category=need.category,
        move_by__range=(need.move_by - week, need.move_by + week),
        max_monthly__range=((need.max_monthly * 5 + 5) // 6, need.max_monthly * 6 // 5),
    )
    return _band(matches, need.account)


def _places(need: HousingNeed, now: datetime) -> list[str]:
    """Suggest from one page of fresh public inventory, with complete monthly bills only."""
    query = discovery.Query(
        categories=(need.category,),
        areas=(need.area,),
        max_monthly=need.max_monthly,
        available_by=need.move_by,
    )
    cards = discovery.search(query, now, 0, 24).cards
    own = set(inventory.ids_listed_by(need.account))
    return [c["id"] for c in cards if c["gender"] == "any" and c["id"] not in own][:6]


def own(account: str, now: datetime) -> dict[str, Any]:
    need = _active(now).filter(account=account).first()
    if need is None:
        return {"need": None, "roommateBand": None, "places": []}
    return {
        "need": {
            "area": need.area,
            "category": need.category,
            "maxMonthly": need.max_monthly,
            "moveBy": need.move_by.isoformat(),
            "owners": need.owners,
            "roommates": need.roommates,
            "version": need.pk,
            "expiresAt": need.expires_at.isoformat(),
        },
        "roommateBand": _roommates(need, now),
        "places": _places(need, now),
    }


def demand(account: str, listing: str, now: datetime) -> str | None:
    """Owners can check only their own visible places. No arbitrary demographic filters."""
    vacancy = inventory.vacancy(listing)
    if vacancy is None or vacancy.lister != account:
        raise ApiProblem(404, "NOT_FOUND")
    card = discovery.card(listing, now)
    if card is None:
        raise ApiProblem(404, "NOT_FOUND")
    block = geo.block(card["block"])
    costs = (card["rent"], card["serviceCharge"], card["utilitiesEstimate"])
    if block is None or card["gender"] != "any" or None in costs:
        return None
    matches = _active(now).filter(
        owners=True,
        area=block.area,
        category=card["category"],
        max_monthly__gte=sum(costs),
        move_by__gte=date.fromisoformat(card["availableFrom"]),
    )
    return _band(matches, account)


def portfolio(account: str, now: datetime) -> dict[str, Any]:
    """Private preview of own inventory and visits. No scores or public review publication."""
    listed = inventory.ids_listed_by(account)
    shown = discovery.shown_ids(listed, now)
    attended = messaging.attended_places(account, now)
    visible = discovery.shown_ids(attended, now)
    return {
        "listed": len(listed),
        "visible": len(shown),
        "visits": messaging.owner_visit_slots(account, shown, now),
        "reviewable": [place for place in attended if place in visible and place not in shown],
    }
