import pytest
from rest_framework.test import APIClient
from accounts.models import TravelPreference, UserAccount


def _auth_client(email: str, full_name: str) -> tuple[APIClient, UserAccount]:
    user = UserAccount.objects.create_user(email=email, full_name=full_name, password="Password123!")
    client = APIClient()
    res = client.post("/api/v1/auth/login/", {"email": email, "password": "Password123!"}, format="json")
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['tokens']['access']}")
    return client, user


@pytest.mark.django_db
def test_trip_crud_decimal_budget_and_status_transitions():
    client, _ = _auth_client("organiser@example.com", "Trip Organiser")

    create_res = client.post(
        "/api/v1/trips/",
        {
            "title": "Sigiriya Heritage Tour",
            "start_date": "2027-03-01",
            "end_date": "2027-03-05",
            "party_size": 3,
            "base_currency": "USD",
            "budget_cap": "1250.50",
        },
        format="json",
    )
    assert create_res.status_code == 201
    trip_id = create_res.data["id"]
    assert create_res.data["budget_cap"] == "1250.50"
    assert create_res.data["my_role"] == "ORGANISER"

    for next_status in ["ACTIVE", "COMPLETED", "ARCHIVED"]:
        step = client.patch(f"/api/v1/trips/{trip_id}/", {"status": next_status}, format="json")
        assert step.status_code == 200
        assert step.data["status"] == next_status

    invalid = client.patch(f"/api/v1/trips/{trip_id}/", {"status": "DRAFT"}, format="json")
    assert invalid.status_code == 400


@pytest.mark.django_db
def test_idor_blocks_non_members_with_404():
    owner_client, _ = _auth_client("owner@example.com", "Owner User")
    outsider_client, _ = _auth_client("outsider@example.com", "Outsider User")

    trip = owner_client.post(
        "/api/v1/trips/",
        {
            "title": "Private Retreat",
            "start_date": "2027-04-10",
            "end_date": "2027-04-12",
            "party_size": 1,
            "base_currency": "USD",
            "budget_cap": "500.00",
        },
        format="json",
    ).data

    assert outsider_client.get(f"/api/v1/trips/{trip['id']}/").status_code == 404
    assert outsider_client.patch(f"/api/v1/trips/{trip['id']}/", {"title": "Hacked"}, format="json").status_code == 404
    assert outsider_client.delete(f"/api/v1/trips/{trip['id']}/").status_code == 404
    assert outsider_client.get(f"/api/v1/trips/{trip['id']}/members/").status_code == 404


@pytest.mark.django_db
def test_group_members_see_shared_but_not_private_preferences():
    org_client, _ = _auth_client("org@example.com", "Organiser One")
    mate_client, mate_user = _auth_client("mate@example.com", "Teammate Two")

    TravelPreference.objects.create(
        user=mate_user,
        category=TravelPreference.Category.SEATING,
        preference_key="Seat",
        preference_value="Aisle",
        visibility=TravelPreference.Visibility.SHARED,
    )
    TravelPreference.objects.create(
        user=mate_user,
        category=TravelPreference.Category.BUDGET_TIER,
        preference_key="MaxSpend",
        preference_value="200",
        visibility=TravelPreference.Visibility.PRIVATE,
    )

    trip_id = org_client.post(
        "/api/v1/trips/",
        {
            "title": "Galle Coast Weekend",
            "start_date": "2027-05-01",
            "end_date": "2027-05-03",
            "party_size": 2,
            "base_currency": "LKR",
            "budget_cap": "80000.00",
        },
        format="json",
    ).data["id"]

    invite = org_client.post(
        f"/api/v1/trips/{trip_id}/members/",
        {"email": "mate@example.com", "member_role": "PARTICIPANT"},
        format="json",
    ).data

    accept = mate_client.patch(
        f"/api/v1/trips/{trip_id}/members/{invite['id']}/",
        {"invite_status": "ACCEPTED"},
        format="json",
    )
    assert accept.status_code == 200

    members = org_client.get(f"/api/v1/trips/{trip_id}/members/").data
    mate_entry = next(m for m in members if m["email"] == "mate@example.com")
    shared_keys = [p["preference_key"] for p in mate_entry["shared_preferences"]]
    assert shared_keys == ["Seat"]


@pytest.mark.django_db
def test_cannot_remove_or_demote_last_organiser():
    org_client, _ = _auth_client("sole_org@example.com", "Sole Organiser")
    trip_id = org_client.post(
        "/api/v1/trips/",
        {
            "title": "Solo Expedition",
            "start_date": "2027-06-01",
            "end_date": "2027-06-04",
            "party_size": 1,
            "base_currency": "USD",
            "budget_cap": "900.00",
        },
        format="json",
    ).data["id"]

    members = org_client.get(f"/api/v1/trips/{trip_id}/members/").data
    org_member_id = members[0]["id"]

    demote = org_client.patch(
        f"/api/v1/trips/{trip_id}/members/{org_member_id}/",
        {"member_role": "PARTICIPANT"},
        format="json",
    )
    assert demote.status_code == 400

    remove = org_client.delete(f"/api/v1/trips/{trip_id}/members/{org_member_id}/")
    assert remove.status_code == 400