from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from core.views import HealthView, ReadinessView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("healthz", HealthView.as_view(), name="healthz"),
    path("readyz", ReadinessView.as_view(), name="readyz"),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/v1/", include("accounts.urls")),
    path("api/v1/", include("trips.urls")),
    path("api/v1/", include("destinations.urls")),
    path("api/v1/", include("suppliers.urls")),
    path("api/v1/", include("itineraries.urls")),
    path("api/v1/", include("budgets.urls")),
    path("api/v1/", include("bookings.urls")),
    path("api/v1/", include("notifications.urls")),
]