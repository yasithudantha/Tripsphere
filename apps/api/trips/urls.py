from django.urls import path
from trips.views import (
    TripDetailView,
    TripListCreateView,
    TripMemberDetailView,
    TripMemberListCreateView,
)

urlpatterns = [
    path("trips/", TripListCreateView.as_view(), name="trip-list-create"),
    path("trips/<uuid:trip_id>/", TripDetailView.as_view(), name="trip-detail"),
    path("trips/<uuid:trip_id>/members/", TripMemberListCreateView.as_view(), name="trip-members"),
    path("trips/<uuid:trip_id>/members/<uuid:member_id>/", TripMemberDetailView.as_view(), name="trip-member-detail"),
]