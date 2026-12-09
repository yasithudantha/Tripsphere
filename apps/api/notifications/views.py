from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from notifications.alert_engine import evaluate_user_alerts
from notifications.models import AlertNotification, NotificationPreference
from notifications.serializers import (
    AlertNotificationSerializer,
    NotificationPreferenceSerializer,
)


def _list_payload(user, *, unread_only: bool = False, trip_id: str | None = None) -> dict:
    base_qs = AlertNotification.objects.select_related("trip").filter(
        recipient=user, is_dismissed=False
    )
    unread_count = base_qs.filter(is_read=False).count()

    qs = base_qs
    if unread_only:
        qs = qs.filter(is_read=False)
    if trip_id:
        qs = qs.filter(trip_id=trip_id)

    return {
        "unread_count": unread_count,
        "results": AlertNotificationSerializer(qs[:100], many=True).data,
    }


class NotificationListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        unread_only = request.query_params.get("unread_only", "").lower() in {"1", "true", "yes"}
        trip_id = request.query_params.get("trip_id") or None
        return Response(_list_payload(request.user, unread_only=unread_only, trip_id=trip_id))


class NotificationEvaluateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        trip_id = request.data.get("trip_id") or None
        touched = evaluate_user_alerts(request.user, trip_id=trip_id)
        payload = _list_payload(request.user, trip_id=trip_id)
        payload["evaluated_alerts"] = touched
        return Response(payload)


class NotificationDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, notification_id):
        alert = get_object_or_404(
            AlertNotification, id=notification_id, recipient=request.user
        )
        serializer = AlertNotificationSerializer(alert, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        if serializer.validated_data.get("is_read") is True and not alert.is_read:
            serializer.save(read_at_utc=timezone.now())
        else:
            serializer.save()

        return Response(AlertNotificationSerializer(alert).data)


class NotificationMarkAllReadView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        now = timezone.now()
        updated = AlertNotification.objects.filter(
            recipient=request.user, is_dismissed=False, is_read=False
        ).update(is_read=True, read_at_utc=now, updated_at=now)
        return Response({"marked_read": updated, "unread_count": 0})


class NotificationPreferenceView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        prefs, _ = NotificationPreference.objects.get_or_create(user=request.user)
        return Response(NotificationPreferenceSerializer(prefs).data)

    def patch(self, request):
        prefs, _ = NotificationPreference.objects.get_or_create(user=request.user)
        serializer = NotificationPreferenceSerializer(prefs, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)