"""One bounded warning per screen per minute. Do not accept client exception text."""

import logging

from django.core.cache import cache
from drf_spectacular.utils import extend_schema
from redis.exceptions import RedisError
from rest_framework import serializers
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .csrf import CsrfProtected
from .idempotency import require_key
from .problems import ApiProblem

logger = logging.getLogger(__name__)


class ScreenSerializer(serializers.Serializer[dict[str, str]]):
    screen = serializers.ChoiceField(choices=["search", "page"])


class ClientErrorView(APIView):
    """Receive a coarse signal from the error boundary, with no URL, message or user identifier."""

    permission_classes = [AllowAny, CsrfProtected]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "client_errors"

    @extend_schema(request=ScreenSerializer, responses={204: None}, auth=[])
    def post(self, request: Request) -> Response:
        require_key(request)
        if not isinstance(request.data, dict) or set(request.data) != {"screen"}:
            raise ApiProblem(400, "INVALID")
        payload = ScreenSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        screen = payload.validated_data["screen"]
        try:
            if cache.add("boundary:v1:" + screen, True, 60):
                logger.warning("Browser error boundary screen=%s", screen)
        except (OSError, RedisError):
            # Never generate an unbounded stream of warnings when the cache is down.
            pass
        return Response(status=204)
