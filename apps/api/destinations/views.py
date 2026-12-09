from decimal import Decimal, InvalidOperation
from django.db.models import Q
from django.db.models.expressions import RawSQL
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from destinations.models import Destination, POI, WeatherSnapshot
from destinations.serializers import (
    DestinationSerializer,
    POISerializer,
    WeatherSnapshotSerializer,
)


class DestinationListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = Destination.objects.all()
        q = request.query_params.get("q", "").strip()
        if q:
            qs = qs.filter(Q(name__icontains=q) | Q(country_code__iexact=q))
        return Response(DestinationSerializer(qs, many=True).data)


class DestinationPOIListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, destination_id):
        destination = get_object_or_404(Destination, id=destination_id)
        qs = POI.objects.filter(destination=destination)

        category = request.query_params.get("category", "").strip().upper()
        if category:
            if category not in POI.Category.values:
                raise ValidationError({"category": f"Invalid category. Allowed: {', '.join(POI.Category.values)}"})
            qs = qs.filter(category=category)

        wheelchair = request.query_params.get("wheelchair_accessible", "").strip().lower()
        if wheelchair in {"true", "1", "yes"}:
            qs = qs.filter(wheelchair_accessible=True)

        # Determine reference point (custom lat/lon or destination center)
        try:
            ref_lat = float(request.query_params.get("lat", destination.latitude))
            ref_lon = float(request.query_params.get("lon", destination.longitude))
        except ValueError:
            raise ValidationError({"detail": "lat and lon must be valid decimal coordinates."})

        point_sql = (
            "ST_Distance("
            "ST_SetSRID(ST_MakePoint(longitude::double precision, latitude::double precision), 4326)::geography, "
            "ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography"
            ") / 1000.0"
        )
        qs = qs.annotate(distance_km=RawSQL(point_sql, [ref_lon, ref_lat]))

        radius_raw = request.query_params.get("radius_km", "").strip()
        if radius_raw:
            try:
                radius_km = Decimal(radius_raw)
                if radius_km <= 0:
                    raise ValueError
            except (InvalidOperation, ValueError):
                raise ValidationError({"radius_km": "radius_km must be a positive number."})

            radius_meters = float(radius_km) * 1000.0
            qs = qs.extra(
                where=[
                    "ST_DWithin("
                    "ST_SetSRID(ST_MakePoint(longitude::double precision, latitude::double precision), 4326)::geography, "
                    "ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography, "
                    "%s)"
                ],
                params=[ref_lon, ref_lat, radius_meters],
            )

        qs = qs.order_by("distance_km", "name")
        return Response(
            {
                "destination": DestinationSerializer(destination).data,
                "attribution": "© OpenStreetMap contributors",
                "results": POISerializer(qs, many=True).data,
            }
        )


class DestinationWeatherView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, destination_id):
        destination = get_object_or_404(Destination, id=destination_id)
        qs = WeatherSnapshot.objects.filter(destination=destination)

        month_raw = request.query_params.get("month", "").strip()
        if month_raw:
            try:
                month = int(month_raw)
                if not 1 <= month <= 12:
                    raise ValueError
            except ValueError:
                raise ValidationError({"month": "month must be an integer between 1 and 12."})
            qs = qs.filter(target_month=month)

        return Response(
            {
                "destination": DestinationSerializer(destination).data,
                "source_attribution": "Open-Meteo.com (CC BY 4.0)",
                "results": WeatherSnapshotSerializer(qs, many=True).data,
            }
        )