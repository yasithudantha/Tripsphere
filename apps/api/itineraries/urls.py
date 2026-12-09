from django.urls import path
from itineraries.views import (
    ItineraryCloneView,
    ItineraryDetailView,
    ItineraryItemCreateView,
    ItineraryItemDetailView,
    ItineraryListCreateView,
)

urlpatterns = [
    path(
        "trips/<uuid:trip_id>/itineraries/",
        ItineraryListCreateView.as_view(),
        name="itinerary-list-create",
    ),
    path(
        "trips/<uuid:trip_id>/itineraries/<uuid:itinerary_id>/",
        ItineraryDetailView.as_view(),
        name="itinerary-detail",
    ),
    path(
        "trips/<uuid:trip_id>/itineraries/<uuid:itinerary_id>/clone/",
        ItineraryCloneView.as_view(),
        name="itinerary-clone",
    ),
    path(
        "trips/<uuid:trip_id>/itineraries/<uuid:itinerary_id>/items/",
        ItineraryItemCreateView.as_view(),
        name="itinerary-item-create",
    ),
    path(
        "trips/<uuid:trip_id>/itineraries/<uuid:itinerary_id>/items/<uuid:item_id>/",
        ItineraryItemDetailView.as_view(),
        name="itinerary-item-detail",
    ),
]