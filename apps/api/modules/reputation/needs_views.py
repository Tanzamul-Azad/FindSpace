"""Authenticated API for the local, synthetic-data housing request preview."""

from datetime import timedelta
from typing import Any

from django.conf import settings
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.parsers import JSONParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from common.fields import ExplicitBoolean
from common.idempotency import idempotent
from common.problems import ApiProblem
from modules.discovery import services as discovery
from modules.geo import services as geo
from modules.identity import services as identity

from . import needs


class HousingPreferencesSerializer(serializers.Serializer[dict[str, Any]]):
    area = serializers.SlugField(max_length=40)
    category = serializers.ChoiceField(discovery.CATEGORIES)
    maxMonthly = serializers.IntegerField(min_value=1, max_value=1_000_000)  # noqa: N815
    moveBy = serializers.DateField()  # noqa: N815
    owners = ExplicitBoolean()
    roommates = ExplicitBoolean()


class HousingNeedSerializer(HousingPreferencesSerializer):
    version = serializers.IntegerField()
    expiresAt = serializers.DateTimeField()  # noqa: N815


class HousingNeedAnswerSerializer(serializers.Serializer[dict[str, Any]]):
    need = HousingNeedSerializer(allow_null=True)
    roommateBand = serializers.CharField(allow_null=True)  # noqa: N815
    places = serializers.ListField(child=serializers.SlugField(), max_length=6)


class HousingDemandSerializer(serializers.Serializer[dict[str, Any]]):
    band = serializers.CharField(allow_null=True)


class HousingWithdrawalSerializer(serializers.Serializer[dict[str, Any]]):
    expectedVersion = serializers.IntegerField(min_value=1, max_value=2**53 - 1)  # noqa: N815

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        # DRF normally ignores extra keys and accepts numeric strings. Reject unstructured input.
        if self.initial_data != attrs or type(self.initial_data["expectedVersion"]) is not int:
            raise serializers.ValidationError("Use only the documented fields and JSON types.")
        return attrs


class HousingNeedInputSerializer(HousingPreferencesSerializer):
    expectedVersion = serializers.IntegerField(min_value=0, max_value=2**53 - 1)  # noqa: N815

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        raw = self.initial_data
        if (
            set(raw) != set(self.fields)
            or type(raw["expectedVersion"]) is not int
            or type(raw["maxMonthly"]) is not int
            or raw["moveBy"] != attrs["moveBy"].isoformat()
        ):
            raise serializers.ValidationError("Use only the documented fields and JSON types.")
        if raw["area"] not in geo.area_slugs():
            raise serializers.ValidationError({"area": "Select a known area."})
        today = timezone.localdate()
        if not today <= attrs["moveBy"] <= today + timedelta(days=90):
            raise serializers.ValidationError({"moveBy": "Choose today or the next 90 days."})
        if not (attrs["owners"] or attrs["roommates"]):
            raise serializers.ValidationError("Choose at least one matching audience.")
        if attrs["roommates"] and attrs["category"] == "flat":
            raise serializers.ValidationError({"roommates": "Choose a shared category."})
        return attrs


class PreviewView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "writes"

    def initial(self, request: Request, *args: Any, **kwargs: Any) -> None:
        if not (
            settings.DEBUG
            and settings.SITE_STAGE == "preview"
            and getattr(settings, "HOUSING_NEEDS_PREVIEW", False)
        ):
            raise ApiProblem(404, "NOT_FOUND")
        super().initial(request, *args, **kwargs)


class HousingNeedView(PreviewView):
    @extend_schema(responses=HousingNeedAnswerSerializer)
    def get(self, request: Request) -> Response:
        return Response(needs.own(identity.signed_in_id(request.user), timezone.now()))

    @extend_schema(request=HousingNeedInputSerializer, responses={204: None})
    @idempotent
    def put(self, request: Request) -> Response:
        body = HousingNeedInputSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        data = body.validated_data
        needs.replace(
            identity.signed_in_id(request.user), data["expectedVersion"], data, timezone.now()
        )
        return Response(status=204)


class HousingWithdrawalView(PreviewView):
    @extend_schema(request=HousingWithdrawalSerializer, responses={204: None})
    @idempotent
    def post(self, request: Request) -> Response:
        body = HousingWithdrawalSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        needs.replace(
            identity.signed_in_id(request.user),
            body.validated_data["expectedVersion"],
            None,
            timezone.now(),
        )
        return Response(status=204)


class HousingDemandView(PreviewView):
    @extend_schema(responses=HousingDemandSerializer)
    def get(self, request: Request, listing: str) -> Response:
        return Response(
            {"band": needs.demand(identity.signed_in_id(request.user), listing, timezone.now())}
        )


class OwnerVisitSlotSerializer(serializers.Serializer[dict[str, Any]]):
    listing = serializers.SlugField()
    at = serializers.DateTimeField()
    bookings = serializers.IntegerField(min_value=1)
    conflict = serializers.BooleanField()


class HousingPortfolioSerializer(serializers.Serializer[dict[str, Any]]):
    listed = serializers.IntegerField(min_value=0)
    visible = serializers.IntegerField(min_value=0)
    visits = OwnerVisitSlotSerializer(many=True)
    reviewable = serializers.ListField(child=serializers.SlugField(), max_length=20)


class HousingPortfolioView(PreviewView):
    @extend_schema(responses=HousingPortfolioSerializer)
    def get(self, request: Request) -> Response:
        return Response(needs.portfolio(identity.signed_in_id(request.user), timezone.now()))
