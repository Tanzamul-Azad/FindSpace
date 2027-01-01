from email.utils import parseaddr
from typing import Any
from urllib.parse import urlsplit

from django.conf import settings
from django.core.checks import Error, register
from django.core.exceptions import ValidationError
from django.core.validators import validate_email

from . import google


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


@register(deploy=True)
def live_delivery(**kwargs: Any) -> list[Error]:
    """Validate the actual live origin and delivery configuration without network calls."""
    if settings.SITE_STAGE != "live":
        return []
    failures = []
    try:
        origin = urlsplit(settings.SITE_URL)
        host = origin.hostname
    except ValueError:
        host = None
    if (
        not host
        or not any(
            host == allowed or (allowed.startswith(".") and host.endswith(allowed))
            for allowed in settings.ALLOWED_HOSTS
        )
        or settings.SITE_URL.rstrip("/") not in settings.CSRF_TRUSTED_ORIGINS
    ):
        failures.append(
            Error("Align the public host and trusted HTTPS origin.", id="identity.E006")
        )
    if (settings.GOOGLE_CLIENT_ID or settings.GOOGLE_CLIENT_SECRET) and not google.available():
        failures.append(Error("Configure both Google credentials or neither.", id="identity.E007"))
    if settings.EMAIL_BACKEND.endswith("smtp.EmailBackend"):
        sender = parseaddr(settings.DEFAULT_FROM_EMAIL)[1]
        try:
            validate_email(sender)
        except ValidationError:
            sender = ""
        if (
            not settings.EMAIL_HOST
            or any(c.isspace() for c in settings.EMAIL_HOST)
            or not 1 <= settings.EMAIL_PORT <= 65535
            or bool(settings.EMAIL_HOST_USER) != bool(settings.EMAIL_HOST_PASSWORD)
            or any(c in settings.DEFAULT_FROM_EMAIL for c in "\r\n")
            or settings.EMAIL_USE_SSL == settings.EMAIL_USE_TLS
            or not sender
            or sender.lower().endswith("@localhost")
        ):
            failures.append(Error("Use secure SMTP and a real sender domain.", id="identity.E008"))
    elif not google.available():
        failures.append(Error("Configure a live sign-in channel.", id="identity.E009"))
    return failures
