from unittest.mock import patch
from django.contrib.auth import get_user_model
import pytest
from rest_framework.test import APIClient
from trips.models import Trip, TripMember

User = get_user_model()


@pytest.fixture(autouse=True)
def mock_external_fx():
    with patch("budgets.fx_service._fetch_frankfurter_rate", return_value=None):
        yield


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def budget_trip_setup(api_client):
    organiser = User.objects.create_user(
        email="budget.organiser@tripsphere.local",
        password="StrongPassword123!",
        full_name="Budget Organiser",
    )
    participant = User.objects.create_user(
        email="budget.participant@tripsphere.local",
        password="StrongPassword123!",
        full_name="Budget Participant",
    )
    outsider = User.objects.create_user(
        email="budget.outsider@tripsphere.local",
        password="StrongPassword123!",
        full_name="Budget Outsider",
    )

    api_client.force_authenticate(user=organiser)
    res = api_client.post(
        "/api/v1/trips/",
        {
            "title": "Multi-Currency Budget Trip",
            "start_date": "2027-04-01",
            "end_date": "2027-04-07",
            "party_size": 2,
            "base_currency": "USD",
        },
        format="json",
    )
    assert res.status_code == 201
    trip = Trip.objects.get(id=res.data["id"])

    TripMember.objects.create(
        trip=trip,
        user=participant,
        member_role=TripMember.MemberRole.PARTICIPANT,
        invite_status=TripMember.InviteStatus.ACCEPTED,
    )
    return {
        "trip": trip,
        "organiser": organiser,
        "participant": participant,
        "outsider": outsider,
    }


@pytest.mark.django_db
def test_fx_snapshot_locks_historical_conversion_in_decimal(api_client, budget_trip_setup):
    trip = budget_trip_setup["trip"]
    api_client.force_authenticate(user=budget_trip_setup["organiser"])

    exp1 = api_client.post(
        f"/api/v1/trips/{trip.id}/expenses/",
        {
            "category": "LODGING",
            "title": "Paris Boutique Hotel",
            "status": "PAID",
            "original_amount": "100.00",
            "original_currency": "EUR",
            "incurred_date": "2027-04-01",
            "manual_fx_rate": "1.10000000",
        },
        format="json",
    )
    assert exp1.status_code == 201
    assert exp1.data["converted_amount_base"] == "110.00"
    assert exp1.data["fx_snapshot"]["source"] == "MANUAL_OVERRIDE"

    # Log second EUR expense at a new FX rate; first expense must stay locked at 110.00
    exp2 = api_client.post(
        f"/api/v1/trips/{trip.id}/expenses/",
        {
            "category": "FOOD",
            "title": "Bistro Dinner",
            "status": "PAID",
            "original_amount": "100.00",
            "original_currency": "EUR",
            "incurred_date": "2027-04-02",
            "manual_fx_rate": "1.25000000",
        },
        format="json",
    )
    assert exp2.status_code == 201
    assert exp2.data["converted_amount_base"] == "125.00"

    listed = api_client.get(f"/api/v1/trips/{trip.id}/expenses/").data
    by_id = {row["id"]: row for row in listed}
    assert by_id[exp1.data["id"]]["converted_amount_base"] == "110.00"
    assert by_id[exp2.data["id"]]["converted_amount_base"] == "125.00"


@pytest.mark.django_db
def test_budget_cap_thresholds_ok_warning_exceeded(api_client, budget_trip_setup):
    trip = budget_trip_setup["trip"]
    api_client.force_authenticate(user=budget_trip_setup["organiser"])

    cap_res = api_client.patch(
        f"/api/v1/trips/{trip.id}/budget/",
        {"total_cap": "1000.00", "alert_threshold_pct": 80},
        format="json",
    )
    assert cap_res.status_code == 200
    assert cap_res.data["summary"]["alert_level"] == "OK"

    # 500 / 1000 = 50% -> OK
    api_client.post(
        f"/api/v1/trips/{trip.id}/expenses/",
        {
            "category": "TRANSPORT",
            "title": "Flights",
            "status": "PAID",
            "original_amount": "500.00",
            "original_currency": "USD",
            "incurred_date": "2027-04-01",
        },
        format="json",
    )
    s1 = api_client.get(f"/api/v1/trips/{trip.id}/budget/").data["summary"]
    assert s1["alert_level"] == "OK"
    assert s1["utilization_pct"] == 50.0

    # +350 -> 850 / 1000 = 85% -> WARNING
    api_client.post(
        f"/api/v1/trips/{trip.id}/expenses/",
        {
            "category": "LODGING",
            "title": "Hotel Deposit",
            "status": "COMMITTED",
            "original_amount": "350.00",
            "original_currency": "USD",
            "incurred_date": "2027-04-02",
        },
        format="json",
    )
    s2 = api_client.get(f"/api/v1/trips/{trip.id}/budget/").data["summary"]
    assert s2["alert_level"] == "WARNING"
    assert s2["utilization_pct"] == 85.0

    # +200 -> 1050 / 1000 = 105% -> EXCEEDED
    api_client.post(
        f"/api/v1/trips/{trip.id}/expenses/",
        {
            "category": "ACTIVITIES",
            "title": "Heli Tour",
            "status": "PLANNED",
            "original_amount": "200.00",
            "original_currency": "USD",
            "incurred_date": "2027-04-03",
        },
        format="json",
    )
    s3 = api_client.get(f"/api/v1/trips/{trip.id}/budget/").data["summary"]
    assert s3["alert_level"] == "EXCEEDED"
    assert s3["remaining_cap"] == "-50.00"


