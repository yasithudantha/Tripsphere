from decimal import Decimal
from django.apps import apps
from rest_framework import serializers
from bookings.models import BookingRecord
from bookings.policy_service import evaluate_booking_windows
from budgets.fx_service import convert_amount, resolve_fx_snapshot
from budgets.models import ExpenseEntry, TripBudget
from itineraries.models import ItineraryItem

BOOKING_TO_EXPENSE_CATEGORY = {
    BookingRecord.BookingType.FLIGHT: ExpenseEntry.Category.TRANSPORT,
    BookingRecord.BookingType.RAIL: ExpenseEntry.Category.TRANSPORT,
    BookingRecord.BookingType.BUS: ExpenseEntry.Category.TRANSPORT,
    BookingRecord.BookingType.CAR_RENTAL: ExpenseEntry.Category.TRANSPORT,
    BookingRecord.BookingType.TRANSFER: ExpenseEntry.Category.TRANSPORT,
    BookingRecord.BookingType.LODGING: ExpenseEntry.Category.LODGING,
    BookingRecord.BookingType.ACTIVITY: ExpenseEntry.Category.ACTIVITIES,
    BookingRecord.BookingType.INSURANCE: ExpenseEntry.Category.FEES,
    BookingRecord.BookingType.OTHER: ExpenseEntry.Category.OTHER,
}


class BookingRecordSerializer(serializers.ModelSerializer):
    itinerary_item_id = serializers.UUIDField(required=False, allow_null=True, write_only=True)
    supplier_provider_id = serializers.UUIDField(required=False, allow_null=True, write_only=True)
    sync_to_budget = serializers.BooleanField(required=False, default=False, write_only=True)
    policy_evaluation = serializers.SerializerMethodField()

    class Meta:
        model = BookingRecord
        fields = [
            "id",
            "trip",
            "itinerary_item",
            "itinerary_item_id",
            "supplier_provider",
            "supplier_provider_id",
            "booking_type",
            "title",
            "provider_name",
            "confirmation_code",
            "status",
            "location_name",
            "start_at_utc",
            "end_at_utc",
            "iana_timezone",
            "total_amount",
            "currency",
            "refundability",
            "cancellation_deadline_utc",
            "cancellation_policy_summary",
            "voucher_url",
            "notes",
            "linked_expense",
            "sync_to_budget",
            "policy_evaluation",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "trip",
            "itinerary_item",
            "supplier_provider",
            "linked_expense",
            "policy_evaluation",
            "created_at",
            "updated_at",
        ]

    def get_policy_evaluation(self, obj: BookingRecord) -> dict:
        return evaluate_booking_windows(obj)

    def validate_currency(self, value: str) -> str:
        cleaned = value.strip().upper()
        if len(cleaned) != 3 or not cleaned.isalpha():
            raise serializers.ValidationError("Currency must be a 3-letter ISO-4217 code.")
        return cleaned

    def validate_total_amount(self, value: Decimal) -> Decimal:
        if value < Decimal("0.00"):
            raise serializers.ValidationError("Booking amount cannot be negative.")
        return value

    def validate(self, attrs):
        trip = self.context["trip"]
        start = attrs.get("start_at_utc", getattr(self.instance, "start_at_utc", None))
        end = attrs.get("end_at_utc", getattr(self.instance, "end_at_utc", None))
        if start and end and end <= start:
            raise serializers.ValidationError({"end_at_utc": "End time must be after start time."})

        item_id = attrs.pop("itinerary_item_id", None)
        if item_id is not None:
            item = ItineraryItem.objects.filter(id=item_id, itinerary__trip=trip).first()
            if item is None:
                raise serializers.ValidationError(
                    {"itinerary_item_id": "Itinerary item not found on this trip."}
                )
            attrs["itinerary_item"] = item

        supplier_id = attrs.pop("supplier_provider_id", None)
        if supplier_id is not None:
            SupplierProvider = apps.get_model("suppliers", "SupplierProvider")
            supplier = SupplierProvider.objects.filter(id=supplier_id).first()
            if supplier is None:
                raise serializers.ValidationError(
                    {"supplier_provider_id": "Supplier provider not found."}
                )
            attrs["supplier_provider"] = supplier
            if not attrs.get("provider_name"):
                attrs["provider_name"] = supplier.name

        return attrs

    def _sync_expense(self, booking: BookingRecord, user) -> None:
        if booking.total_amount <= Decimal("0.00"):
            return
        if booking.status == BookingRecord.Status.CANCELLED:
            return

        TripBudget.objects.get_or_create(trip=booking.trip)
        base_cur = booking.trip.base_currency.upper()
        snap = resolve_fx_snapshot(booking.currency, base_cur)
        converted = convert_amount(booking.total_amount, snap.rate)
        exp_status = (
            ExpenseEntry.Status.PAID
            if booking.status in {BookingRecord.Status.TICKETED, BookingRecord.Status.COMPLETED}
            else ExpenseEntry.Status.COMMITTED
        )
        category = BOOKING_TO_EXPENSE_CATEGORY.get(
            booking.booking_type, ExpenseEntry.Category.OTHER
        )

        if booking.linked_expense is not None:
            exp = booking.linked_expense
            exp.category = category
            exp.title = f"Booking: {booking.title}"
            exp.status = exp_status
            exp.original_amount = booking.total_amount
            exp.original_currency = booking.currency
            exp.fx_snapshot = snap
            exp.converted_amount_base = converted
            exp.base_currency = base_cur
            exp.incurred_date = booking.start_at_utc.date()
            exp.save()
        else:
            exp = ExpenseEntry.objects.create(
                trip=booking.trip,
                itinerary_item=booking.itinerary_item,
                fx_snapshot=snap,
                category=category,
                title=f"Booking: {booking.title}",
                status=exp_status,
                original_amount=booking.total_amount,
                original_currency=booking.currency,
                converted_amount_base=converted,
                base_currency=base_cur,
                incurred_date=booking.start_at_utc.date(),
                created_by=user,
            )
            booking.linked_expense = exp
            booking.save(update_fields=["linked_expense", "updated_at"])

    def create(self, validated_data):
        trip = self.context["trip"]
        user = self.context["request"].user
        sync_to_budget = validated_data.pop("sync_to_budget", False)

        booking = BookingRecord.objects.create(
            trip=trip,
            created_by=user,
            **validated_data,
        )
        if sync_to_budget:
            self._sync_expense(booking, user)
        return booking

    def update(self, instance: BookingRecord, validated_data):
        user = self.context["request"].user
        sync_to_budget = validated_data.pop("sync_to_budget", False)

        for attr, val in validated_data.items():
            setattr(instance, attr, val)
        instance.save()

        if sync_to_budget or instance.linked_expense is not None:
            self._sync_expense(instance, user)
        return instance