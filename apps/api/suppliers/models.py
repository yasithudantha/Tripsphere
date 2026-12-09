from decimal import Decimal
from django.conf import settings
from django.db import models
from core.models import BaseUUIDModel


class SupplierProvider(BaseUUIDModel):
    class Vertical(models.TextChoices):
        FLIGHT = "FLIGHT", "Flight"
        HOTEL = "HOTEL", "Hotel"
        RAIL = "RAIL", "Rail"
        BUS = "BUS", "Bus"
        CAR_RENTAL = "CAR_RENTAL", "Car Rental"
        EVENT = "EVENT", "Event"

    class SourceMode(models.TextChoices):
        SIMULATED = "SIMULATED", "Simulated"
        SANDBOX = "SANDBOX", "Sandbox"
        MANUAL_FALLBACK = "MANUAL_FALLBACK", "Manual Fallback"

    code = models.CharField(max_length=32, unique=True)
    name = models.CharField(max_length=150)
    vertical = models.CharField(max_length=24, choices=Vertical.choices)
    source_mode = models.CharField(
        max_length=24, choices=SourceMode.choices, default=SourceMode.SIMULATED
    )
    is_enabled = models.BooleanField(default=True)
    config_json = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "supplier_provider"
        ordering = ["vertical", "code"]

    def __str__(self) -> str:
        return f"{self.code} ({self.vertical} - {self.source_mode})"


class OfferQuote(BaseUUIDModel):
    trip = models.ForeignKey(
        "trips.Trip", null=True, blank=True, on_delete=models.SET_NULL, related_name="offer_quotes"
    )
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="offer_quotes"
    )
    provider = models.ForeignKey(
        SupplierProvider, on_delete=models.RESTRICT, related_name="quotes"
    )
    vertical = models.CharField(max_length=24, choices=SupplierProvider.Vertical.choices)
    source_mode = models.CharField(max_length=24, choices=SupplierProvider.SourceMode.choices)
    external_offer_ref = models.CharField(max_length=100)
    title = models.CharField(max_length=200)
    origin_code = models.CharField(max_length=64, blank=True, default="")
    destination_code = models.CharField(max_length=64)
    departure_or_checkin_utc = models.DateTimeField()
    arrival_or_checkout_utc = models.DateTimeField()
    iana_timezone = models.CharField(max_length=64, default="UTC")
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    taxes_and_fees = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    total_price = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default="USD")
    cancellation_policy = models.CharField(max_length=255)
    metadata_json = models.JSONField(default=dict, blank=True)
    expires_at = models.DateTimeField()

    class Meta:
        db_table = "offer_quote"
        ordering = ["total_price", "departure_or_checkin_utc"]