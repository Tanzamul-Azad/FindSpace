from django.apps import AppConfig


class NotificationsConfig(AppConfig):
    name = "modules.notifications"
    label = "notifications"
    verbose_name = "Notifications"

    def ready(self) -> None:
        from common import events

        from . import center

        events.subscribe(events.ACCOUNT_DELETED, center.forget)
