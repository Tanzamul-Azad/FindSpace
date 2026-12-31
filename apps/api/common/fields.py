"""JSON fields shared across API modules."""

from rest_framework import serializers


class ExplicitBoolean(serializers.BooleanField):
    """Consent must not be inferred from a number or a string such as 'on'."""

    def to_internal_value(self, data: object) -> bool:
        if not isinstance(data, bool):
            raise serializers.ValidationError("Expected true or false.", code="invalid")
        return data
