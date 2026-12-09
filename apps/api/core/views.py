import redis
from django.conf import settings
from django.db import connection
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

class HealthView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request):
        return Response({"status": "alive"})

class ReadinessView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request):
        checks = {"postgres": "error", "postgis": "error", "redis": "error"}
        healthy = True

        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1;")
                checks["postgres"] = "ok"
                cursor.execute("SELECT PostGIS_Version();")
                row = cursor.fetchone()
                checks["postgis"] = row[0] if row else "ok"
        except Exception as exc:
            checks["postgres"] = str(exc)
            healthy = False

        try:
            client = redis.from_url(settings.CELERY_BROKER_URL, socket_timeout=2)
            if client.ping():
                checks["redis"] = "ok"
        except Exception as exc:
            checks["redis"] = str(exc)
            healthy = False

        return Response(
            {"status": "ready" if healthy else "degraded", "dependencies": checks},
            status=status.HTTP_200_OK if healthy else status.HTTP_503_SERVICE_UNAVAILABLE,
        )