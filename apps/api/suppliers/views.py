from datetime import datetime, timedelta, timezone
from decimal import Decimal
from django.http import Http404
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.audit import log_audit_event
from accounts.permissions import HasRole
from suppliers.adapters import OfferSearchQuery, get_adapter_for_provider
from suppliers.models import OfferQuote, SupplierProvider
from suppliers.serializers import (
    OfferCompareInputSerializer,
    OfferQuoteSerializer,
    OfferSearchInputSerializer,
    SupplierProviderSerializer,
)
from trips.models import TripMember


class SupplierProviderListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        providers = SupplierProvider.objects.all()
        return Response(SupplierProviderSerializer(providers, many=True).data)


class SupplierProviderUpdateView(APIView):
    permission_classes = [IsAuthenticated, HasRole.with_roles("SUPPLIER_ADMIN", "SYSTEM_ADMIN")]

    def patch(self, request, provider_id):
        provider = get_object_or_404(SupplierProvider, id=provider_id)
        before = SupplierProviderSerializer(provider).data
        serializer = SupplierProviderSerializer(provider, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        after = SupplierProviderSerializer(provider).data

        log_audit_event(
            request,
            action="SUPPLIER_PROVIDER_UPDATED",
            entity_type="SupplierProvider",
            entity_id=provider.id,
            before_json=before,
            after_json=after,
        )
        return Response(after)


class OfferSearchView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = OfferSearchInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        trip = None
        if data.get("trip_id"):
            membership = TripMember.objects.select_related("trip").filter(
                trip_id=data["trip_id"],
                user=request.user,
                invite_status=TripMember.InviteStatus.ACCEPTED,
            ).first()
            if membership is None:
                raise Http404("Trip not found.")
            trip = membership.trip

        providers_qs = SupplierProvider.objects.filter(is_enabled=True).exclude(
            source_mode=SupplierProvider.SourceMode.MANUAL_FALLBACK
        )
        if data.get("vertical"):
            providers_qs = providers_qs.filter(vertical=data["vertical"])

        now = datetime.now(timezone.utc)
        expires_at = now + timedelta(minutes=30)
        created_quotes: list[OfferQuote] = []

        for provider in providers_qs:
            adapter = get_adapter_for_provider(provider)
            query = OfferSearchQuery(
                vertical=provider.vertical,
                origin=data["origin"],
                destination=data["destination"],
                start_date=data["start_date"],
                end_date=data["end_date"],
                party_size=data["party_size"],
                currency=data["currency"],
                iana_timezone=data["iana_timezone"],
            )
            for item in adapter.search(query):
                quote = OfferQuote.objects.create(
                    trip=trip,
                    requested_by=request.user,
                    provider=provider,
                    vertical=provider.vertical,
                    source_mode=item.source_mode,
                    external_offer_ref=item.external_offer_ref,
                    title=item.title,
                    origin_code=item.origin_code,
                    destination_code=item.destination_code,
                    departure_or_checkin_utc=item.departure_or_checkin_utc,
                    arrival_or_checkout_utc=item.arrival_or_checkout_utc,
                    iana_timezone=item.iana_timezone,
                    unit_price=item.unit_price,
                    taxes_and_fees=item.taxes_and_fees,
                    total_price=item.total_price,
                    currency=item.currency,
                    cancellation_policy=item.cancellation_policy,
                    metadata_json=item.metadata_json,
                    expires_at=expires_at,
                )
                created_quotes.append(quote)

        created_quotes.sort(key=lambda q: (q.total_price, q.departure_or_checkin_utc))
        return Response(
            {
                "count": len(created_quotes),
                "disclaimer": "Quotes tagged SIMULATED or SANDBOX are non-binding test inventory.",
                "results": OfferQuoteSerializer(created_quotes, many=True).data,
            },
            status=status.HTTP_200_OK,
        )


class OfferCompareView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = OfferCompareInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        offer_ids = serializer.validated_data["offer_ids"]

        quotes = list(
            OfferQuote.objects.select_related("provider").filter(
                id__in=offer_ids, requested_by=request.user
            )
        )
        if len(quotes) != len(set(offer_ids)):
            raise Http404("One or more offer quotes were not found.")

        currencies = {q.currency for q in quotes}
        if len(currencies) > 1:
            raise ValidationError({"offer_ids": "All compared offers must share the same currency."})

        serialized = OfferQuoteSerializer(quotes, many=True).data
        cheapest = min(serialized, key=lambda item: Decimal(item["total_price"]))
        shortest = min(serialized, key=lambda item: item["duration_minutes"])
        highest_price = max(Decimal(item["total_price"]) for item in serialized)
        lowest_price = Decimal(cheapest["total_price"])

        return Response(
            {
                "currency": next(iter(currencies)),
                "cheapest_offer_id": cheapest["id"],
                "shortest_duration_offer_id": shortest["id"],
                "price_spread": f"{(highest_price - lowest_price):.2f}",
                "offers": serialized,
            }
        )