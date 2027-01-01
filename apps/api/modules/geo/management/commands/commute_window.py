"""Evaluate an anonymized route batch offline."""

import json
import sys
from typing import Any

from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.utils import timezone

from modules.geo.observations import commute_window
from modules.geo.travel import LANDMARK_SLUGS


class Command(BaseCommand):
    help = "Estimate a Dhaka weekday/hour using one route's JSON lines on stdin."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--block", required=True)
        parser.add_argument("--to", choices=LANDMARK_SLUGS, required=True)
        parser.add_argument("--mode", choices=("walk", "rickshaw", "bus"), required=True)
        parser.add_argument(
            "--weekday", type=int, choices=range(7), required=True, help="Monday = 0"
        )
        parser.add_argument("--hour", type=int, choices=range(24), required=True)

    def handle(self, *args: Any, **options: Any) -> None:
        if sys.stdin.isatty():
            raise CommandError("Supply a JSONL batch on stdin, or redirect an empty stream.")
        try:
            result = commute_window(
                sys.stdin,
                timezone.now(),
                block=options["block"],
                to=options["to"],
                mode=options["mode"],
                weekday=options["weekday"],
                hour=options["hour"],
            )
        except ValueError as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(json.dumps(result, sort_keys=True))
