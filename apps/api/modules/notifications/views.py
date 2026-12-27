from typing import Any

from django.utils import timezone
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import BaseThrottle, ScopedRateThrottle
from rest_framework.views import APIView

from common import paging
from common.idempotency import idempotent
from modules.identity import services as identity

from .center import RETENTION
from .models import Kind, MutedKind, Notice


class NoticeSerializer(serializers.ModelSerializer[Notice]):
    class Meta:
        model = Notice
        fields = ("id", "kind", "ref", "at", "read")


class FeedSerializer(serializers.Serializer[dict[str, Any]]):
    items = NoticeSerializer(many=True)
    next = serializers.IntegerField(allow_null=True)
    muted = serializers.ListField(child=serializers.ChoiceField(Kind.choices))


class ActionSerializer(serializers.Serializer[dict[str, Any]]):
    id = serializers.IntegerField(min_value=1, max_value=2**53 - 1)
    action = serializers.ChoiceField(["read", "unread", "dismiss", "read_all"])


class CenterView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_scope = "writes"

    def get_throttles(self) -> list[BaseThrottle]:
        return [ScopedRateThrottle()] if self.request.method == "POST" else []

    @extend_schema(
        parameters=[
            OpenApiParameter("before", int),
            OpenApiParameter("kind", str, enum=Kind.values),
            OpenApiParameter("unread", bool),
        ],
        responses=FeedSerializer,
    )
    def get(self, request: Request) -> Response:
        account = identity.account_id(request.user)
        rows = Notice.objects.filter(account=account, at__gte=timezone.now() - RETENTION).order_by(
            "-id"
        )
        before = paging.before(request)
        if before is not None:
            rows = rows.filter(pk__lt=before)
        if kind := request.query_params.get("kind"):
            rows = rows.filter(kind=kind)
        if request.query_params.get("unread") == "true":
            rows = rows.filter(read=False)
        page = list(rows[: paging.PAGE + 1])
        more = page[paging.PAGE - 1].pk if len(page) > paging.PAGE else None
        muted = list(
            MutedKind.objects.filter(account=account)
            .order_by("kind")
            .values_list("kind", flat=True)
        )
        return Response(
            {
                "items": NoticeSerializer(page[: paging.PAGE], many=True).data,
                "next": more,
                "muted": muted,
            },
            headers={"Cache-Control": "private, no-store"},
        )

    @extend_schema(request=ActionSerializer, responses={204: None})
    @idempotent
    def post(self, request: Request) -> Response:
        form = ActionSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        key, action = form.validated_data["id"], form.validated_data["action"]
        rows = Notice.objects.filter(account=identity.account_id(request.user))
        if action == "read_all":
            rows.filter(pk__lte=key, read=False).update(read=True)
        elif action == "dismiss":
            rows.filter(pk=key).delete()
        else:
            rows.filter(pk=key).update(read=action == "read")
        return Response(status=204)


class PreferenceSerializer(serializers.Serializer[dict[str, Any]]):
    kind = serializers.ChoiceField(Kind.choices)
    muted = serializers.BooleanField()


class PreferenceView(APIView):
    """One topic per write so two devices can change unrelated preferences."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "writes"

    @extend_schema(request=PreferenceSerializer, responses={204: None})
    @idempotent
    def post(self, request: Request) -> Response:
        form = PreferenceSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        account = identity.account_id(request.user)
        kind = form.validated_data["kind"]
        if form.validated_data["muted"]:
            MutedKind.objects.get_or_create(account=account, kind=kind)
        else:
            MutedKind.objects.filter(account=account, kind=kind).delete()
        return Response(status=204)
