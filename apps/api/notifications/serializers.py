from rest_framework import serializers
from notifications.models import AlertNotification, NotificationPreference


class NotificationPreferenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationPreference
        fields = [
            "id",
            "in_app_enabled",
            "cancellation_alerts_enabled",
            "schedule_conflict_alerts_enabled",
            "budget_alerts_enabled",
            "departure_reminders_enabled",
            "quiet_hours_start",
            "quiet_hours_end",
            "updated_at",
        ]
        read_only_fields = ["id", "updated_at"]


class AlertNotificationSerializer(serializers.ModelSerializer):
    trip_title = serializers.CharField(source="trip.title", read_only=True, default="")

    class Meta:
        model = AlertNotification
        fields = [
            "id",
            "trip",
            "trip_title",
            "category",
            "severity",
            "dedup_key",
            "title",
            "message",
            "action_url",
            "metadata_json",
            "is_read",
            "read_at_utc",
            "is_dismissed",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "trip",
            "trip_title",
            "category",
            "severity",
            "dedup_key",
            "title",
            "message",
            "action_url",
            "metadata_json",
            "read_at_utc",
            "created_at",
            "updated_at",
        ]