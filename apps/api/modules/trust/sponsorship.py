"""Only a brief reaches the desk. Local file previews never cross this boundary."""

import re
import unicodedata
from typing import Any

from rest_framework import serializers

from common.fields import ExplicitBoolean

from .models import Placement

# Keep contact and tracking details out of copy earmarked for a future placement.
_PRIVATE = re.compile(
    r"@|://|www\.|[a-z0-9-]+\.[a-z]{2,}\b|(?:\d[.\s/()\u2010-\u2015-]*){9}|[<>]", re.I
)


def clean_copy(text: str) -> str:
    # Compare without invisible formatting, but preserve valid Bengali joiners
    # in the saved copy. Only the brief is screened, never an uploaded asset.
    normal = unicodedata.normalize("NFKC", text)
    visible = "".join(c for c in normal if unicodedata.category(c) != "Cf")
    if (text and not visible.strip()) or _PRIVATE.search(visible):
        raise serializers.ValidationError("Use plain copy without contact details or links.")
    return text


class CreativeSerializer(serializers.Serializer[dict[str, Any]]):
    kind = serializers.ChoiceField(["text", "image", "video"])
    headline = serializers.CharField(max_length=80, allow_blank=True, default="")
    description = serializers.CharField(max_length=400, allow_blank=True, default="")
    seconds = serializers.IntegerField(min_value=6, max_value=30, required=False)
    rights = ExplicitBoolean(default=False)

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        kind = attrs["kind"]
        headline = clean_copy(attrs["headline"])
        description = clean_copy(attrs["description"])
        if (kind == "video") != ("seconds" in attrs):
            raise serializers.ValidationError({"seconds": "Supply a length for video only."})
        if kind != "text" and not attrs["rights"]:
            raise serializers.ValidationError({"rights": "Confirm media permission."})
        if kind == "text":
            if attrs["rights"] or description:
                raise serializers.ValidationError("Text posts only need a headline.")
        elif not headline or len(description) < 10:
            raise serializers.ValidationError("Describe the media and confirm permission.")
        if kind == "image" and len(description) > 160:
            raise serializers.ValidationError({"description": "Use up to 160 characters."})
        return attrs


class AdvertisingProposalSerializer(serializers.Serializer[dict[str, Any]]):
    placement = serializers.ChoiceField(Placement.values, default="guide")
    duration = serializers.ChoiceField(["7", "14", "30"], default="7")
    organization = serializers.CharField(max_length=100)
    name = serializers.CharField(max_length=80)
    email = serializers.EmailField(max_length=254)
    area = serializers.CharField(max_length=80)
    budget = serializers.CharField(max_length=50, allow_blank=True, default="")
    proposal = serializers.CharField(min_length=10, max_length=600)
    creative = CreativeSerializer(required=False)

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        for name in ("organization", "name", "area", "budget"):
            if len(attrs[name].splitlines()) > 1:
                raise serializers.ValidationError({name: "Use one line."})
        creative = attrs.get("creative")
        if creative and creative["kind"] == "video" and attrs["placement"] == Placement.LOCAL:
            raise serializers.ValidationError({"placement": "Local offers accept text and images."})
        return attrs
