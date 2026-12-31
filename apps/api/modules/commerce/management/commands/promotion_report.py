"""A read-only, non-identifying operations snapshot. Never infer revenue from a saved plan."""

import json
from datetime import date
from typing import Any

from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.db.models import Count, Q, Sum
from django.utils import timezone

from modules.inventory import services as inventory
from modules.trust import services as trust

from ...models import Fee, ProInterest, ProInterestMonth


class Command(BaseCommand):
    help = "Show current interest and confirmed Boost receipts by original ledger month in BDT."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--month", help="YYYY-MM, defaults to the current Dhaka month")

    def handle(self, *args: Any, **options: Any) -> None:
        now = timezone.now()
        month = options["month"] or timezone.localdate(now).strftime("%Y-%m")
        try:
            start = date.fromisoformat(month + "-01")
            if start.strftime("%Y-%m") != month or start.year > 9998:
                raise ValueError
        except ValueError as exc:
            raise CommandError("Use YYYY-MM.") from exc
        end = date(start.year + start.month // 12, start.month % 12 + 1, 1)
        orders = Fee.objects.filter(days__gt=0)
        booked = orders.filter(
            receipt__happened_on__gte=start, receipt__happened_on__lt=end
        ).aggregate(
            receipts=Count("pk"),
            gross=Sum("receipt__amount", default=0),
            refunds=Sum("receipt__reversed_by__amount", default=0),
        )
        booked["net"] = booked["gross"] - booked["refunds"]
        snapshot = orders.filter(current=True).aggregate(
            savedThreeDays=Count("pk", filter=Q(state="due", days=3)),
            savedSevenDays=Count("pk", filter=Q(state="due", days=7)),
            pending=Count("pk", filter=Q(state="pending")),
            paidWindows=Count("pk", filter=Q(state="paid", ends_at__gt=now, receipt__isnull=False)),
        )
        snapshot.update(
            ProInterest.objects.aggregate(
                proInterest=Count("pk"),
                proMultiHome=Count("pk", filter=Q(account__in=inventory.multi_home_owners())),
            )
        )
        changes = ProInterestMonth.objects.filter(month=start).values("joined", "withdrawn").first()
        snapshot["unreviewedAds"] = trust.waiting_campaigns()
        self.stdout.write(
            json.dumps(
                {
                    "asOf": now.isoformat(),
                    "month": month,
                    "bookedBDT": booked,
                    "current": snapshot,
                    "proChanges": changes,
                }
            )
        )
