from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from rest_framework import serializers
from suppliers.models import OfferQuote, SupplierProvider


class SupplierProviderSerializer(serializers.ModelSerializer):
    class Meta:
        model = SupplierProvider
        fields = [
            "id",
            "code",
            "name",
            "vertical",
            "source_mode",
            "is_enabled",
            "config_json",
            "updated_at",
        ]
        read_only_fields = ["id", "code", "name", "vertical", "updated_at"]


class OfferQuoteSerializer(serializers.ModelSerializer):
    provider_code = serializers.CharField(source="provider.code", read_only=True)
    provider_name = serializers.CharField(source="provider.name", read_only=True)
    duration_minutes = serializers.SerializerMethodField()

    class Meta:
        model = OfferQuote
        fields = [
            "id",
            "trip",
            "provider",
            "provider_code",
            "provider_name",
            "vertical",
            "source_mode",
            "external_offer_ref",
            "title",
            "origin_code",
            "destination_code",
            "departure_or_checkin_utc",
            "arrival_or_checkout_utc",
            "duration_minutes",
            "iana_timezone",
            "unit_price",
            "taxes_and_fees",
            "total_price",
            "currency",
            "cancellation_policy",
            "metadata_json",
            "expires_at",
        ]

    def get_duration_minutes(self, obj: OfferQuote) -> int:
        delta = obj.arrival_or_checkout_utc - obj.departure_or_checkin_utc
        return max(0, int(delta.total_seconds() // 60))


class OfferSearchInputSerializer(serializers.Serializer):
    trip_id = serializers.UUIDField(required=False, allow_null=True)
    vertical = serializers.ChoiceField(
        choices=SupplierProvider.Vertical.choices, required=False
    )
    origin = serializers.CharField(max_length=64, required=False, allow_blank=True, default="")
    destination = serializers.CharField(max_length=64)
    start_date = serializers.DateField()
    end_date = serializers.DateField()
    party_size = serializers.IntegerField(min_value=1, max_value=20, default=1)
    currency = serializers.CharField(max_length=3, default="USD")
    iana_timezone = serializers.CharField(max_length=64, default="UTC")

    def validate_currency(self, value: str) -> str:
        cleaned = value.strip().upper()
        if len(cleaned) != 3 or not cleaned.isalpha():
            raise serializers.ValidationError("Currency must be a 3-letter ISO-4217 code.")
        return cleaned

    def validate_iana_timezone(self, value: str) -> str:
        try:
            ZoneInfo(value)
        except ZoneInfoNotFoundError:
            raise serializers.ValidationError("Invalid IANA timezone identifier.")
        return value

    def validate(self, attrs):
        if attrs["start_date"] > attrs["end_date"]:
            raise serializers.ValidationError({"end_date": "End date cannot be earlier than start date."})
        attrs["origin"] = attrs.get("origin", "").strip().upper()
        attrs["destination"] = attrs["destination"].strip().upper()
        return attrs


class OfferCompareInputSerializer(serializers.Serializer):
    offer_ids = serializers.ListField(
        child=serializers.UUIDField(),
        min_length=2,
        max_length=5,
    )