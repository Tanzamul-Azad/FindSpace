from typing import Any

import pytest

from modules.identity.checks import live_delivery


@pytest.fixture
def deployment(settings: Any) -> Any:
    settings.SITE_STAGE = "live"
    settings.SITE_URL = "https://example.org/"
    settings.ALLOWED_HOSTS = ["api", "example.org"]
    settings.CSRF_TRUSTED_ORIGINS = ["https://example.org"]
    settings.GOOGLE_CLIENT_ID = settings.GOOGLE_CLIENT_SECRET = ""
    settings.EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    settings.EMAIL_HOST = "mail.example.org"
    settings.DEFAULT_FROM_EMAIL = "FindSpace <team@example.org>"
    settings.EMAIL_USE_SSL = False
    settings.EMAIL_USE_TLS = True
    return settings


def test_delivery_check_rejects_incomplete_configuration(deployment: Any) -> None:
    assert not live_delivery()
    deployment.EMAIL_USE_TLS = False
    deployment.ALLOWED_HOSTS = ["api"]
    deployment.GOOGLE_CLIENT_ID = "example"
    assert {e.id for e in live_delivery()} == {"identity.E006", "identity.E007", "identity.E008"}
    deployment.EMAIL_USE_SSL = True
    deployment.CSRF_TRUSTED_ORIGINS = []
    deployment.ALLOWED_HOSTS = ["example.org"]
    deployment.DEFAULT_FROM_EMAIL = "FindSpace <team@localhost>"
    assert {e.id for e in live_delivery()} == {"identity.E006", "identity.E007", "identity.E008"}


def test_google_only_and_preview(deployment: Any) -> None:
    deployment.EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
    assert [e.id for e in live_delivery()] == ["identity.E009"]
    deployment.GOOGLE_CLIENT_ID = "example"
    deployment.GOOGLE_CLIENT_SECRET = "example"
    assert not live_delivery()
    deployment.CSRF_TRUSTED_ORIGINS = []
    deployment.SITE_STAGE = "preview"
    assert not live_delivery()


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("EMAIL_PORT", 0),
        ("EMAIL_PORT", 65536),
        ("EMAIL_HOST", "smtp host"),
        ("EMAIL_HOST_USER", "team"),
        ("EMAIL_HOST_PASSWORD", "test-only"),
        ("DEFAULT_FROM_EMAIL", "team@invalid"),
        ("DEFAULT_FROM_EMAIL", "team@example.org\r\nBcc: test@example.org"),
    ],
)
def test_invalid_smtp_is_reported_without_credentials(
    deployment: Any, key: str, value: Any
) -> None:
    setattr(deployment, key, value)
    errors = live_delivery()
    assert [e.id for e in errors] == ["identity.E008"]
    assert "test-only" not in str(errors)


def test_broken_google_credentials_are_not_advertised(deployment: Any) -> None:
    from modules.identity import google

    deployment.GOOGLE_CLIENT_ID = "example"
    deployment.GOOGLE_CLIENT_SECRET = "secret-with-newline\n"
    assert not google.available()
    assert [e.id for e in live_delivery()] == ["identity.E007"]
