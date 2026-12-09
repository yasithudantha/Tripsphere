from django.conf import settings
from django.db import models
from core.models import BaseUUIDModel


class NotificationPreference(BaseUUIDModel):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notification_preferences",
    )
    in_app_enabled = models.BooleanField(default=True)
    cancellation_alerts_enabled = models.BooleanField(default=True)
    schedule_conflict_alerts_enabled = models.BooleanField(default=True)
    budget_alerts_enabled = models.BooleanField(default=True)
    departure_reminders_enabled = models.BooleanField(default=True)
    quiet_hours_start = models.TimeField(null=True, blank=True)
    quiet_hours_end = models.TimeField(null=True, blank=True)

    class Meta:
        db_table = "notification_preference"

    def __str__(self) -> str:
        return f"NotificationPreference({self.user.email})"


class AlertNotification(BaseUUIDModel):
    class Category(models.TextChoices):
        CANCELLATION_DEADLINE = "CANCELLATION_DEADLINE", "Cancellation Deadline"
        BOOKING_HOLD = "BOOKING_HOLD", "Booking Hold"
        DEPARTURE_REMINDER = "DEPARTURE_REMINDER", "Departure Reminder"
        SCHEDULE_CONFLICT = "SCHEDULE_CONFLICT", "Schedule Conflict"
        BUDGET_ALERT = "BUDGET_ALERT", "Budget Alert"
        TRIP_INVITE = "TRIP_INVITE", "Trip Invitation"
        SYSTEM = "SYSTEM", "System"

    class Severity(models.TextChoices):
        INFO = "INFO", "Info"
        WARNING = "WARNING", "Warning"
        CRITICAL = "CRITICAL", "Critical"

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    trip = models.ForeignKey(
        "trips.Trip",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    category = models.CharField(
        max_length=32, choices=Category.choices, default=Category.SYSTEM
    )
    severity = models.CharField(
        max_length=16, choices=Severity.choices, default=Severity.INFO
    )
    dedup_key = models.CharField(max_length=160, db_index=True)
    title = models.CharField(max_length=200)
    message = models.TextField()
    action_url = models.CharField(max_length=300, blank=True, default="")
    metadata_json = models.JSONField(default=dict, blank=True)
    is_read = models.BooleanField(default=False, db_index=True)
    read_at_utc = models.DateTimeField(null=True, blank=True)
    is_dismissed = models.BooleanField(default=False, db_index=True)

    class Meta:
        db_table = "alert_notification"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["recipient", "dedup_key"],
                name="uq_alert_notification_recipient_dedup",
            )
        ]

    def __str__(self) -> str:
        return f"[{self.severity}] {self.title} -> {self.recipient.email}"