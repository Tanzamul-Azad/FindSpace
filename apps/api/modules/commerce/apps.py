from django.apps import AppConfig


class CommerceConfig(AppConfig):
    name = "modules.commerce"
    label = "commerce"
    verbose_name = "Money"

    def ready(self) -> None:
        from common import events

        from . import services
        from .checkout import start_date

        events.subscribe(events.ACCOUNT_DELETED, services.forget)

        start_date()
