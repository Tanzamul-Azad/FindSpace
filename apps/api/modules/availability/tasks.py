"""Scheduled availability jobs (config/celery.py)."""

from celery import shared_task
from django.utils import timezone

from . import services


@shared_task
def send_reminders() -> int:
    return services.send_due(timezone.now())


@shared_task
def deliver_reminder(listing: str, version: int, channel: str, route: str) -> None:
    services.deliver_reminder(listing, version, channel, route)
