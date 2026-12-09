from django.urls import path
from suppliers.views import (
    OfferCompareView,
    OfferSearchView,
    SupplierProviderListView,
    SupplierProviderUpdateView,
)

urlpatterns = [
    path("suppliers/", SupplierProviderListView.as_view(), name="supplier-list"),
    path("suppliers/<uuid:provider_id>/", SupplierProviderUpdateView.as_view(), name="supplier-update"),
    path("offers/search/", OfferSearchView.as_view(), name="offer-search"),
    path("offers/compare/", OfferCompareView.as_view(), name="offer-compare"),
]