from django.conf import settings
from django.db import models
from core.models import BaseUUIDModel


class BookingRecord(BaseUUIDModel):
    class BookingType(models.TextChoices):
        FLIGHT = "FLIGHT", "Flight"
        LODGING = "LODGING", "Lodging"
        RAIL = "RAIL", "Rail"
        BUS = "BUS", "Bus"
        CAR_RENTAL = "CAR_RENTAL", "Car Rental"
        ACTIVITY = "ACTIVITY", "Activity"
        TRANSFER = "TRANSFER", "Transfer"
        INSURANCE = "INSURANCE", "Travel Insurance"
        OTHER = "OTHER", "Other"

    class Status(models.TextChoices):
        HOLD = "HOLD", "On Hold"
        CONFIRMED = "CONFIRMED", "Confirmed"
        TICKETED = "TICKETED", "Ticketed"
        CANCELLED = "CANCELLED", "Cancelled"
        COMPLETED = "COMPLETED", "Completed"

    class Refundability(models.TextChoices):
        FULL_REFUND = "FULL_REFUND", "Full Refund Before Deadline"
        PARTIAL_REFUND = "PARTIAL_REFUND", "Partial Refund"
        NON_REFUNDABLE = "NON_REFUNDABLE", "Non-Refundable"

    trip = models.ForeignKey(
        "trips.Trip", on_delete=models.CASCADE, related_name="bookings"
    )
    itinerary_item = models.ForeignKey(
        "itineraries.ItineraryItem",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="bookings",
    )
    supplier_provider = models.ForeignKey(
        "suppliers.SupplierProvider",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="bookings",
    )
    booking_type = models.CharField(
        max_length=20, choices=BookingType.choices, default=BookingType.OTHER
    )
    title = models.CharField(max_length=200)
    provider_name = models.CharField(max_length=160, blank=True, default="")
    confirmation_code = models.CharField(max_length=80, blank=True, default="", db_index=True)
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.CONFIRMED
    )
    location_name = models.CharField(max_length=200, blank=True, default="")
    start_at_utc = models.DateTimeField(db_index=True)
    end_at_utc = models.DateTimeField()
    iana_timezone = models.CharField(max_length=64, default="UTC")
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default="0.00")
    currency = models.CharField(max_length=3, default="USD")
    refundability = models.CharField(
        max_length=20,
        choices=Refundability.choices,
        default=Refundability.FULL_REFUND,
    )
    cancellation_deadline_utc = models.DateTimeField(null=True, blank=True, db_index=True)
    cancellation_policy_summary = models.TextField(blank=True, default="")
    voucher_url = models.URLField(max_length=500, blank=True, default="")
    notes = models.TextField(blank=True, default="")
    linked_expense = models.OneToOneField(
        "budgets.ExpenseEntry",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="source_booking",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.RESTRICT,
        related_name="created_bookings",
    )

    class Meta:
        db_table = "booking_record"
        ordering = ["start_at_utc", "created_at"]

    def __str__(self) -> str:
        ref = f" [{self.confirmation_code}]" if self.confirmation_code else ""
        return f"{self.title}{ref} ({self.status})"