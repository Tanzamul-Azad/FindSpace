"""Operator-only diagnostics for local markets, preference ranking and manual review."""

import json
from datetime import date
from typing import Any

from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.utils import timezone

from modules.discovery import insights
from modules.discovery.params import CATEGORIES, FEATURES
from modules.discovery.query import NEAR_MINUTES, Query
from modules.geo import services as geo


class Command(BaseCommand):
    help = "Inspect current asking totals, offline preference matches or one review target."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--samples-only", action="store_true", help="Preview stage only.")
        parser.add_argument(
            "--target", help="Review a public listing instead of reporting coverage."
        )
        parser.add_argument("--area", help="With --category, also rank the best matches.")
        parser.add_argument("--category", choices=CATEGORIES)
        parser.add_argument("--budget", type=int)
        parser.add_argument("--by", type=date.fromisoformat, metavar="YYYY-MM-DD")
        parser.add_argument("--require", action="append", choices=FEATURES)
        parser.add_argument("--near", choices=geo.LANDMARK_SLUGS)
        parser.add_argument("--prefer", action="append", choices=FEATURES)
        parser.add_argument(
            "--family", action="store_true", help="Explicitly family-suitable flats."
        )
        parser.add_argument("--limit", type=int, choices=range(1, 21))

    def handle(self, *args: Any, **options: Any) -> None:
        now = timezone.now()
        samples = options["samples_only"]
        result: dict[str, Any] = {
            "as_of": now.isoformat(),
            "population": "samples" if samples else "non_sample",
        }
        area, category, budget = options["area"], options["category"], options["budget"]
        ranking = (
            any(
                options[name] is not None
                for name in ("near", "budget", "prefer", "require", "by", "limit")
            )
            or options["family"]
        )
        try:
            rows = insights.population(now, samples)
            if options["target"] is not None:
                if ranking or area or category:
                    raise CommandError("Use --target separately from market filters.")
                result["manual_review"] = insights.review(rows, options["target"])
            else:
                catalogue = geo.areas()
                areas = {entry.slug for entry in catalogue}
                if area is not None and area not in areas:
                    raise CommandError("Unknown area.")
                if ranking and not (area and category):
                    raise CommandError("Ranking options require --area and --category.")
                if options["family"] and category != "flat":
                    raise CommandError("Family matches require --category flat.")
                if budget is not None and not 1 <= budget <= 999_999_999:
                    raise CommandError("Invalid monthly budget.")
                result["catalogue"] = {
                    entry.slug: {
                        "registered_blocks": len(entry.blocks),
                        "blocks_near_landmark": entry.blocks_near_landmark(NEAR_MINUTES),
                    }
                    for entry in catalogue
                    if not area or area == entry.slug
                }
                result["coverage"] = insights.coverage(
                    rows, {area} if area else areas, (category,) if category else CATEGORIES
                )
                if area and category:
                    query = Query(
                        areas=(area,),
                        categories=(category,),
                        max_monthly=budget,
                        near=options["near"],
                        available_by=options["by"],
                        features=tuple(sorted(set(options["require"] or []))),
                    )
                    result.update(
                        insights.recommendations(
                            rows,
                            query,
                            now,
                            prefer=options["prefer"] or [],
                            family=options["family"],
                            limit=options["limit"] or 5,
                        )
                    )
        except ValueError as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(json.dumps(result, sort_keys=True))
