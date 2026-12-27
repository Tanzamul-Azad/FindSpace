"""Staff lists by id and signed continuation keys for ordered result sets."""

from typing import Any

from django.core.signing import BadSignature, Signer
from rest_framework.request import Request

from .problems import ApiProblem

PAGE = 30


def before(request: Request) -> int | None:
    """The `before` query parameter: only rows with a smaller id."""
    value = request.query_params.get("before")
    if not value:
        return None
    if not value.isdecimal() or len(value) > 18:
        raise ApiProblem(400, "VALIDATION", errors=[{"field": "before", "code": "invalid"}])
    return int(value)


def cursor(scope: str, *position: Any) -> str:
    return Signer(salt=f"paging.v1:{scope}").sign_object(position)


def position(scope: str, token: str) -> list[Any]:
    if not token or len(token) > 512:
        raise ApiProblem(400, "INVALID_CURSOR")
    try:
        return list(Signer(salt=f"paging.v1:{scope}").unsign_object(token))
    except BadSignature:
        raise ApiProblem(400, "INVALID_CURSOR") from None
