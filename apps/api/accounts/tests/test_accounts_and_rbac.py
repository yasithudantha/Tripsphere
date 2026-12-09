import pytest
from django.core.management import call_command
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.test import APIClient, APIRequestFactory, force_authenticate
from rest_framework.views import APIView

from accounts.models import AuditEvent, Role, TravelPreference, TravellerProfile, UserAccount, UserRole
from accounts.permissions import HasRole


class ReviewerOnlyProbeView(APIView):
    permission_classes = [IsAuthenticated, HasRole.with_roles("REVIEWER", "SYSTEM_ADMIN")]

    def get(self, request):
        return Response({"ok": True})


@pytest.mark.django_db
def test_register_creates_profile_traveller_role_and_audit():
    client = APIClient()
    res = client.post(
        "/api/v1/auth/register/",
        {"email": "alice@example.com", "full_name": "Alice Silva", "password": "Password123!"},
        format="json",
    )
    assert res.status_code == 201
    assert "TRAVELLER" in res.data["user"]["roles"]
    assert "access" in res.data["tokens"]

    user = UserAccount.objects.get(email="alice@example.com")
    assert TravellerProfile.objects.filter(user=user).exists()
    assert AuditEvent.objects.filter(actor_user=user, action="USER_REGISTERED").exists()


@pytest.mark.django_db
def test_login_and_logout_blacklists_refresh_token():
    UserAccount.objects.create_user(email="bob@example.com", full_name="Bob Perera", password="Password123!")
    client = APIClient()

    login_res = client.post(
        "/api/v1/auth/login/",
        {"email": "bob@example.com", "password": "Password123!"},
        format="json",
    )
    assert login_res.status_code == 200
    access = login_res.data["tokens"]["access"]
    refresh = login_res.data["tokens"]["refresh"]

    client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
    logout_res = client.post("/api/v1/auth/logout/", {"refresh": refresh}, format="json")
    assert logout_res.status_code == 200

    refresh_res = client.post("/api/v1/auth/refresh/", {"refresh": refresh}, format="json")
    assert refresh_res.status_code == 401


@pytest.mark.django_db
def test_seed_roles_and_rbac_permission_guard():
    call_command("seed_roles")
    assert Role.objects.count() == 7

    traveller = UserAccount.objects.create_user(
        email="traveller@example.com", full_name="Traveller User", password="Password123!"
    )
    reviewer = UserAccount.objects.create_user(
        email="reviewer@example.com", full_name="Reviewer User", password="Password123!"
    )
    reviewer_role = Role.objects.get(code=Role.Code.REVIEWER)
    UserRole.objects.create(user=reviewer, role=reviewer_role)

    factory = APIRequestFactory()
    view = ReviewerOnlyProbeView.as_view()

    req_denied = factory.get("/probe/")
    force_authenticate(req_denied, user=traveller)
    assert view(req_denied).status_code == 403

    req_allowed = factory.get("/probe/")
    force_authenticate(req_allowed, user=reviewer)
    assert view(req_allowed).status_code == 200


@pytest.mark.django_db
def test_audit_event_is_immutable():
    user = UserAccount.objects.create_user(email="audit@example.com", full_name="Audit User", password="Password123!")
    event = AuditEvent.objects.create(
        actor_user=user,
        correlation_id=user.id,
        action="TEST_EVENT",
        entity_type="UserAccount",
        entity_id=user.id,
    )
    event.reason = "Tampered reason"
    with pytest.raises(ValueError, match="immutable"):
        event.save()
    with pytest.raises(ValueError, match="cannot be deleted"):
        event.delete()


@pytest.mark.django_db
def test_profile_export_and_pii_erasure():
    client = APIClient()
    reg = client.post(
        "/api/v1/auth/register/",
        {"email": "erase@example.com", "full_name": "Erase Me", "password": "Password123!"},
        format="json",
    )
    user_id = reg.data["user"]["id"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {reg.data['tokens']['access']}")

    patch_res = client.patch(
        "/api/v1/profile/",
        {"home_airport_iata": "CMB", "preferred_currency": "LKR", "default_timezone": "Asia/Colombo"},
        format="json",
    )
    assert patch_res.status_code == 200
    assert patch_res.data["profile"]["home_airport_iata"] == "CMB"

    client.post(
        "/api/v1/profile/preferences/",
        {"category": "DIETARY", "preference_key": "Diet", "preference_value": "Vegan", "visibility": "SHARED"},
        format="json",
    )

    export_res = client.get("/api/v1/profile/export/")
    assert export_res.status_code == 200
    assert len(export_res.data["preferences"]) == 1

    del_res = client.delete("/api/v1/profile/")
    assert del_res.status_code == 200

    erased_user = UserAccount.objects.get(id=user_id)
    assert erased_user.is_active is False
    assert erased_user.email == f"deleted-{user_id}@redacted.local"
    assert TravelPreference.objects.filter(user=erased_user).count() == 0
    assert AuditEvent.objects.filter(entity_id=user_id, action="ACCOUNT_PII_ERASED").exists()