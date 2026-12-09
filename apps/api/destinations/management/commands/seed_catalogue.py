from datetime import datetime, timezone
from decimal import Decimal
from django.core.management.base import BaseCommand
from destinations.models import Destination, POI, WeatherSnapshot

SEED_DESTINATIONS = [
    {
        "name": "Colombo",
        "country_code": "LK",
        "iana_timezone": "Asia/Colombo",
        "latitude": Decimal("6.927079"),
        "longitude": Decimal("79.861244"),
        "climate_summary": "Tropical coastal hub with warm temperatures year-round and monsoon showers in May-June and October.",
        "pois": [
            ("osm-node-101", "Galle Face Green Promenade", "ATTRACTION", "6.924800", "79.844900", True, {"entry": "free"}),
            ("osm-node-102", "Colombo Fort Railway Station", "TRANSPORT", "6.933800", "79.850000", True, {"lines": "Main & Coastal"}),
            ("osm-node-103", "Pettah Floating Market & Bazaar", "SHOPPING", "6.935500", "79.855200", False, {"type": "market"}),
            ("osm-node-104", "Dutch Hospital Dining Precinct", "RESTAURANT", "6.933100", "79.843600", True, {"cuisine": "Sri Lankan & Seafood"}),
        ],
        "weather": [
            (1, "23.50", "31.00", "62.00", "Dry, sunny coastal weather ideal for city walking."),
            (6, "25.50", "30.00", "195.00", "Warm southwest monsoon showers; pack light rain gear."),
        ],
    },
    {
        "name": "Kandy",
        "country_code": "LK",
        "iana_timezone": "Asia/Colombo",
        "latitude": Decimal("7.290572"),
        "longitude": Decimal("80.633728"),
        "climate_summary": "Cooler central hill capital surrounded by misty mountains, tea estates, and sacred heritage sites.",
        "pois": [
            ("osm-node-201", "Temple of the Sacred Tooth Relic", "ATTRACTION", "7.293600", "80.641300", True, {"heritage": "UNESCO"}),
            ("osm-node-202", "Kandy Railway Station", "TRANSPORT", "7.289600", "80.632100", True, {"route": "Kandy-Ella Scenic Rail"}),
            ("osm-node-203", "Royal Botanic Gardens Peradeniya", "ATTRACTION", "7.268300", "80.596600", True, {"area_ha": 60}),
        ],
        "weather": [
            (1, "18.50", "27.50", "78.00", "Crisp mornings and pleasant daytime temperatures."),
            (6, "20.50", "26.50", "165.00", "Passing afternoon hill mist and light rain."),
        ],
    },
    {
        "name": "Ella",
        "country_code": "LK",
        "iana_timezone": "Asia/Colombo",
        "latitude": Decimal("6.866699"),
        "longitude": Decimal("81.046553"),
        "climate_summary": "Scenic mountain village famous for Nine Arches Bridge, Little Adam's Peak, and tea plantation trails.",
        "pois": [
            ("osm-node-301", "Nine Arches Bridge Viewpoint", "ATTRACTION", "6.876800", "81.060800", False, {"trail": "moderate"}),
            ("osm-node-302", "Ella Railway Station", "TRANSPORT", "6.872600", "81.047500", True, {"altitude_m": 1041}),
            ("osm-node-303", "Ella Village Organic Cafe", "RESTAURANT", "6.867200", "81.046800", True, {"dietary": "vegetarian-friendly"}),
        ],
        "weather": [
            (1, "16.00", "24.50", "90.00", "Cool highland air; great visibility for ridge hikes."),
            (6, "18.00", "25.00", "110.00", "Breezy afternoons with occasional cloud cover."),
        ],
    },
    {
        "name": "Tokyo",
        "country_code": "JP",
        "iana_timezone": "Asia/Tokyo",
        "latitude": Decimal("35.676423"),
        "longitude": Decimal("139.650027"),
        "climate_summary": "Four-season metropolis with crisp winters, cherry blossom springs, and humid summers.",
        "pois": [
            ("osm-node-401", "Senso-ji Temple Asakusa", "ATTRACTION", "35.714765", "139.796655", True, {"district": "Taito"}),
            ("osm-node-402", "Tokyo Central Station", "TRANSPORT", "35.681236", "139.767125", True, {"shinkansen": True}),
            ("osm-node-403", "Ginza Pedestrian Shopping Avenue", "SHOPPING", "35.671700", "139.764900", True, {"step_free": True}),
        ],
        "weather": [
            (1, "1.50", "9.80", "52.00", "Crisp, clear winter skies with low rainfall."),
            (4, "9.50", "19.20", "125.00", "Mild spring weather and cherry blossom season."),
        ],
    },
]


class Command(BaseCommand):
    help = "Seed attributed OpenStreetMap destinations, POIs, and Open-Meteo weather snapshots."

    def handle(self, *args, **options):
        now = datetime.now(timezone.utc)
        for item in SEED_DESTINATIONS:
            dest, _ = Destination.objects.update_or_create(
                name=item["name"],
                country_code=item["country_code"],
                defaults={
                    "iana_timezone": item["iana_timezone"],
                    "latitude": item["latitude"],
                    "longitude": item["longitude"],
                    "climate_summary": item["climate_summary"],
                    "source_attribution": "© OpenStreetMap contributors",
                },
            )
            for osm_id, p_name, cat, lat, lon, accessible, tags in item["pois"]:
                POI.objects.update_or_create(
                    destination=dest,
                    name=p_name,
                    defaults={
                        "osm_id": osm_id,
                        "category": cat,
                        "latitude": Decimal(lat),
                        "longitude": Decimal(lon),
                        "wheelchair_accessible": accessible,
                        "tags_json": tags,
                        "attribution": "© OpenStreetMap contributors",
                    },
                )
            for month, tmin, tmax, precip, summary in item["weather"]:
                WeatherSnapshot.objects.update_or_create(
                    destination=dest,
                    target_month=month,
                    defaults={
                        "temp_min_c": Decimal(tmin),
                        "temp_max_c": Decimal(tmax),
                        "precipitation_mm": Decimal(precip),
                        "summary": summary,
                        "source_attribution": "Open-Meteo.com (CC BY 4.0)",
                        "fetched_at": now,
                    },
                )
            self.stdout.write(f"[SEEDED] {dest.name} ({len(item['pois'])} POIs, {len(item['weather'])} weather snapshots)")