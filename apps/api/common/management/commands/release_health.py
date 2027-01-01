"""Redacted readiness check for release and periodic monitoring."""

from datetime import timedelta
from math import isfinite
from pathlib import Path
from typing import Any

from django.conf import settings
from django.core.cache import cache
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from redis.exceptions import RedisError

from common.models import PendingJob
from modules.identity import services as identity


class Command(BaseCommand):
    help = "Check scheduler heartbeat, pending jobs, sign-in and media."

    def handle(self, *args: Any, **options: Any) -> None:
        now = timezone.now()
        if not settings.CELERY_TASK_ALWAYS_EAGER:
            try:
                last = float(cache.get("jobs:last-drain", 0))
            except (RedisError, OSError, ValueError, TypeError, OverflowError) as exc:
                raise CommandError("Scheduler heartbeat unavailable") from exc
            if not isfinite(last) or not 0 <= timezone.now().timestamp() - last <= 60:
                raise CommandError("Scheduler heartbeat missing or outside window")
        if PendingJob.objects.filter(created_at__lt=now - timedelta(minutes=10)).exists():
            raise CommandError("Delivery backlog exceeds 10 minutes")
        if settings.SITE_STAGE == "live" and not identity.sign_in_methods():
            raise CommandError("No sign-in channel")
        if not Path(str(settings.MEDIA_ROOT)).is_dir():
            raise CommandError("Media volume unavailable")
        if settings.SITE_STAGE == "live" and not settings.BACKUP_MARKER:
            raise CommandError("Live recovery marker is not configured")
        if settings.BACKUP_MARKER:
            try:
                age = now.timestamp() - int(Path(settings.BACKUP_MARKER).read_text())
            except (OSError, ValueError) as exc:
                raise CommandError("Missing backup marker") from exc
            if not 0 <= age < 900:
                raise CommandError("Backup marker outside recovery window")
        self.stdout.write("Release health OK")
