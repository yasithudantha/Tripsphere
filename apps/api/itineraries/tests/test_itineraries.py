from django.contrib.auth import get_user_model
import pytest
from rest_framework.test import APIClient
from trips.models import Trip, TripMember

User = get_user_model()


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def trip_setup(api_client):
    organiser = User.objects.create_user(
        email="itin.organiser@tripsphere.local",
        password="StrongPassword123!",
        full_name="Itin Organiser",
    )
    participant = User.objects.create_user(
        email="itin.participant@tripsphere.local",
        password="StrongPassword123!",
        full_name="Itin Participant",
    )
    outsider = User.objects.create_user(
        email="itin.outsider@tripsphere.local",
        password="StrongPassword123!",
        full_name="Itin Outsider",
    )

    api_client.force_authenticate(user=organiser)
    res = api_client.post(
        "/api/v1/trips/",
        {
            "title": "Hill Country Expedition",
            "start_date": "2027-03-10",
            "end_date": "2027-03-14",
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
def test_create_versioned_itineraries_and_single_active_invariant(api_client, trip_setup):
    trip = trip_setup["trip"]
    api_client.force_authenticate(user=trip_setup["organiser"])

    r1 = api_client.post(
        f"/api/v1/trips/{trip.id}/itineraries/",
        {"title": "Route v1", "status": "ACTIVE"},
        format="json",
    )
    assert r1.status_code == 201
    assert r1.data["version_number"] == 1
    assert r1.data["status"] == "ACTIVE"

    r2 = api_client.post(
        f"/api/v1/trips/{trip.id}/itineraries/",
        {"title": "Route v2", "status": "ACTIVE"},
        format="json",
    )
    assert r2.status_code == 201
    assert r2.data["version_number"] == 2
    assert r2.data["status"] == "ACTIVE"

    r1_check = api_client.get(f"/api/v1/trips/{trip.id}/itineraries/{r1.data['id']}/")
    assert r1_check.status_code == 200
    assert r1_check.data["status"] == "ARCHIVED"


@pytest.mark.django_db
def test_deterministic_validator_catches_overlap_and_outside_dates(api_client, trip_setup):
    trip = trip_setup["trip"]
    api_client.force_authenticate(user=trip_setup["organiser"])

    itin = api_client.post(
        f"/api/v1/trips/{trip.id}/itineraries/",
        {"title": "Validation Check"},
        format="json",
    ).data

    # Segment 1: Valid train segment
    api_client.post(
        f"/api/v1/trips/{trip.id}/itineraries/{itin['id']}/items/",
        {
            "item_type": "RAIL",
            "title": "Morning Scenic Train",
            "start_at_utc": "2027-03-11T03:00:00Z",
            "end_at_utc": "2027-03-11T08:00:00Z",
            "iana_timezone": "Asia/Colombo",
            "estimated_cost": "20.00",
            "currency": "USD",
        },
        format="json",
    )

    # Segment 2: Overlaps Segment 1 by 30 mins
    api_client.post(
        f"/api/v1/trips/{trip.id}/itineraries/{itin['id']}/items/",
        {
            "item_type": "MEAL",
            "title": "Overlapping Lunch",
            "start_at_utc": "2027-03-11T07:30:00Z",
            "end_at_utc": "2027-03-11T09:00:00Z",
            "iana_timezone": "Asia/Colombo",
        },
        format="json",
    )

    # Segment 3: Outside trip window (2027-03-20 > 2027-03-14)
    res = api_client.post(
        f"/api/v1/trips/{trip.id}/itineraries/{itin['id']}/items/",
        {
            "item_type": "ACTIVITY",
            "title": "Late Excursion",
            "start_at_utc": "2027-03-20T04:00:00Z",
            "end_at_utc": "2027-03-20T06:00:00Z",
            "iana_timezone": "Asia/Colombo",
        },
        format="json",
    )
    assert res.status_code == 201
    validation = res.data["validation"]
    assert validation["is_valid"] is False
    assert validation["error_count"] == 2
    codes = {issue["code"] for issue in validation["issues"]}
    assert "OVERLAPPING_SEGMENTS" in codes
    assert "OUTSIDE_TRIP_DATES" in codes


@pytest.mark.django_db
def test_deterministic_validator_flight_buffer_and_transit_speed_warnings(api_client, trip_setup):
    trip = trip_setup["trip"]
    api_client.force_authenticate(user=trip_setup["organiser"])

    itin = api_client.post(
        f"/api/v1/trips/{trip.id}/itineraries/",
        {"title": "Buffer & Transit Warnings"},
        format="json",
    ).data

    # Activity in Colombo ending 45 mins before flight (< 90 min airport buffer)
    api_client.post(
        f"/api/v1/trips/{trip.id}/itineraries/{itin['id']}/items/",
        {
            "item_type": "ACTIVITY",
            "title": "Colombo Fort Walk",
            "latitude": "6.934400",
            "longitude": "79.842800",
            "start_at_utc": "2027-03-11T04:00:00Z",
            "end_at_utc": "2027-03-11T05:15:00Z",
            "iana_timezone": "Asia/Colombo",
        },
        format="json",
    )

    api_client.post(
        f"/api/v1/trips/{trip.id}/itineraries/{itin['id']}/items/",
        {
            "item_type": "FLIGHT",
            "title": "CMB Regional Hop",
            "start_at_utc": "2027-03-11T06:00:00Z",
            "end_at_utc": "2027-03-11T07:00:00Z",
            "iana_timezone": "Asia/Colombo",
        },
        format="json",
    )

    api_client.post(
        f"/api/v1/trips/{trip.id}/itineraries/{itin['id']}/items/",
        {
            "item_type": "ACTIVITY",
            "title": "Jaffna Fort Tour",
            "latitude": "9.661500",
            "longitude": "80.025500",
            "start_at_utc": "2027-03-11T07:30:00Z",
            "end_at_utc": "2027-03-11T09:30:00Z",
            "iana_timezone": "Asia/Colombo",
        },
        format="json",
    )

    # Followed 30 mins later by ground meal 304 km away in Colombo (> 120 km/h)
    res = api_client.post(
        f"/api/v1/trips/{trip.id}/itineraries/{itin['id']}/items/",
        {
            "item_type": "MEAL",
            "title": "Colombo Harbour Dinner",
            "latitude": "6.934400",
            "longitude": "79.842800",
            "start_at_utc": "2027-03-11T10:00:00Z",
            "end_at_utc": "2027-03-11T11:00:00Z",
            "iana_timezone": "Asia/Colombo",
        },
        format="json",
    )
    validation = res.data["validation"]
    assert validation["is_valid"] is True
    assert validation["warning_count"] >= 2
    codes = {issue["code"] for issue in validation["issues"]}
    assert "INSUFFICIENT_FLIGHT_BUFFER" in codes
    assert "IMPOSSIBLE_TRANSIT_SPEED" in codes


@pytest.mark.django_db
def test_lodging_multi_day_span_does_not_trigger_false_overlap(api_client, trip_setup):
    trip = trip_setup["trip"]
    api_client.force_authenticate(user=trip_setup["organiser"])

    itin = api_client.post(
        f"/api/v1/trips/{trip.id}/itineraries/",
        {"title": "Multi-day Stay"},
        format="json",
    ).data

    # 3-day lodging stay
    api_client.post(
        f"/api/v1/trips/{trip.id}/itineraries/{itin['id']}/items/",
        {
            "item_type": "LODGING",
            "title": "Ella Eco Resort",
            "start_at_utc": "2027-03-10T09:00:00Z",
            "end_at_utc": "2027-03-13T06:00:00Z",
            "iana_timezone": "Asia/Colombo",
        },
        format="json",
    )

    # Daytime activity during lodging stay
    res = api_client.post(
        f"/api/v1/trips/{trip.id}/itineraries/{itin['id']}/items/",
        {
            "item_type": "ACTIVITY",
            "title": "Little Adam's Peak Hike",
            "start_at_utc": "2027-03-11T02:00:00Z",
            "end_at_utc": "2027-03-11T05:00:00Z",
            "iana_timezone": "Asia/Colombo",
        },
        format="json",
    )
    assert res.data["validation"]["is_valid"] is True
    assert res.data["validation"]["error_count"] == 0


@pytest.mark.django_db
def test_clone_itinerary_duplicates_items_into_draft_version(api_client, trip_setup):
    trip = trip_setup["trip"]
    api_client.force_authenticate(user=trip_setup["organiser"])

    v1 = api_client.post(
        f"/api/v1/trips/{trip.id}/itineraries/",
        {"title": "Baseline"},
        format="json",
    ).data

    api_client.post(
        f"/api/v1/trips/{trip.id}/itineraries/{v1['id']}/items/",
        {
            "item_type": "MEAL",
            "title": "Welcome Dinner",
            "start_at_utc": "2027-03-10T13:00:00Z",
            "end_at_utc": "2027-03-10T14:30:00Z",
            "iana_timezone": "Asia/Colombo",
        },
        format="json",
    )

    clone_res = api_client.post(
        f"/api/v1/trips/{trip.id}/itineraries/{v1['id']}/clone/",
        {},
        format="json",
    )
    assert clone_res.status_code == 201
    assert clone_res.data["version_number"] == 2
    assert clone_res.data["status"] == "DRAFT"
    assert len(clone_res.data["items"]) == 1
    assert clone_res.data["items"][0]["title"] == "Welcome Dinner"


@pytest.mark.django_db
def test_rbac_and_idor_isolation_on_itineraries(api_client, trip_setup):
    trip = trip_setup["trip"]
    api_client.force_authenticate(user=trip_setup["organiser"])
    itin = api_client.post(
        f"/api/v1/trips/{trip.id}/itineraries/",
        {"title": "Protected Plan"},
        format="json",
    ).data

    # Outsider gets 404 (IDOR protection)
    api_client.force_authenticate(user=trip_setup["outsider"])
    outsider_res = api_client.get(f"/api/v1/trips/{trip.id}/itineraries/{itin['id']}/")
    assert outsider_res.status_code == 404

    # Participant can read (200) but cannot mutate (403)
    api_client.force_authenticate(user=trip_setup["participant"])
    read_res = api_client.get(f"/api/v1/trips/{trip.id}/itineraries/{itin['id']}/")
    assert read_res.status_code == 200

    write_res = api_client.post(
        f"/api/v1/trips/{trip.id}/itineraries/{itin['id']}/items/",
        {
            "item_type": "MEAL",
            "title": "Unauthorized Edit",
            "start_at_utc": "2027-03-11T12:00:00Z",
            "end_at_utc": "2027-03-11T13:00:00Z",
            "iana_timezone": "UTC",
        },
        format="json",
    )
    assert write_res.status_code == 403