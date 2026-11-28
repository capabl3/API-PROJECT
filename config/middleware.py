class IframeCookieMiddleware:
    """
    Allows session and CSRF cookies to work when served inside an HTTPS
    preview iframe while keeping default cookie behavior on local HTTP.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if request.is_secure():
            for name in ("sessionid", "csrftoken"):
                if name in response.cookies:
                    response.cookies[name]["samesite"] = "None"
                    response.cookies[name]["secure"] = True
                    response.cookies[name]["partitioned"] = True
        return response
