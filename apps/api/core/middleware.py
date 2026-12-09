import uuid
from contextvars import ContextVar

current_correlation_id: ContextVar[str] = ContextVar("current_correlation_id", default="")

class CorrelationIdMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        incoming = request.headers.get("X-Correlation-ID", "")
        try:
            cid = str(uuid.UUID(incoming))
        except ValueError:
            cid = str(uuid.uuid4())

        token = current_correlation_id.set(cid)
        request.correlation_id = cid
        try:
            response = self.get_response(request)
            response["X-Correlation-ID"] = cid
            return response
        finally:
            current_correlation_id.reset(token)