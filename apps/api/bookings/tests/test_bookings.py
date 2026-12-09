from datetime import datetime, timedelta, timezone as dt_timezone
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
def booking_setup(api_client):
    organiser = User.objects.create_user(
        email="book.organiser@tripsphere.local",
        password="StrongPassword123!",
        full_name="Booking Organiser",
    )
    participant = User.objects.create_user(
        email="book.participant@tripsphere.local",
        password="StrongPassword123!",
        full_name="Booking Participant",
    )
    outsider = User.objects.create_user(
        email="book.outsider@tripsphere.local",
        password="StrongPassword123!",
        full_name="Booking Outsider",
    )

    api_client.force_authenticate(user=organiser)
    res = api_client.post(
        "/api/v1/trips/",
        {
            "title": "Booking Wallet Expedition",
            "start_date": "2027-05-01",
            "end_date": "2027-05-06",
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
def test_create_booking_with_budget_sync_creates_locked_expense(api_client, booking_setup):
    trip = booking_setup["trip"]
    api_client.force_authenticate(user=booking_setup["organiser"])

    res = api_client.post(
        f"/api/v1/trips/{trip.id}/bookings/",
        {
            "booking_type": "LODGING",
            "title": "Kandy Heritage Suite",
            "provider_name": "Agoda",
            "confirmation_code": "PNR-KND-501",
            "status": "CONFIRMED",
            "location_name": "Kandy, Sri Lanka",
            "start_at_utc": "2027-05-01T08:30:00Z",
            "end_at_utc": "2027-05-03T05:30:00Z",
            "iana_timezone": "Asia/Colombo",
            "total_amount": "240.00",
            "currency": "USD",
            "refundability": "FULL_REFUND",
            "sync_to_budget": True,
        },
        format="json",
    )
    assert res.status_code == 201
    assert res.data["confirmation_code"] == "PNR-KND-501"
    assert res.data["linked_expense"] is not None

    budget_res = api_client.get(f"/api/v1/trips/{trip.id}/budget/")
    assert budget_res.status_code == 200
    assert budget_res.data["summary"]["committed_total"] == "240.00"


@pytest.mark.django_db
def test_cancellation_window_policy_evaluation_states(api_client, booking_setup):
    trip = booking_setup["trip"]
    api_client.force_authenticate(user=booking_setup["organiser"])
    now = datetime.now(dt_timezone.utc)

    # 1. Expiring within 24h -> EXPIRING_SOON
    soon_deadline = (now + timedelta(hours=8)).isoformat()
    r1 = api_client.post(
        f"/api/v1/trips/{trip.id}/bookings/",
        {
            "booking_type": "LODGING",
            "title": "Soon Cutoff Hotel",
            "start_at_utc": (now + timedelta(days=5)).isoformat(),
            "end_at_utc": (now + timedelta(days=6)).isoformat(),
            "refundability": "FULL_REFUND",
            "cancellation_deadline_utc": soon_deadline,
        },
        format="json",
    )
    assert r1.status_code == 201
    assert r1.data["policy_evaluation"]["cancellation_window_status"] == "EXPIRING_SOON"
    assert r1.data["policy_evaluation"]["is_cancellable_free"] is True

    # 2. Past deadline -> DEADLINE_PASSED
    past_deadline = (now - timedelta(hours=3)).isoformat()
    r2 = api_client.post(
        f"/api/v1/trips/{trip.id}/bookings/",
        {
            "booking_type": "RAIL",
            "title": "Late Rail Pass",
            "start_at_utc": (now + timedelta(days=5)).isoformat(),
            "end_at_utc": (now + timedelta(days=5, hours=4)).isoformat(),
            "refundability": "FULL_REFUND",
            "cancellation_deadline_utc": past_deadline,
        },
        format="json",
    )
    assert r2.status_code == 201
    assert r2.data["policy_evaluation"]["cancellation_window_status"] == "DEADLINE_PASSED"
    assert r2.data["policy_evaluation"]["is_cancellable_free"] is False

    # 3. Non-refundable -> NON_REFUNDABLE
    r3 = api_client.post(
        f"/api/v1/trips/{trip.id}/bookings/",
        {
            "booking_type": "FLIGHT",
            "title": "Promo Airfare",
            "start_at_utc": (now + timedelta(days=5)).isoformat(),
            "end_at_utc": (now + timedelta(days=5, hours=2)).isoformat(),
            "refundability": "NON_REFUNDABLE",
        },
        format="json",
    )
    assert r3.status_code == 201
    assert r3.data["policy_evaluation"]["cancellation_window_status"] == "NON_REFUNDABLE"


@pytest.mark.django_db
def test_booking_patch_updates_linked_expense_to_paid_when_ticketed(api_client, booking_setup):
    trip = booking_setup["trip"]
    api_client.force_authenticate(user=booking_setup["organiser"])

    created = api_client.post(
        f"/api/v1/trips/{trip.id}/bookings/",
        {
            "booking_type": "RAIL",
            "title": "Ella Odyssey Express",
            "status": "CONFIRMED",
            "start_at_utc": "2027-05-03T03:00:00Z",
            "end_at_utc": "2027-05-03T09:00:00Z",
            "total_amount": "50.00",
            "currency": "USD",
            "sync_to_budget": True,
        },
        format="json",
    ).data

    patched = api_client.patch(
        f"/api/v1/trips/{trip.id}/bookings/{created['id']}/",
        {"status": "TICKETED", "confirmation_code": "TKT-9988"},
        format="json",
    )
    assert patched.status_code == 200
    assert patched.data["status"] == "TICKETED"

    summary = api_client.get(f"/api/v1/trips/{trip.id}/budget/").data["summary"]
    assert summary["paid_total"] == "50.00"
    assert summary["committed_total"] == "0.00"


@pytest.mark.django_db
def test_ics_calendar_export_includes_bookings_and_active_itinerary_items(api_client, booking_setup):
    trip = booking_setup["trip"]
    api_client.force_authenticate(user=booking_setup["organiser"])

    api_client.post(
        f"/api/v1/trips/{trip.id}/bookings/",
        {
            "booking_type": "LODGING",
            "title": "Ella Cloud Resort",
            "confirmation_code": "PNR-CLOUD-7",
            "status": "CONFIRMED",
            "location_name": "Ella",
            "start_at_utc": "2027-05-02T09:00:00Z",
            "end_at_utc": "2027-05-04T06:00:00Z",
        },
        format="json",
    )

    itin = api_client.post(
        f"/api/v1/trips/{trip.id}/itineraries/",
        {"title": "Active Schedule", "status": "ACTIVE"},
        format="json",
    ).data

    api_client.post(
        f"/api/v1/trips/{trip.id}/itineraries/{itin['id']}/items/",
        {
            "item_type": "ACTIVITY",
            "title": "Nine Arches Sunrise",
            "location_name": "Demodara",
            "start_at_utc": "2027-05-03T00:30:00Z",
            "end_at_utc": "2027-05-03T02:30:00Z",
            "iana_timezone": "Asia/Colombo",
        },
        format="json",
    )

    res = api_client.get(f"/api/v1/trips/{trip.id}/calendar.ics")
    assert res.status_code == 200
    assert "text/calendar" in res["Content-Type"]
    body = res.content.decode("utf-8")
    assert "BEGIN:VCALENDAR" in body
    assert "SUMMARY:[LODGING] Ella Cloud Resort (PNR-CLOUD-7)" in body
    assert "SUMMARY:[PLAN] Nine Arches Sunrise" in body
    assert "END:VCALENDAR" in body


@pytest.mark.django_db
def test_booking_filtering_and_validation_rejects_inverted_window(api_client, booking_setup):
    trip = booking_setup["trip"]
    api_client.force_authenticate(user=booking_setup["organiser"])

    bad = api_client.post(
        f"/api/v1/trips/{trip.id}/bookings/",
        {
            "booking_type": "FLIGHT",
            "title": "Invalid Flight",
            "start_at_utc": "2027-05-02T10:00:00Z",
            "end_at_utc": "2027-05-02T08:00:00Z",
        },
        format="json",
    )
    assert bad.status_code == 400


@pytest.mark.django_db
def test_booking_rbac_and_idor_isolation(api_client, booking_setup):
    trip = booking_setup["trip"]

    # Outsider gets 404
    api_client.force_authenticate(user=booking_setup["outsider"])
    assert api_client.get(f"/api/v1/trips/{trip.id}/bookings/").status_code == 404
    assert api_client.get(f"/api/v1/trips/{trip.id}/calendar.ics").status_code == 404

    # Participant can read (200) but cannot create (403)
    api_client.force_authenticate(user=booking_setup["participant"])
    assert api_client.get(f"/api/v1/trips/{trip.id}/bookings/").status_code == 200
    assert (
        api_client.post(
            f"/api/v1/trips/{trip.id}/bookings/",
            {
                "booking_type": "BUS",
                "title": "Unauthorized Bus",
                "start_at_utc": "2027-05-02T08:00:00Z",
                "end_at_utc": "2027-05-02T10:00:00Z",
            },
            format="json",
        ).status_code
        == 403
    )