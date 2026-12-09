from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from rest_framework import serializers
from itineraries.models import Itinerary, ItineraryItem
from itineraries.validator import validate_itinerary
from suppliers.models import OfferQuote

QUOTE_VERTICAL_TO_ITEM_TYPE = {
    "FLIGHT": ItineraryItem.ItemType.FLIGHT,
    "HOTEL": ItineraryItem.ItemType.LODGING,
    "RAIL": ItineraryItem.ItemType.RAIL,
    "BUS": ItineraryItem.ItemType.BUS,
    "CAR_RENTAL": ItineraryItem.ItemType.CAR_RENTAL,
    "EVENT": ItineraryItem.ItemType.ACTIVITY,
}


class ItineraryItemSerializer(serializers.ModelSerializer):
    offer_quote_id = serializers.UUIDField(required=False, allow_null=True, write_only=True)

    class Meta:
        model = ItineraryItem
        fields = [
            "id",
            "itinerary",
            "offer_quote",
            "offer_quote_id",
            "item_type",
            "title",
            "location_name",
            "latitude",
            "longitude",
            "start_at_utc",
            "end_at_utc",
            "iana_timezone",
            "estimated_cost",
            "currency",
            "source_mode",
            "notes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "itinerary", "offer_quote", "created_at", "updated_at"]
        extra_kwargs = {
            "item_type": {"required": False},
            "title": {"required": False},
            "start_at_utc": {"required": False},
            "end_at_utc": {"required": False},
        }

    def validate_iana_timezone(self, value: str) -> str:
        try:
            ZoneInfo(value)
        except ZoneInfoNotFoundError:
            raise serializers.ValidationError("Invalid IANA timezone identifier.")
        return value

    def validate_currency(self, value: str) -> str:
        cleaned = value.strip().upper()
        if len(cleaned) != 3 or not cleaned.isalpha():
            raise serializers.ValidationError("Currency must be a 3-letter ISO-4217 code.")
        return cleaned

    def validate(self, attrs):
        request = self.context.get("request")
        quote_id = attrs.pop("offer_quote_id", None)

        if quote_id is not None:
            quote = OfferQuote.objects.filter(id=quote_id, requested_by=request.user).first()
            if quote is None:
                raise serializers.ValidationError({"offer_quote_id": "Offer quote not found."})
            attrs["offer_quote"] = quote
            attrs.setdefault("item_type", QUOTE_VERTICAL_TO_ITEM_TYPE.get(quote.vertical, ItineraryItem.ItemType.ACTIVITY))
            attrs.setdefault("title", quote.title)
            attrs.setdefault("location_name", quote.destination_code)
            attrs.setdefault("start_at_utc", quote.departure_or_checkin_utc)
            attrs.setdefault("end_at_utc", quote.arrival_or_checkout_utc)
            attrs.setdefault("iana_timezone", quote.iana_timezone)
            attrs.setdefault("estimated_cost", quote.total_price)
            attrs.setdefault("currency", quote.currency)
            attrs.setdefault("source_mode", quote.source_mode)

        if self.instance is None:
            for req_field in ("item_type", "title", "start_at_utc", "end_at_utc"):
                if req_field not in attrs:
                    raise serializers.ValidationError({req_field: "This field is required."})

        return attrs


class ItinerarySummarySerializer(serializers.ModelSerializer):
    item_count = serializers.SerializerMethodField()

    class Meta:
        model = Itinerary
        fields = [
            "id",
            "trip",
            "version_number",
            "title",
            "status",
            "notes",
            "item_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "trip", "version_number", "item_count", "created_at", "updated_at"]

    def get_item_count(self, obj: Itinerary) -> int:
        return obj.items.count()


class ItineraryDetailSerializer(ItinerarySummarySerializer):
    items = ItineraryItemSerializer(many=True, read_only=True)
    validation = serializers.SerializerMethodField()

    class Meta(ItinerarySummarySerializer.Meta):
        fields = ItinerarySummarySerializer.Meta.fields + ["items", "validation"]

    def get_validation(self, obj: Itinerary) -> dict:
        return validate_itinerary(obj)