from django.db import models
from core.models import BaseUUIDModel


class Destination(BaseUUIDModel):
    name = models.CharField(max_length=150)
    country_code = models.CharField(max_length=2)
    iana_timezone = models.CharField(max_length=64)
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    climate_summary = models.TextField(blank=True, default="")
    source_attribution = models.CharField(
        max_length=255, default="© OpenStreetMap contributors"
    )

    class Meta:
        db_table = "destination"
        ordering = ["name"]
        unique_together = ("name", "country_code")

    def __str__(self) -> str:
        return f"{self.name}, {self.country_code}"


class POI(BaseUUIDModel):
    class Category(models.TextChoices):
        ATTRACTION = "ATTRACTION", "Attraction"
        RESTAURANT = "RESTAURANT", "Restaurant"
        SHOPPING = "SHOPPING", "Shopping"
        STAY = "STAY", "Stay"
        TRANSPORT = "TRANSPORT", "Transport"

    destination = models.ForeignKey(
        Destination, on_delete=models.CASCADE, related_name="pois"
    )
    osm_id = models.CharField(max_length=64, blank=True, default="")
    name = models.CharField(max_length=200)
    category = models.CharField(max_length=32, choices=Category.choices)
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    wheelchair_accessible = models.BooleanField(default=False)
    tags_json = models.JSONField(default=dict, blank=True)
    attribution = models.CharField(
        max_length=255, default="© OpenStreetMap contributors"
    )

    class Meta:
        db_table = "poi"
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.category})"


class WeatherSnapshot(BaseUUIDModel):
    destination = models.ForeignKey(
        Destination, on_delete=models.CASCADE, related_name="weather_snapshots"
    )
    target_month = models.PositiveSmallIntegerField()
    temp_min_c = models.DecimalField(max_digits=5, decimal_places=2)
    temp_max_c = models.DecimalField(max_digits=5, decimal_places=2)
    precipitation_mm = models.DecimalField(max_digits=6, decimal_places=2)
    summary = models.TextField()
    source_attribution = models.CharField(
        max_length=255, default="Open-Meteo.com (CC BY 4.0)"
    )
    fetched_at = models.DateTimeField()

    class Meta:
        db_table = "weather_snapshot"
        ordering = ["target_month"]
        unique_together = ("destination", "target_month")