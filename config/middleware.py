import os
from http.cookies import Morsel

if "partitioned" not in Morsel._reserved:
    Morsel._reserved["partitioned"] = "Partitioned"
    Morsel._flags.add("partitioned")


class IframeCookieMiddleware:
    """
    Sets SameSite=None; Secure; Partitioned on Django session and CSRF cookies
    when served behind an HTTPS proxy (such as an embedded preview iframe),
    while preserving standard cookie behavior on local HTTP.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        forwarded_host = (
            (request.META.get("HTTP_X_FORWARDED_HOST") or "").split(",")[0].strip()
        )
        host_name = (forwarded_host or request.get_host()).split(":")[0]

        is_hosted_https = (
            request.is_secure()
            or request.META.get("HTTP_X_FORWARDED_PROTO") == "https"
            or (request.META.get("HTTP_ORIGIN") or "").startswith("https://")
            or (request.META.get("HTTP_REFERER") or "").startswith("https://")
            or host_name.endswith(".run.app")
            or (
                os.environ.get("APP_URL", "").startswith("https://")
                and host_name not in ("localhost", "127.0.0.1")
            )
        )

        if is_hosted_https:
            for name in ("sessionid", "csrftoken"):
                if name in response.cookies:
                    response.cookies[name]["samesite"] = "None"
                    response.cookies[name]["secure"] = True
                    response.cookies[name]["partitioned"] = True

        return response
