"""Scheduled inventory jobs (config/celery.py)."""

from celery import shared_task

from . import photos


@shared_task
def sweep_photos() -> int:
    """Delete stored photo files that no listing uses any more."""
    return photos.sweep()


@shared_task
def recheck_homes() -> int:
    from django.utils import timezone

    from .review import recheck_due

    return recheck_due(timezone.now())
