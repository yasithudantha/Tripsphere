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
def notif_setup(api_client):
    organiser = User.objects.create_user(
        email="notif.organiser@tripsphere.local",
        password="StrongPassword123!",
        full_name="Notif Organiser",
    )
    invitee = User.objects.create_user(
        email="notif.invitee@tripsphere.local",
        password="StrongPassword123!",
        full_name="Notif Invitee",
    )

    api_client.force_authenticate(user=organiser)
    res = api_client.post(
        "/api/v1/trips/",
        {
            "title": "Alert Engine Test Journey",
            "start_date": "2027-06-01",
            "end_date": "2027-06-05",
            "party_size": 2,
            "base_currency": "USD",
        },
        format="json",
    )
    assert res.status_code == 201
    trip = Trip.objects.get(id=res.data["id"])
    return {"trip": trip, "organiser": organiser, "invitee": invitee}


@pytest.mark.django_db
def test_alert_engine_detects_cancellation_schedule_and_budget_risks(api_client, notif_setup):
    trip = notif_setup["trip"]
    api_client.force_authenticate(user=notif_setup["organiser"])
    now = datetime.now(dt_timezone.utc)

    # 1. Booking with cancellation deadline in 6 hours
    api_client.post(
        f"/api/v1/trips/{trip.id}/bookings/",
        {
            "booking_type": "LODGING",
            "title": "Cliffside Hotel",
            "confirmation_code": "PNR-CLIFF-1",
            "status": "CONFIRMED",
            "start_at_utc": (now + timedelta(days=10)).isoformat(),
            "end_at_utc": (now + timedelta(days=12)).isoformat(),
            "refundability": "FULL_REFUND",
            "cancellation_deadline_utc": (now + timedelta(hours=6)).isoformat(),
        },
        format="json",
    )

    # 2. Active itinerary with overlapping segments (M05 conflict)
    itin = api_client.post(
        f"/api/v1/trips/{trip.id}/itineraries/",
        {"title": "Conflicted Plan", "status": "ACTIVE"},
        format="json",
    ).data
    api_client.post(
        f"/api/v1/trips/{trip.id}/itineraries/{itin['id']}/items/",
        {
            "item_type": "RAIL",
            "title": "Train A",
            "start_at_utc": "2027-06-02T04:00:00Z",
            "end_at_utc": "2027-06-02T07:00:00Z",
            "iana_timezone": "UTC",
        },
        format="json",
    )
    api_client.post(
        f"/api/v1/trips/{trip.id}/itineraries/{itin['id']}/items/",
        {
            "item_type": "ACTIVITY",
            "title": "Overlap Tour B",
            "start_at_utc": "2027-06-02T06:00:00Z",
            "end_at_utc": "2027-06-02T08:00:00Z",
            "iana_timezone": "UTC",
        },
        format="json",
    )

    # 3. Budget cap exceeded (M07)
    api_client.patch(
        f"/api/v1/trips/{trip.id}/budget/",
        {"total_cap": "100.00", "alert_threshold_pct": 80},
        format="json",
    )
    api_client.post(
        f"/api/v1/trips/{trip.id}/expenses/",
        {
            "category": "LODGING",
            "title": "Deposit",
            "status": "PAID",
            "original_amount": "150.00",
            "original_currency": "USD",
            "incurred_date": "2027-06-01",
        },
        format="json",
    )

    eval_res = api_client.post("/api/v1/notifications/evaluate/", {}, format="json")
    assert eval_res.status_code == 200
    categories = {row["category"] for row in eval_res.data["results"]}
    assert "CANCELLATION_DEADLINE" in categories
    assert "SCHEDULE_CONFLICT" in categories
    assert "BUDGET_ALERT" in categories


@pytest.mark.django_db
def test_alert_evaluation_is_idempotent_via_dedup_key(api_client, notif_setup):
    trip = notif_setup["trip"]
    api_client.force_authenticate(user=notif_setup["organiser"])

    api_client.post(
        f"/api/v1/trips/{trip.id}/bookings/",
        {
            "booking_type": "FLIGHT",
            "title": "Held Seat",
            "status": "HOLD",
            "start_at_utc": "2027-06-01T08:00:00Z",
            "end_at_utc": "2027-06-01T10:00:00Z",
        },
        format="json",
    )

    first = api_client.post("/api/v1/notifications/evaluate/", {}, format="json").data
    second = api_client.post("/api/v1/notifications/evaluate/", {}, format="json").data
    assert first["unread_count"] == 1
    assert second["unread_count"] == 1
    assert len(second["results"]) == 1


