from django.urls import path
from bookings.views import (
    BookingDetailView,
    BookingListCreateView,
    TripCalendarIcsExportView,
)

urlpatterns = [
    path(
        "trips/<uuid:trip_id>/bookings/",
        BookingListCreateView.as_view(),
        name="trip-booking-list-create",
    ),
    path(
        "trips/<uuid:trip_id>/bookings/<uuid:booking_id>/",
        BookingDetailView.as_view(),
        name="trip-booking-detail",
    ),
    path(
        "trips/<uuid:trip_id>/calendar.ics",
        TripCalendarIcsExportView.as_view(),
        name="trip-calendar-ics",
    ),
]