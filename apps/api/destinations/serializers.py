from rest_framework import serializers
from destinations.models import Destination, POI, WeatherSnapshot


class DestinationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Destination
        fields = [
            "id",
            "name",
            "country_code",
            "iana_timezone",
            "latitude",
            "longitude",
            "climate_summary",
            "source_attribution",
        ]


class POISerializer(serializers.ModelSerializer):
    distance_km = serializers.SerializerMethodField()

    class Meta:
        model = POI
        fields = [
            "id",
            "destination",
            "osm_id",
            "name",
            "category",
            "latitude",
            "longitude",
            "wheelchair_accessible",
            "tags_json",
            "attribution",
            "distance_km",
        ]

    def get_distance_km(self, obj) -> float | None:
        dist = getattr(obj, "distance_km", None)
        return round(float(dist), 2) if dist is not None else None


class WeatherSnapshotSerializer(serializers.ModelSerializer):
    disclaimer = serializers.SerializerMethodField()

    class Meta:
        model = WeatherSnapshot
        fields = [
            "id",
            "destination",
            "target_month",
            "temp_min_c",
            "temp_max_c",
            "precipitation_mm",
            "summary",
            "source_attribution",
            "fetched_at",
            "disclaimer",
        ]

    def get_disclaimer(self, obj) -> str:
        return "Seasonal climate guidance from cached Open-Meteo records; actual weather is not guaranteed."