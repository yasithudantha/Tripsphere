from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status
from core.middleware import current_correlation_id

def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)
    cid = current_correlation_id.get() or "unknown"

    if response is not None:
        code = getattr(exc, "default_code", "API_ERROR").upper()
        message = str(exc.detail) if hasattr(exc, "detail") else "Request failed."
        response.data = {
            "error": {
                "code": code,
                "message": message,
                "details": response.data if isinstance(response.data, dict) else {},
                "correlation_id": cid,
            }
        }
        return response

    return Response(
        {
            "error": {
                "code": "INTERNAL_SERVER_ERROR",
                "message": "An unexpected internal error occurred.",
                "details": {},
                "correlation_id": cid,
            }
        },
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )