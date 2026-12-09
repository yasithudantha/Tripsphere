from decimal import Decimal
from django.conf import settings
from django.db import models
from core.models import BaseUUIDModel


class TripBudget(BaseUUIDModel):
    trip = models.OneToOneField(
        "trips.Trip", on_delete=models.CASCADE, related_name="budget"
    )
    total_cap = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True
    )
    alert_threshold_pct = models.PositiveSmallIntegerField(default=80)
    notes = models.TextField(blank=True, default="")
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="updated_trip_budgets",
    )

    class Meta:
        db_table = "trip_budget"

    def __str__(self) -> str:
        return f"Budget({self.trip.title}: {self.total_cap} {self.trip.base_currency})"


class FxRateSnapshot(BaseUUIDModel):
    source_currency = models.CharField(max_length=3, db_index=True)
    target_currency = models.CharField(max_length=3, db_index=True)
    rate = models.DecimalField(max_digits=16, decimal_places=8)
    source = models.CharField(max_length=32, default="OFFLINE_REFERENCE")
    fetched_at_utc = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "fx_rate_snapshot"
        ordering = ["-fetched_at_utc"]

    def __str__(self) -> str:
        return f"1 {self.source_currency} = {self.rate} {self.target_currency} ({self.source})"


class ExpenseEntry(BaseUUIDModel):
    class Category(models.TextChoices):
        TRANSPORT = "TRANSPORT", "Transport"
        LODGING = "LODGING", "Lodging"
        FOOD = "FOOD", "Food & Dining"
        ACTIVITIES = "ACTIVITIES", "Activities"
        SHOPPING = "SHOPPING", "Shopping"
        FEES = "FEES", "Visas & Fees"
        OTHER = "OTHER", "Other"

    class Status(models.TextChoices):
        PLANNED = "PLANNED", "Planned"
        COMMITTED = "COMMITTED", "Committed"
        PAID = "PAID", "Paid"

    trip = models.ForeignKey(
        "trips.Trip", on_delete=models.CASCADE, related_name="expenses"
    )
    itinerary_item = models.ForeignKey(
        "itineraries.ItineraryItem",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="expenses",
    )
    fx_snapshot = models.ForeignKey(
        FxRateSnapshot,
        on_delete=models.RESTRICT,
        related_name="expense_entries",
    )
    category = models.CharField(
        max_length=20, choices=Category.choices, default=Category.OTHER
    )
    title = models.CharField(max_length=200)
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.PAID
    )
    original_amount = models.DecimalField(max_digits=12, decimal_places=2)
    original_currency = models.CharField(max_length=3)
    converted_amount_base = models.DecimalField(max_digits=12, decimal_places=2)
    base_currency = models.CharField(max_length=3)
    incurred_date = models.DateField()
    paid_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="paid_expenses",
    )
    notes = models.TextField(blank=True, default="")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.RESTRICT,
        related_name="created_expenses",
    )

    class Meta:
        db_table = "expense_entry"
        ordering = ["-incurred_date", "-created_at"]

    def __str__(self) -> str:
        return f"{self.title}: {self.original_amount} {self.original_currency}"