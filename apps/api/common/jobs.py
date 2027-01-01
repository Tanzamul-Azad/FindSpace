"""Transactional queue. Never persist a one-time sign-in secret in this table."""

import json
import logging
from datetime import timedelta
from typing import Any

from celery import current_app
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from django.utils.crypto import salted_hmac

from .models import PendingJob

logger = logging.getLogger(__name__)


class PermanentDeliveryError(Exception):
    """The provider declined this payload. Retrying it unchanged will not help."""


def discard_messages(addresses: list[str]) -> None:
    if addresses:
        PendingJob.objects.filter(
            task__startswith="modules.notifications.", arguments__0__in=addresses
        ).delete()


def run_later(task: Any, *args: Any, transient: bool = False, coalesce: bool = False) -> None:
    if settings.CELERY_TASK_ALWAYS_EAGER:
        transaction.on_commit(lambda: task.delay(*args))
    elif transient or (args and args[-1] in ("sign_in_code", "owner_code")):
        transaction.on_commit(
            lambda: task.apply_async(
                args=args, expires=settings.AUTH_CODE_TTL, argsrepr="(redacted)"
            )
        )
    elif coalesce:
        # A unique key closes the race between two matching alerts on different workers.
        # Once delivered, the same place closing and reopening is a new event.
        key = salted_hmac(
            "pending-alert", json.dumps([task.name, args]), algorithm="sha256"
        ).hexdigest()
        PendingJob.objects.get_or_create(
            dedupe_key=key,
            defaults={"task": task.name, "arguments": list(args), "due": timezone.now()},
        )
    else:
        PendingJob.objects.create(task=task.name, arguments=list(args), due=timezone.now())


@transaction.atomic
def run_grouped(task: Any, *args: Any, source: tuple[str, int]) -> None:
    """One pending handoff for overlapping subscriptions, retaining each revocable source."""
    entry = list(source)
    if settings.CELERY_TASK_ALWAYS_EAGER:
        run_later(task, *args, [entry])
        return
    key = salted_hmac("grouped-job", json.dumps([task.name, args]), algorithm="sha256").hexdigest()
    job, created = PendingJob.objects.select_for_update().get_or_create(
        dedupe_key=key,
        defaults={"task": task.name, "arguments": [*args, [entry]], "due": timezone.now()},
    )
    if not created and entry not in job.arguments[-1]:
        job.arguments[-1].append(entry)
        job.save(update_fields=["arguments"])


def drain() -> int:
    from django.core.cache import cache

    count = 0
    for _ in range(50):
        with transaction.atomic():
            job = (
                PendingJob.objects.select_for_update(skip_locked=True)
                .filter(due__lte=timezone.now())
                .order_by("due")
                .first()
            )
            if job is None:
                break
            if job.created_at < timezone.now() - timedelta(days=1):
                logger.error("Expired job %s %s", job.pk, job.task)
                job.delete()
                continue
            try:
                with transaction.atomic():
                    task = current_app.tasks[job.task]
                    task.apply(args=job.arguments, task_id=str(job.pk), throw=True, retries=6)
            except PermanentDeliveryError:
                logger.error("Rejected job %s %s", job.pk, job.task)
                job.delete()
            except Exception:
                job.attempts += 1
                job.due = timezone.now() + timedelta(seconds=min(2 ** min(10, job.attempts), 900))
                job.save(update_fields=["attempts", "due"])
                logger.warning("Retry job %s %s attempt %d", job.pk, job.task, job.attempts)
            else:
                job.delete()
                count += 1
    # A started worker with a failing database must not report success.
    cache.set("jobs:last-drain", timezone.now().timestamp(), 90)
    return count
