from decimal import Decimal
from django.conf import settings
from django.db import models
from core.models import BaseUUIDModel


class Itinerary(BaseUUIDModel):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        ACTIVE = "ACTIVE", "Active"
        ARCHIVED = "ARCHIVED", "Archived"

    trip = models.ForeignKey(
        "trips.Trip", on_delete=models.CASCADE, related_name="itineraries"
    )
    version_number = models.PositiveIntegerField()
    title = models.CharField(max_length=200)
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.ACTIVE
    )
    notes = models.TextField(blank=True, default="")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.RESTRICT, related_name="created_itineraries"
    )

    class Meta:
        db_table = "itinerary"
        ordering = ["-version_number"]
        unique_together = ("trip", "version_number")

    def __str__(self) -> str:
        return f"{self.trip.title} — v{self.version_number} ({self.status})"


class ItineraryItem(BaseUUIDModel):
    class ItemType(models.TextChoices):
        FLIGHT = "FLIGHT", "Flight"
        LODGING = "LODGING", "Lodging"
        RAIL = "RAIL", "Rail"
        BUS = "BUS", "Bus"
        CAR_RENTAL = "CAR_RENTAL", "Car Rental"
        ACTIVITY = "ACTIVITY", "Activity"
        TRANSFER = "TRANSFER", "Transfer"
        MEAL = "MEAL", "Meal"

    itinerary = models.ForeignKey(
        Itinerary, on_delete=models.CASCADE, related_name="items"
    )
    offer_quote = models.ForeignKey(
        "suppliers.OfferQuote",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="itinerary_items",
    )
    item_type = models.CharField(max_length=24, choices=ItemType.choices)
    title = models.CharField(max_length=200)
    location_name = models.CharField(max_length=200, blank=True, default="")
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    start_at_utc = models.DateTimeField()
    end_at_utc = models.DateTimeField()
    iana_timezone = models.CharField(max_length=64, default="UTC")
    estimated_cost = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal("0.00")
    )
    currency = models.CharField(max_length=3, default="USD")
    source_mode = models.CharField(max_length=24, default="MANUAL")
    notes = models.TextField(blank=True, default="")

    class Meta:
        db_table = "itinerary_item"
        ordering = ["start_at_utc", "end_at_utc", "created_at"]

    def __str__(self) -> str:
        return f"{self.item_type}: {self.title}"