@pytest.mark.django_db
def test_budget_summary_rolls_up_active_itinerary_baseline(api_client, budget_trip_setup):
    trip = budget_trip_setup["trip"]
    api_client.force_authenticate(user=budget_trip_setup["organiser"])

    itin = api_client.post(
        f"/api/v1/trips/{trip.id}/itineraries/",
        {"title": "Active Plan", "status": "ACTIVE"},
        format="json",
    ).data

    # 6000.00 LKR * 0.00333333 USD/LKR = 20.00 USD
    api_client.post(
        f"/api/v1/trips/{trip.id}/itineraries/{itin['id']}/items/",
        {
            "item_type": "RAIL",
            "title": "Odyssey Train",
            "start_at_utc": "2027-04-02T03:00:00Z",
            "end_at_utc": "2027-04-02T09:00:00Z",
            "iana_timezone": "Asia/Colombo",
            "estimated_cost": "6000.00",
            "currency": "LKR",
        },
        format="json",
    )

    budget_res = api_client.get(f"/api/v1/trips/{trip.id}/budget/")
    assert budget_res.status_code == 200
    assert budget_res.data["summary"]["itinerary_estimated_baseline"] == "20.00"


@pytest.mark.django_db
def test_expense_filtering_and_recalculation_on_patch(api_client, budget_trip_setup):
    trip = budget_trip_setup["trip"]
    api_client.force_authenticate(user=budget_trip_setup["organiser"])

    e1 = api_client.post(
        f"/api/v1/trips/{trip.id}/expenses/",
        {
            "category": "TRANSPORT",
            "title": "Airport Taxi",
            "status": "PAID",
            "original_amount": "40.00",
            "original_currency": "USD",
            "incurred_date": "2027-04-01",
        },
        format="json",
    ).data

    api_client.post(
        f"/api/v1/trips/{trip.id}/expenses/",
        {
            "category": "FOOD",
            "title": "Tea Tasting",
            "status": "PLANNED",
            "original_amount": "25.00",
            "original_currency": "USD",
            "incurred_date": "2027-04-02",
        },
        format="json",
    )

    filtered = api_client.get(
        f"/api/v1/trips/{trip.id}/expenses/?category=FOOD&status=PLANNED"
    ).data
    assert len(filtered) == 1
    assert filtered[0]["title"] == "Tea Tasting"

    patched = api_client.patch(
        f"/api/v1/trips/{trip.id}/expenses/{e1['id']}/",
        {"original_amount": "55.50"},
        format="json",
    )
    assert patched.status_code == 200
    assert patched.data["converted_amount_base"] == "55.50"


@pytest.mark.django_db
def test_fx_rates_endpoint_and_validation(api_client, budget_trip_setup):
    api_client.force_authenticate(user=budget_trip_setup["organiser"])

    ok_res = api_client.get("/api/v1/fx/rates/?from=USD&to=USD")
    assert ok_res.status_code == 200
    assert ok_res.data["rate"] == "1.00000000"
    assert ok_res.data["source"] == "IDENTITY"

    bad_res = api_client.get("/api/v1/fx/rates/?from=INVALID&to=USD")
    assert bad_res.status_code == 400


@pytest.mark.django_db
def test_budget_rbac_and_idor_isolation(api_client, budget_trip_setup):
    trip = budget_trip_setup["trip"]

    # Outsider receives 404
    api_client.force_authenticate(user=budget_trip_setup["outsider"])
    assert api_client.get(f"/api/v1/trips/{trip.id}/budget/").status_code == 404
    assert api_client.get(f"/api/v1/trips/{trip.id}/expenses/").status_code == 404

    # Participant can view budget (200) but gets 403 on write
    api_client.force_authenticate(user=budget_trip_setup["participant"])
    assert api_client.get(f"/api/v1/trips/{trip.id}/budget/").status_code == 200
    assert (
        api_client.patch(
            f"/api/v1/trips/{trip.id}/budget/",
            {"total_cap": "500.00"},
            format="json",
        ).status_code
        == 403
    )