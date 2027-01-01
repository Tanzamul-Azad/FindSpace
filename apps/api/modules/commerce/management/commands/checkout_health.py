"""Aggregate settlement checks for preflight and monitoring. No requests, no mutations."""

import json
from typing import Any

from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.db.models import Count, F, Min, Q
from django.utils import timezone

from ... import checkout, promotion
from ...models import Fee


class Command(BaseCommand):
    help = "Report checkout gates, reconciliation attempts and receipt consistency without PII."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "--strict",
            action="store_true",
            help="Fail on receipt mismatches or paused checks with outstanding orders.",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        now = timezone.now()
        eligible = checkout.start_date() is not None
        settled = Q(state__in=("paid", "refunded"))
        valid_receipt = (
            Q(receipt__isnull=False, receipt__amount=F("amount"), receipt__kind="income")
            & Q(settlement__isnull=False)
            & ~Q(settlement="")
            & (Q(days=0) | Q(ends_at__isnull=False, receipt__category="boost"))
        )
        invalid = (
            (settled & ~valid_receipt)
            | (~settled & (Q(receipt__isnull=False) | Q(settlement__isnull=False)))
            | (Q(state="paid") & Q(receipt__reversed_by__isnull=False))
            | (
                Q(state="refunded")
                & (
                    Q(receipt__reversed_by__isnull=True)
                    | ~Q(receipt__reversed_by__amount=F("amount"))
                )
            )
        )
        counts = Fee.objects.aggregate(
            pending=Count("pk", filter=Q(state="pending")),
            paid=Count("pk", filter=Q(state="paid")),
            neverPolled=Count("pk", filter=Q(state__in=("pending", "paid"), checked_at=None)),
            oldestAttempt=Min("checked_at", filter=Q(state__in=("pending", "paid"))),
            inconsistencies=Count("pk", filter=invalid),
        )
        oldest = counts.pop("oldestAttempt")
        paused = not eligible and bool(counts["pending"] or counts["paid"])
        self.stdout.write(
            json.dumps(
                {
                    "asOf": now.isoformat(),
                    "selling": promotion.selling(),
                    "reconciliationEnabled": eligible,
                    "outstandingWhilePaused": paused,
                    "oldestAttemptSeconds": max(0, int((now - oldest).total_seconds()))
                    if oldest
                    else None,
                    **counts,
                }
            )
        )
        if options["strict"] and (paused or counts["inconsistencies"]):
            raise CommandError("Review checkout reconciliation and ledger consistency.")
