from django.urls import path
from notifications.views import (
    NotificationDetailView,
    NotificationEvaluateView,
    NotificationListView,
    NotificationMarkAllReadView,
    NotificationPreferenceView,
)

urlpatterns = [
    path("notifications/", NotificationListView.as_view(), name="notification-list"),
    path(
        "notifications/evaluate/",
        NotificationEvaluateView.as_view(),
        name="notification-evaluate",
    ),
    path(
        "notifications/mark-all-read/",
        NotificationMarkAllReadView.as_view(),
        name="notification-mark-all-read",
    ),
    path(
        "notifications/preferences/",
        NotificationPreferenceView.as_view(),
        name="notification-preferences",
    ),
    path(
        "notifications/<uuid:notification_id>/",
        NotificationDetailView.as_view(),
        name="notification-detail",
    ),
]