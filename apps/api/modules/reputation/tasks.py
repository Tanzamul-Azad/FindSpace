"""Erase expired requests even when the local preview has been disabled."""

from celery import shared_task
from django.utils import timezone

from . import services


@shared_task
def purge_housing_needs() -> int:
    return services.purge_expired_needs(timezone.now())
