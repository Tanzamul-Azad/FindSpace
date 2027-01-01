from typing import Any

from django.apps import AppConfig
from django.conf import settings
from django.core.checks import Error, register


@register(deploy=True)
def checkout_configuration(**kwargs: Any) -> list[Error]:
    from .promotion import VERSION

    if settings.BOOST_OFFER and (
        settings.SITE_STAGE != "live"
        or settings.BOOST_OFFER != VERSION
        or not settings.CHECKOUT_START
    ):
        return [
            Error("Boost requires the current offer and a live checkout date.", id="commerce.E001")
        ]
    return []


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
