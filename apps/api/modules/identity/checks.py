from typing import Any
from urllib.parse import urlsplit

from django.conf import settings
from django.core.checks import Error, register


@register()
def fixed_code_only_in_development(**kwargs: Any) -> list[Error]:
    """A fixed sign-in code (for browser tests) must never reach a real deployment."""
    if settings.AUTH_TEST_CODE and not settings.DEBUG:
        return [Error("AUTH_TEST_CODE is set with DEBUG off.", id="identity.E001")]
    return []


@register()
def live_configuration(**kwargs: Any) -> list[Error]:
    """Refuse unsafe sign-in and link settings when the deployment is live."""
    if settings.SITE_STAGE != "live":
        return []
    errors = []
    if settings.DEBUG or not settings.STAFF_SECOND_STEP:
        errors.append(
            Error("Live service requires DEBUG off and staff second step on.", id="identity.E002")
        )
    if not settings.ALLOWED_HOSTS or "*" in settings.ALLOWED_HOSTS:
        errors.append(Error("List the permitted hosts explicitly.", id="identity.E003"))
    try:
        site = urlsplit(settings.SITE_URL)
        valid = (
            site.scheme == "https"
            and site.hostname
            and site.username is None
            and site.password is None
            and site.path in ("", "/")
            and not site.query
            and not site.fragment
            and site.port != 0
        )
    except ValueError:
        valid = False
    if not valid:
        errors.append(Error("Use an HTTPS origin for SITE_URL.", id="identity.E004"))
    if settings.SMS_BACKEND == "console" or settings.ALLOW_CONSOLE_SMS:
        errors.append(Error("Disable console SMS on live deployments.", id="identity.E005"))
    return errors
