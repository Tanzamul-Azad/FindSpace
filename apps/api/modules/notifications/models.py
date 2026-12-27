from django.db import models


class Channel(models.TextChoices):
    SMS = "sms"
    EMAIL = "email"


class Delivery(models.Model):
    """One message sent, for support and rate questions. Holds no message text and only a masked
    address, so the log never becomes a copy of people's numbers or codes."""

    # Absent on legacy deliveries. Retries and redeliveries carry the same task ID.
    job_id = models.UUIDField(null=True, unique=True, editable=False)
    channel = models.CharField(max_length=8, choices=Channel.choices)
    to_masked = models.CharField(max_length=80)
    template = models.CharField(max_length=40)
    sent_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-sent_at"]
        verbose_name_plural = "deliveries"

    def __str__(self) -> str:
        return f"{self.template} by {self.channel} to {self.to_masked}"


class Kind(models.TextChoices):
    MESSAGE = "message"
    VISIT = "visit"
    MATCH = "match"
    REVIEW = "review"
    AVAILABILITY = "availability"


class Notice(models.Model):
    """Only a pointer to the source. Never copy personal details or message bodies."""

    account = models.SlugField(db_index=False)
    kind = models.CharField(max_length=16, choices=Kind.choices)
    ref = models.SlugField(db_index=False)
    at = models.DateTimeField(db_index=True)
    read = models.BooleanField(default=False)

    class Meta:
        indexes = [models.Index(fields=["account", "-id"])]
        constraints = [
            models.UniqueConstraint(fields=["account", "kind", "ref"], name="one_current_notice")
        ]

    def __str__(self) -> str:
        return f"{self.kind} notice {self.pk}"


class MutedKind(models.Model):
    """In-app only. A topic is enabled unless the account has muted it."""

    account = models.SlugField(db_index=False)
    kind = models.CharField(max_length=16, choices=Kind.choices)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["account", "kind"], name="one_muted_topic")]

    def __str__(self) -> str:
        return f"Muted {self.kind} topic"