@pytest.mark.django_db
def test_mark_read_dismiss_and_mark_all_read_lifecycle(api_client, notif_setup):
    trip = notif_setup["trip"]
    api_client.force_authenticate(user=notif_setup["organiser"])

    api_client.post(
        f"/api/v1/trips/{trip.id}/bookings/",
        {
            "booking_type": "FLIGHT",
            "title": "Held Flight 1",
            "status": "HOLD",
            "start_at_utc": "2027-06-01T08:00:00Z",
            "end_at_utc": "2027-06-01T10:00:00Z",
        },
        format="json",
    )
    api_client.post(
        f"/api/v1/trips/{trip.id}/bookings/",
        {
            "booking_type": "RAIL",
            "title": "Held Train 2",
            "status": "HOLD",
            "start_at_utc": "2027-06-02T08:00:00Z",
            "end_at_utc": "2027-06-02T10:00:00Z",
        },
        format="json",
    )

    feed = api_client.post("/api/v1/notifications/evaluate/", {}, format="json").data
    assert feed["unread_count"] == 2
    first_id = feed["results"][0]["id"]
    second_id = feed["results"][1]["id"]

    # Mark first read
    patch_res = api_client.patch(
        f"/api/v1/notifications/{first_id}/", {"is_read": True}, format="json"
    )
    assert patch_res.status_code == 200
    assert patch_res.data["is_read"] is True
    assert patch_res.data["read_at_utc"] is not None

    # Mark all remaining read
    all_res = api_client.post("/api/v1/notifications/mark-all-read/", {}, format="json")
    assert all_res.status_code == 200
    assert all_res.data["unread_count"] == 0

    # Dismiss second alert and verify re-evaluation respects dismissal
    dismiss_res = api_client.patch(
        f"/api/v1/notifications/{second_id}/", {"is_dismissed": True}, format="json"
    )
    assert dismiss_res.status_code == 200
    re_eval = api_client.post("/api/v1/notifications/evaluate/", {}, format="json").data
    assert len(re_eval["results"]) == 1


@pytest.mark.django_db
def test_notification_preferences_suppress_disabled_rule_categories(api_client, notif_setup):
    trip = notif_setup["trip"]
    api_client.force_authenticate(user=notif_setup["organiser"])

    pref_res = api_client.patch(
        "/api/v1/notifications/preferences/",
        {"cancellation_alerts_enabled": False},
        format="json",
    )
    assert pref_res.status_code == 200
    assert pref_res.data["cancellation_alerts_enabled"] is False

    api_client.post(
        f"/api/v1/trips/{trip.id}/bookings/",
        {
            "booking_type": "FLIGHT",
            "title": "Suppressed Hold",
            "status": "HOLD",
            "start_at_utc": "2027-06-01T08:00:00Z",
            "end_at_utc": "2027-06-01T10:00:00Z",
        },
        format="json",
    )

    feed = api_client.post("/api/v1/notifications/evaluate/", {}, format="json").data
    assert feed["unread_count"] == 0


@pytest.mark.django_db
def test_pending_trip_invite_generates_alert_for_invitee(api_client, notif_setup):
    trip = notif_setup["trip"]
    invitee = notif_setup["invitee"]
    TripMember.objects.create(
        trip=trip,
        user=invitee,
        member_role=TripMember.MemberRole.PARTICIPANT,
        invite_status=TripMember.InviteStatus.INVITED,
    )

    api_client.force_authenticate(user=invitee)
    feed = api_client.post("/api/v1/notifications/evaluate/", {}, format="json").data
    assert feed["unread_count"] == 1
    assert feed["results"][0]["category"] == "TRIP_INVITE"


@pytest.mark.django_db
def test_notification_idor_isolation_blocks_other_users(api_client, notif_setup):
    trip = notif_setup["trip"]
    api_client.force_authenticate(user=notif_setup["organiser"])
    api_client.post(
        f"/api/v1/trips/{trip.id}/bookings/",
        {
            "booking_type": "FLIGHT",
            "title": "Private Hold",
            "status": "HOLD",
            "start_at_utc": "2027-06-01T08:00:00Z",
            "end_at_utc": "2027-06-01T10:00:00Z",
        },
        format="json",
    )
    alert_id = api_client.post("/api/v1/notifications/evaluate/", {}, format="json").data[
        "results"
    ][0]["id"]

    api_client.force_authenticate(user=notif_setup["invitee"])
    res = api_client.patch(
        f"/api/v1/notifications/{alert_id}/", {"is_read": True}, format="json"
    )
    assert res.status_code == 404