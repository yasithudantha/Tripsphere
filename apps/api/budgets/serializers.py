from decimal import Decimal
from rest_framework import serializers
from budgets.fx_service import convert_amount, resolve_fx_snapshot
from budgets.models import ExpenseEntry, FxRateSnapshot, TripBudget
from itineraries.models import ItineraryItem


class FxRateSnapshotSerializer(serializers.ModelSerializer):
    class Meta:
        model = FxRateSnapshot
        fields = [
            "id",
            "source_currency",
            "target_currency",
            "rate",
            "source",
            "fetched_at_utc",
        ]
        read_only_fields = fields


class TripBudgetSerializer(serializers.ModelSerializer):
    base_currency = serializers.CharField(source="trip.base_currency", read_only=True)

    class Meta:
        model = TripBudget
        fields = [
            "id",
            "trip",
            "base_currency",
            "total_cap",
            "alert_threshold_pct",
            "notes",
            "updated_at",
        ]
        read_only_fields = ["id", "trip", "base_currency", "updated_at"]

    def validate_total_cap(self, value):
        if value is not None and value < Decimal("0.00"):
            raise serializers.ValidationError("Total budget cap cannot be negative.")
        return value

    def validate_alert_threshold_pct(self, value: int) -> int:
        if value < 1 or value > 100:
            raise serializers.ValidationError("Alert threshold must be between 1 and 100.")
        return value


class ExpenseEntrySerializer(serializers.ModelSerializer):
    fx_snapshot = FxRateSnapshotSerializer(read_only=True)
    manual_fx_rate = serializers.DecimalField(
        max_digits=16,
        decimal_places=8,
        required=False,
        allow_null=True,
        write_only=True,
    )
    itinerary_item_id = serializers.UUIDField(
        required=False, allow_null=True, write_only=True
    )

    class Meta:
        model = ExpenseEntry
        fields = [
            "id",
            "trip",
            "itinerary_item",
            "itinerary_item_id",
            "fx_snapshot",
            "manual_fx_rate",
            "category",
            "title",
            "status",
            "original_amount",
            "original_currency",
            "converted_amount_base",
            "base_currency",
            "incurred_date",
            "paid_by",
            "notes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "trip",
            "itinerary_item",
            "fx_snapshot",
            "converted_amount_base",
            "base_currency",
            "created_at",
            "updated_at",
        ]

    def validate_original_currency(self, value: str) -> str:
        cleaned = value.strip().upper()
        if len(cleaned) != 3 or not cleaned.isalpha():
            raise serializers.ValidationError("Currency must be a 3-letter ISO-4217 code.")
        return cleaned

    def validate_original_amount(self, value: Decimal) -> Decimal:
        if value <= Decimal("0.00"):
            raise serializers.ValidationError("Expense amount must be greater than zero.")
        return value

    def validate_manual_fx_rate(self, value):
        if value is not None and value <= Decimal("0"):
            raise serializers.ValidationError("Manual FX rate must be greater than zero.")
        return value

    def validate(self, attrs):
        trip = self.context["trip"]
        item_id = attrs.pop("itinerary_item_id", None)
        if item_id is not None:
            item = ItineraryItem.objects.filter(id=item_id, itinerary__trip=trip).first()
            if item is None:
                raise serializers.ValidationError(
                    {"itinerary_item_id": "Itinerary item not found on this trip."}
                )
            attrs["itinerary_item"] = item
        return attrs

    def create(self, validated_data):
        trip = self.context["trip"]
        user = self.context["request"].user
        manual_rate = validated_data.pop("manual_fx_rate", None)

        orig_amount = validated_data["original_amount"]
        orig_currency = validated_data["original_currency"]
        base_currency = trip.base_currency.upper()

        snapshot = resolve_fx_snapshot(
            orig_currency,
            base_currency,
            manual_rate=manual_rate,
        )
        converted = convert_amount(orig_amount, snapshot.rate)

        return ExpenseEntry.objects.create(
            trip=trip,
            fx_snapshot=snapshot,
            converted_amount_base=converted,
            base_currency=base_currency,
            created_by=user,
            **validated_data,
        )

    def update(self, instance: ExpenseEntry, validated_data):
        trip = self.context["trip"]
        manual_rate = validated_data.pop("manual_fx_rate", None)

        orig_amount = validated_data.get("original_amount", instance.original_amount)
        orig_currency = validated_data.get("original_currency", instance.original_currency)
        base_currency = trip.base_currency.upper()

        if (
            manual_rate is not None
            or orig_currency != instance.original_currency
            or base_currency != instance.base_currency
        ):
            snapshot = resolve_fx_snapshot(
                orig_currency,
                base_currency,
                manual_rate=manual_rate,
            )
            instance.fx_snapshot = snapshot
            instance.base_currency = base_currency
        else:
            snapshot = instance.fx_snapshot

        for attr, val in validated_data.items():
            setattr(instance, attr, val)

        instance.converted_amount_base = convert_amount(orig_amount, snapshot.rate)
        instance.save()
        return instance