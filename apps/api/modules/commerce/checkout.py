"""Hosted payment adapter. Only authenticated provider responses can settle a fee."""

import json
from datetime import date, timedelta
from http.client import HTTPException
from typing import Any
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db import transaction
from django.utils import timezone

from common import locks
from common.problems import ApiProblem
from common.provider_health import service_window
from modules.audit import services as audit

from .models import Entry, Fee, Method


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args: Any, **kwargs: Any) -> None:
        return None


def _https(url: str) -> bool:
    try:
        parts = urlsplit(url)
        return bool(
            parts.scheme == "https"
            and parts.hostname
            and parts.username is None
            and parts.port != 0
            and not parts.netloc.endswith(":")
            and not any(char in url for char in "\\#")
            and all(33 <= ord(c) <= 126 for c in url)
        )
    except ValueError:
        return False


def start_date() -> date | None:
    if settings.SITE_STAGE != "live" or not settings.CHECKOUT_START:
        return None
    try:
        start = date.fromisoformat(settings.CHECKOUT_START)
        if start.isoformat() != settings.CHECKOUT_START:
            raise ValueError
    except ValueError as exc:
        raise ImproperlyConfigured("CHECKOUT_START must be an ISO date") from exc
    origin = settings.CHECKOUT_ORIGIN
    if not (
        settings.CHECKOUT_TOKEN
        and all(33 <= ord(c) <= 126 for c in settings.CHECKOUT_TOKEN)
        and _https(settings.CHECKOUT_URL)
        and _https(origin)
        and origin == "https://" + urlsplit(origin).netloc
    ):
        raise ImproperlyConfigured("Incomplete checkout configuration")
    return start if start <= timezone.localdate() else None


def fees(account: str) -> dict[str, dict[str, Any]]:
    return {
        fee.listing: {
            "state": fee.state,
            "amount": fee.amount,
            "reference": str(fee.pk),
            "receipt": fee.receipt.reference if fee.receipt else None,
            "enabled": bool(start_date()),
        }
        for fee in Fee.objects.filter(payer=account, days=0)
        .filter(state__in=("pending", "paid", "refunded"))
        .select_related("receipt")
    }


def _unique_fields(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    # Reject ambiguous amounts or lifecycle states before interpreting a gateway reply.
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError
    return fields


def _request(fee: Fee, action: str) -> dict[str, Any]:
    if not start_date():
        raise ApiProblem(503, "CHECKOUT_DISABLED")
    data = {"action": action, "reference": str(fee.pk), "currency": "BDT", "amount": fee.amount}
    headers = {
        "Authorization": "Bearer " + settings.CHECKOUT_TOKEN,
        "Content-Type": "application/json",
    }
    if action == "start":
        headers["Idempotency-Key"] = str(fee.pk)
    req = Request(settings.CHECKOUT_URL, data=json.dumps(data).encode(), headers=headers)  # noqa: S310
    try:
        with service_window("checkout"), build_opener(NoRedirect).open(req, timeout=5) as response:
            raw = response.read(16385)
            if len(raw) > 16384:
                raise ValueError
            result = json.loads(raw, object_pairs_hook=_unique_fields)
            if not isinstance(result, dict) or not 200 <= response.status < 300:
                raise ValueError
            if type(result.get("amount")) is not int or any(
                result.get(key) != data[key] for key in ("reference", "currency", "amount")
            ):
                raise ValueError
            return result
    except HTTPError as exc:
        exc.close()
        raise ApiProblem(502, "CHECKOUT_UNAVAILABLE") from None
    except (OSError, ValueError, HTTPException, RecursionError):
        raise ApiProblem(502, "CHECKOUT_UNAVAILABLE") from None


def process(listing: str, account: str, action: str) -> str | None:
    fee = Fee.objects.filter(listing=listing, payer=account, days=0).first()
    if not fee:
        raise ApiProblem(404, "NOT_FOUND")
    if not start_date():
        raise ApiProblem(503, "CHECKOUT_DISABLED")
    if action == "start":
        # Only reconcile historical receipts. Publication never opens a payment session.
        raise ApiProblem(409, "NOT_PAYABLE")
    if fee.state in ("pending", "paid"):
        sync(fee)
    return None


def sync(fee: Fee) -> None:
    _settle(fee, _request(fee, "status"))


def hosted(fee: Fee) -> str:
    url = _request(fee, "start").get("url")
    if (
        not isinstance(url, str)
        or not _https(url)
        or urlsplit(url).netloc != urlsplit(settings.CHECKOUT_ORIGIN).netloc
    ):
        raise ApiProblem(502, "CHECKOUT_UNAVAILABLE")
    return url


@transaction.atomic
def _settle(fee: Fee, data: dict[str, Any]) -> None:
    from . import services

    fee = Fee.objects.select_for_update().get(pk=fee.pk)
    if fee.state in ("failed", "refunded"):
        return
    state = data.get("status")
    now = timezone.now()
    # Only an attempt sent for payment can create a receipt. An uncharged
    # failure with a settlement ID is ambiguous, so leave it for reconciliation.
    if fee.state not in ("pending", "paid") or (
        state in ("pending", "failed") and data.get("settlement") is not None
    ):
        raise ApiProblem(502, "CHECKOUT_UNAVAILABLE")
    if state == "pending" and fee.state == "pending":
        fee.checked_at = now
        fee.save(update_fields=["checked_at"])
        return
    if state == "failed" and fee.state == "pending" and not fee.receipt:
        # Only the authenticated provider can declare a terminal, uncharged attempt.
        fee.state = "failed"
        fee.checked_at = now
        fee.save(update_fields=["state", "checked_at"])
        return
    txn = data.get("settlement")
    method = data.get("method")
    if isinstance(txn, str) and len(txn) <= 96 and txn.isprintable():
        locks.until_commit(f"gateway:{txn}")
    if (
        state not in ("paid", "refunded")
        or method not in (Method.BKASH, Method.NAGAD, Method.CARD, Method.BANK)
        or not isinstance(txn, str)
        or not 1 <= len(txn) <= 96
        or not txn.isprintable()
        or txn.strip() != txn
        or not txn
        or (fee.receipt and fee.receipt.method != method)
        or (fee.settlement and fee.settlement != txn)
        or Fee.objects.filter(settlement=txn).exclude(pk=fee.pk).exists()
    ):
        raise ApiProblem(502, "CHECKOUT_UNAVAILABLE")
    if not fee.receipt:
        fee.settlement = txn
        if fee.days:
            # Set once under the receipt lock. Polls must never restart the campaign clock.
            fee.ends_at = now + timedelta(days=fee.days)
        fee.receipt = Entry.objects.create(
            kind="income",
            category="boost" if fee.days else "other",
            method=method,
            amount=fee.amount,
            note=f"Listing {fee.listing} / {fee.pk}",
            recorded_by="gateway",
            recorded_at=now,
            happened_on=timezone.localdate(),
        )
        audit.record("gateway", audit.Action.MONEY_RECORDED, fee.receipt.reference, fee.listing)
    if state == "refunded":
        services.reverse(fee.receipt.reference, "Provider refund", "gateway", now)
    fee.state = state
    fee.checked_at = now
    fee.save()
