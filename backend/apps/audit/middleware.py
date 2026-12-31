import threading

_request_local = threading.local()


def get_current_ip():
    return getattr(_request_local, "ip_address", None)


class AuditContextMiddleware:
    """Captures client IP address per request for audit logging."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        xff = request.META.get("HTTP_X_FORWARDED_FOR")
        _request_local.ip_address = xff.split(",")[0].strip() if xff else request.META.get("REMOTE_ADDR")
        try:
            return self.get_response(request)
        finally:
            _request_local.ip_address = None
