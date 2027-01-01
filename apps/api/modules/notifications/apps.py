from typing import Any

from django.apps import AppConfig
from django.conf import settings
from django.core.checks import Error, register


@register(deploy=True)
def sms_configuration(**kwargs: Any) -> list[Error]:
    """Allow a staged gateway with sending off. An opt-in must be usable."""
    from . import services

    if settings.SMS_SEND_ENABLED and (
        settings.SMS_BACKEND != "https" or not services.sms_available()
    ):
        return [
            Error("SMS sending requires a valid HTTPS gateway and token.", id="notifications.E001")
        ]
    return []


class NotificationsConfig(AppConfig):
    name = "modules.notifications"
    label = "notifications"
    verbose_name = "Notifications"

    def ready(self) -> None:
        from common import events

        from . import center

        events.subscribe(events.ACCOUNT_DELETED, center.forget)
