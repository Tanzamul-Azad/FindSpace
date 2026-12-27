"""Listing counts for their owner only, grouped by Dhaka calendar day."""

from datetime import datetime, timedelta
from typing import Any

from django.db.models import F, Sum
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from common.csrf import CsrfProtected
from common.idempotency import first_in_window, idempotent
from modules.discovery import services as discovery
from modules.identity import services as identity
from modules.inventory import services as inventory
from modules.messaging import services as messaging

from .models import ListingDay

DAYS = 30


class ImpressionSerializer(serializers.Serializer[dict[str, Any]]):
    listing = serializers.SlugField(max_length=48)


class ViewListing(APIView):
    permission_classes = [AllowAny, CsrfProtected]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "writes"

    @extend_schema(request=ImpressionSerializer, responses={204: None}, auth=[])
    @idempotent
    def post(self, request: Request) -> Response:
        # The replay table retains request paths. Keep the listing ID in the hashed body.
        form = ImpressionSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        public_id = form.validated_data["listing"]
        now = timezone.now()
        viewer = identity.account_id(request.user)
        if discovery.countable_view(public_id, viewer, now) and first_in_window(
            request, f"view:{public_id}", timedelta(minutes=30)
        ):
            row, created = ListingDay.objects.get_or_create(
                listing=public_id, day=timezone.localdate(now), defaults={"views": 1}
            )
            if not created:
                ListingDay.objects.filter(pk=row.pk).update(views=F("views") + 1)
        return Response(status=204)


class PerformanceSerializer(serializers.Serializer[dict[str, Any]]):
    listing = serializers.CharField()
    views = serializers.IntegerField()
    inquiries = serializers.IntegerField()
    answered = serializers.IntegerField()
    minutes = serializers.IntegerField(allow_null=True)
    visits = serializers.IntegerField()
    attended = serializers.IntegerField()
    reveals = serializers.IntegerField()


class OwnerPerformance(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses=PerformanceSerializer(many=True))
    def get(self, request: Request) -> Response:
        account = identity.account_id(request.user)
        assert account
        ids = inventory.ids_listed_by(account)
        start = timezone.localdate() - timedelta(days=DAYS - 1)
        since = timezone.make_aware(datetime.combine(start, datetime.min.time()))
        views = dict(
            ListingDay.objects.filter(listing__in=ids, day__gte=start)
            .values_list("listing")
            .annotate(total=Sum("views"))
        )
        activity = messaging.performance(account, since)
        empty = {
            "inquiries": 0,
            "answered": 0,
            "visits": 0,
            "attended": 0,
            "reveals": 0,
            "minutes": None,
        }
        return Response(
            [
                {"listing": key, "views": views.get(key, 0), **activity.get(key, empty)}
                for key in ids
            ]
        )
