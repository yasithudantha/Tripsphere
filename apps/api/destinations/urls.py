from django.urls import path
from destinations.views import (
    DestinationListView,
    DestinationPOIListView,
    DestinationWeatherView,
)

urlpatterns = [
    path("destinations/", DestinationListView.as_view(), name="destination-list"),
    path("destinations/<uuid:destination_id>/pois/", DestinationPOIListView.as_view(), name="destination-pois"),
    path("destinations/<uuid:destination_id>/weather/", DestinationWeatherView.as_view(), name="destination-weather"),
]