"""Read-only preflight for public inventory. Never print individual rows."""

import json
from datetime import timedelta
from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.db.models import Count, Q
from django.utils import timezone

from modules.discovery.fresh import fresh


class Command(BaseCommand):
    help = "Summarize currently visible inventory and missing price inputs on the primary."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "--require-real",
            action="store_true",
            help="Return a failure if no non-sample homes are visible.",
        )

        parser.add_argument(
            "--pilot-minimum",
            type=int,
            choices=range(15, 31),
            help="Require 15-30 complete, current non-sample listings with 24 hours of headroom.",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        now = timezone.now()
        sample = Q(public_id__startswith="s-")
        missing_advance = Q(card__advanceMonths=None) | ~Q(card__has_key="advanceMonths")
        expiring = Q(confirmed_at__lte=now - settings.LISTING_CONFIRM_WINDOW + timedelta(hours=24))
        tomorrow = now + timedelta(days=1)
        stable = (
            ~expiring
            & Q(evidence_until__gt=tomorrow)
            & (Q(consent_until=None) | Q(consent_until__gt=tomorrow))
        )
        candidate = (
            stable
            & ~missing_advance
            & Q(
                monthly_is_partial=False,
                card__photoCount__gte=1,
                available_from__lte=timezone.localdate(now),
            )
        )
        # One statement and one clock for both populations. Even an empty stage
        # gets a complete, machine-readable set of counters.
        counts = (
            fresh(now)
            .using("default")
            .aggregate(
                **{
                    f"{label}_{metric}": Count(
                        field, filter=group & condition, distinct=field == "area"
                    )
                    for label, group in (("sample", sample), ("real", ~sample))
                    for metric, field, condition in (
                        ("visible", "pk", Q()),
                        ("pilot_candidates", "pk", candidate),
                        (
                            "evidence_or_consent_due_24h",
                            "pk",
                            Q(evidence_until__lte=tomorrow) | Q(consent_until__lte=tomorrow),
                        ),
                        ("vacant_today", "pk", Q(available_from__lte=timezone.localdate(now))),
                        ("areas", "area", Q()),
                        ("partial_monthly", "pk", Q(monthly_is_partial=True)),
                        ("unknown_advance", "pk", missing_advance),
                        ("confirmation_due_24h", "pk", expiring),
                    )
                }
            )
        )
        self.stdout.write(
            json.dumps(
                {"stage": settings.SITE_STAGE, "as_of": now.isoformat(), **counts}, sort_keys=True
            )
        )
        minimum = options["pilot_minimum"]
        if minimum is not None and (
            not 15 <= minimum <= 30 or counts["real_pilot_candidates"] < minimum
        ):
            raise CommandError("Insufficient pilot inventory or invalid minimum (15-30).")
        if options["require_real"] and not counts["real_visible"]:
            raise CommandError("No current non-sample listings are visible.")
