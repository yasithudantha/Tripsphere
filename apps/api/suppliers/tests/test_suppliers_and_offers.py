from decimal import Decimal
import pytest
from django.core.management import call_command
from rest_framework.test import APIClient
from accounts.models import AuditEvent, Role, UserAccount, UserRole
from suppliers.models import SupplierProvider


def _auth_client(email: str, full_name: str = "Test User") -> tuple[APIClient, UserAccount]:
    user = UserAccount.objects.create_user(email=email, full_name=full_name, password="Password123!")
    client = APIClient()
    res = client.post("/api/v1/auth/login/", {"email": email, "password": "Password123!"}, format="json")
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['tokens']['access']}")
    return client, user


@pytest.mark.django_db
def test_seed_suppliers_and_admin_rbac_guard():
    call_command("seed_roles")
    call_command("seed_suppliers")
    assert SupplierProvider.objects.count() == 6

    provider = SupplierProvider.objects.get(code="SIM_RAIL")
    traveller_client, _ = _auth_client("trav_sup@example.com")
    denied = traveller_client.patch(
        f"/api/v1/suppliers/{provider.id}/",
        {"source_mode": "SANDBOX"},
        format="json",
    )
    assert denied.status_code == 403

    admin_client, admin_user = _auth_client("sup_admin@example.com", "Supplier Admin")
    sup_role = Role.objects.get(code=Role.Code.SUPPLIER_ADMIN)
    UserRole.objects.create(user=admin_user, role=sup_role)

    allowed = admin_client.patch(
        f"/api/v1/suppliers/{provider.id}/",
        {"source_mode": "SANDBOX"},
        format="json",
    )
    assert allowed.status_code == 200
    assert allowed.data["source_mode"] == "SANDBOX"
    assert AuditEvent.objects.filter(entity_id=provider.id, action="SUPPLIER_PROVIDER_UPDATED").exists()


@pytest.mark.django_db
def test_deterministic_offer_search_and_comparison():
    call_command("seed_suppliers")
    client, _ = _auth_client("buyer@example.com", "Offer Buyer")

    payload = {
        "vertical": "RAIL",
        "origin": "Kandy",
        "destination": "Ella",
        "start_date": "2027-01-12",
        "end_date": "2027-01-12",
        "party_size": 2,
        "currency": "LKR",
        "iana_timezone": "Asia/Colombo",
    }
    first = client.post("/api/v1/offers/search/", payload, format="json")
    second = client.post("/api/v1/offers/search/", payload, format="json")

    assert first.status_code == 200
    assert first.data["count"] == 3
    assert first.data["results"][0]["source_mode"] == "SIMULATED"
    assert first.data["results"][0]["total_price"] == second.data["results"][0]["total_price"]

    offer_a = first.data["results"][0]
    offer_b = first.data["results"][2]
    compare = client.post(
        "/api/v1/offers/compare/",
        {"offer_ids": [offer_a["id"], offer_b["id"]]},
        format="json",
    )
    assert compare.status_code == 200
    assert compare.data["cheapest_offer_id"] == offer_a["id"]
    expected_spread = Decimal(offer_b["total_price"]) - Decimal(offer_a["total_price"])
    assert compare.data["price_spread"] == f"{expected_spread:.2f}"


@pytest.mark.django_db
def test_offer_search_blocks_unauthorized_trip_id_with_404():
    call_command("seed_suppliers")
    owner_client, _ = _auth_client("trip_owner@example.com")
    outsider_client, _ = _auth_client("trip_outsider@example.com")

    trip_id = owner_client.post(
        "/api/v1/trips/",
        {
            "title": "Owner Trip",
            "start_date": "2027-07-01",
            "end_date": "2027-07-05",
            "party_size": 1,
            "base_currency": "USD",
            "budget_cap": "1000.00",
        },
        format="json",
    ).data["id"]

    res = outsider_client.post(
        "/api/v1/offers/search/",
        {
            "trip_id": trip_id,
            "vertical": "FLIGHT",
            "origin": "CMB",
            "destination": "NRT",
            "start_date": "2027-07-01",
            "end_date": "2027-07-05",
            "party_size": 1,
            "currency": "USD",
        },
        format="json",
    )
    assert res.status_code == 404