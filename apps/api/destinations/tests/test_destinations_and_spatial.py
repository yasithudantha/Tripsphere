import pytest
from django.core.management import call_command
from rest_framework.test import APIClient
from accounts.models import UserAccount
from destinations.models import Destination


def _auth_client(email: str = "explorer@example.com") -> APIClient:
    UserAccount.objects.create_user(email=email, full_name="Explorer User", password="Password123!")
    client = APIClient()
    res = client.post("/api/v1/auth/login/", {"email": email, "password": "Password123!"}, format="json")
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['tokens']['access']}")
    return client


@pytest.mark.django_db
def test_seed_catalogue_and_destination_search():
    call_command("seed_catalogue")
    assert Destination.objects.count() == 4

    client = _auth_client("dest_search@example.com")
    res = client.get("/api/v1/destinations/?q=Kandy")
    assert res.status_code == 200
    assert len(res.data) == 1
    assert res.data[0]["name"] == "Kandy"
    assert res.data[0]["iana_timezone"] == "Asia/Colombo"


@pytest.mark.django_db
def test_postgis_radius_and_accessibility_filtering():
    call_command("seed_catalogue")
    kandy = Destination.objects.get(name="Kandy", country_code="LK")
    client = _auth_client("spatial@example.com")

    # Within 2.5 km of Kandy center: Temple (~0.9 km) & Station (~0.2 km) are included;
    # Royal Botanic Gardens Peradeniya (~4.8 km) is excluded.
    res = client.get(f"/api/v1/destinations/{kandy.id}/pois/?radius_km=2.5&wheelchair_accessible=true")
    assert res.status_code == 200
    assert res.data["attribution"] == "© OpenStreetMap contributors"

    poi_names = [item["name"] for item in res.data["results"]]
    assert "Temple of the Sacred Tooth Relic" in poi_names
    assert "Kandy Railway Station" in poi_names
    assert "Royal Botanic Gardens Peradeniya" not in poi_names
    assert res.data["results"][0]["distance_km"] <= res.data["results"][1]["distance_km"]


@pytest.mark.django_db
def test_cached_weather_guidance_and_attribution():
    call_command("seed_catalogue")
    tokyo = Destination.objects.get(name="Tokyo", country_code="JP")
    client = _auth_client("weather@example.com")

    res = client.get(f"/api/v1/destinations/{tokyo.id}/weather/?month=4")
    assert res.status_code == 200
    assert res.data["source_attribution"] == "Open-Meteo.com (CC BY 4.0)"
    assert len(res.data["results"]) == 1
    assert res.data["results"][0]["target_month"] == 4
    assert "not guaranteed" in res.data["results"][0]["disclaimer"]