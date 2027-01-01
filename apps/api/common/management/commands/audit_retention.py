"""Read only. A strict check leaves one nightly sweep for records that just expired."""

import json
from datetime import datetime, timedelta
from typing import Any

from django.contrib.sessions.models import Session
from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.utils import timezone

from common.idempotency import KEEP_FOR
from common.models import IdempotencyRecord, PendingJob
from modules.identity import services as identity
from modules.notifications import services as notifications
from modules.reputation import services as reputation
from modules.trust import services as trust


def outstanding(now: datetime) -> dict[str, int]:
    return {
        "sessions": Session.objects.using("default").filter(expire_date__lt=now).count(),
        "replays": IdempotencyRecord.objects.using("default")
        .filter(created_at__lt=now - KEEP_FOR)
        .count(),
        "undelivered_jobs": PendingJob.objects.using("default")
        .filter(created_at__lt=now - timedelta(days=1))
        .count(),
        "answered_questions": trust.overdue_answers(now),
        "housing_needs": reputation.overdue_needs(now),
        **identity.retention_counts(now),
        **notifications.retention_counts(now),
    }


class Command(BaseCommand):
    help = "Report anonymous cleanup counts on the primary without deleting anything."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "--strict", action="store_true", help="Fail on records overdue by more than a day."
        )

    def handle(self, *args: Any, **options: Any) -> None:
        now = timezone.now()
        due = outstanding(now)
        late = outstanding(now - timedelta(days=1))
        self.stdout.write(
            json.dumps({"as_of": now.isoformat(), "due": due, "overdue_24h": late}, sort_keys=True)
        )
        if options["strict"] and any(late.values()):
            raise CommandError("Retention backlog exceeds one day")
