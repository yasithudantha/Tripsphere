from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from accounts.views import (
    LoginView,
    LogoutView,
    PreferenceDeleteView,
    PreferenceListCreateView,
    ProfileExportView,
    ProfileView,
    RegisterView,
)

urlpatterns = [
    path("auth/register/", RegisterView.as_view(), name="auth-register"),
    path("auth/login/", LoginView.as_view(), name="auth-login"),
    path("auth/refresh/", TokenRefreshView.as_view(), name="auth-refresh"),
    path("auth/logout/", LogoutView.as_view(), name="auth-logout"),
    path("profile/", ProfileView.as_view(), name="profile-detail"),
    path("profile/export/", ProfileExportView.as_view(), name="profile-export"),
    path("profile/preferences/", PreferenceListCreateView.as_view(), name="profile-preferences"),
    path("profile/preferences/<uuid:pref_id>/", PreferenceDeleteView.as_view(), name="profile-preference-delete"),
]