"""Keep authenticated responses and failures out of browser and shared HTTP caches."""

from collections.abc import Callable

from django.http import HttpRequest
from django.http.response import HttpResponseBase
from django.utils.cache import patch_vary_headers


def private_responses(
    get_response: Callable[[HttpRequest], HttpResponseBase],
) -> Callable[[HttpRequest], HttpResponseBase]:
    def middleware(request: HttpRequest) -> HttpResponseBase:
        response = get_response(request)
        if request.path_info.startswith("/v1/"):
            directives = {s.strip().lower() for s in response.get("Cache-Control", "").split(",")}
            public = (
                request.method in {"GET", "HEAD"}
                and response.status_code == 200
                and "public" in directives
            )
            if not public:
                if "no-store" not in directives or "public" in directives:
                    response["Cache-Control"] = "private, no-store"
                patch_vary_headers(response, ("Cookie",))
        return response

    return middleware
