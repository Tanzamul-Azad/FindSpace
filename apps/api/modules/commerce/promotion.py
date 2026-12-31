"""One optional campaign per place at a time. A saved quote is never an entitlement."""

from typing import Any
from uuid import UUID

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from common import locks
from common.problems import ApiProblem
from modules.discovery import services as discovery
from modules.inventory import services as inventory

from . import checkout
from .models import Fee

VERSION = "boost-bdt-v1"
RATES = {3: 200, 7: 300}


def selling() -> bool:
    return settings.BOOST_OFFER == VERSION and checkout.start_date() is not None


def current(listing: str, account: str, *, lock: bool = False) -> Fee | None:
    rows = Fee.objects.filter(
        listing=listing, payer=account, days__gt=0, current=True
    ).select_related("receipt")
    if lock:
        rows = rows.select_for_update(of=("self",))
    return rows.first()


def status(fee: Fee) -> str:
    if fee.state == "paid" and fee.ends_at and fee.ends_at <= timezone.now():
        return "expired"
    return fee.state


def overview(listing: str, account: str) -> dict[str, Any]:
    eligible = inventory.payable(listing, account) and discovery.is_shown(listing, timezone.now())
    fee = current(listing, account)
    return {
        "eligible": eligible,
        "selling": selling(),
        "version": VERSION,
        "plans": [{"days": days, "amount": amount} for days, amount in RATES.items()],
        "order": None
        if not fee
        else {
            "reference": str(fee.pk),
            "state": status(fee),
            "days": fee.days,
            "amount": fee.amount,
            "endsAt": fee.ends_at.isoformat() if fee.ends_at else None,
            "receipt": fee.receipt.reference if fee.receipt else None,
        },
    }


def _eligible(listing: str, account: str) -> None:
    if not inventory.payable(listing, account) or not discovery.is_shown(listing, timezone.now()):
        raise ApiProblem(409, "NOT_PAYABLE")


@transaction.atomic
def choose(
    listing: str, account: str, days: int, version: str, reference: UUID | None
) -> dict[str, Any]:
    locks.until_commit(f"boost:{listing}")
    fee = current(listing, account, lock=True)
    if version != VERSION or (fee.pk if fee else None) != reference:
        raise ApiProblem(409, "VERSION_CONFLICT")
    if fee and status(fee) not in ("due", "expired", "refunded", "failed"):
        raise ApiProblem(409, "NOT_PAYABLE")
    if not days:
        if not fee or fee.state != "due":
            raise ApiProblem(409, "NOT_PAYABLE")
        fee.delete()
    else:
        _eligible(listing, account)
        price = RATES[days]
        if fee:
            if fee.state == "due":
                if fee.days == days and fee.offer == version and fee.amount == price:
                    return overview(listing, account)
                fee.delete()
            else:
                fee.current = False
                fee.save(update_fields=["current"])
        Fee.objects.create(listing=listing, payer=account, amount=price, days=days, offer=version)
    return overview(listing, account)


def pay(listing: str, account: str, reference: UUID) -> str:
    if not selling():
        raise ApiProblem(503, "CHECKOUT_DISABLED")
    # Commit the pending reference before a provider timeout. Never hold a lock over HTTP.
    with transaction.atomic():
        locks.until_commit(f"boost:{listing}")
        fee = current(listing, account, lock=True)
        if not fee or fee.pk != reference:
            raise ApiProblem(404, "NOT_FOUND")
        if (
            fee.state not in ("due", "pending")
            or fee.offer != VERSION
            or RATES.get(fee.days) != fee.amount
        ):
            raise ApiProblem(409, "NOT_PAYABLE")
        _eligible(listing, account)
        fee.state = "pending"
        fee.save(update_fields=["state"])
    url = checkout.hosted(fee)
    if not Fee.objects.filter(pk=reference, state="pending", current=True).exists():
        raise ApiProblem(409, "NOT_PAYABLE")
    return url
