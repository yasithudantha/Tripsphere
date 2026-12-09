from django.db import transaction
from django.db.models import Max
from django.http import Http404
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.audit import log_audit_event
from itineraries.models import Itinerary, ItineraryItem
from itineraries.serializers import (
    ItineraryDetailSerializer,
    ItineraryItemSerializer,
    ItinerarySummarySerializer,
)
from trips.models import Trip, TripMember

EDITOR_ROLES = {r for r in (getattr(TripMember.MemberRole, 'ORGANISER', None), getattr(TripMember.MemberRole, 'EDITOR', None), getattr(TripMember.MemberRole, 'CO_ORGANISER', None)) if r}


def _get_trip_and_membership(user, trip_id, require_editor: bool = False) -> tuple[Trip, TripMember]:
    membership = (
        TripMember.objects.select_related("trip")
        .filter(
            trip_id=trip_id,
            user=user,
            invite_status=TripMember.InviteStatus.ACCEPTED,
        )
        .first()
    )
    if membership is None:
        raise Http404("Trip not found.")
    if require_editor and membership.member_role not in EDITOR_ROLES:
        raise PermissionDenied("Only trip organisers or co-organisers can modify itineraries.")
    return membership.trip, membership


class ItineraryListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, trip_id):
        trip, _ = _get_trip_and_membership(request.user, trip_id)
        qs = Itinerary.objects.filter(trip=trip)
        return Response(ItinerarySummarySerializer(qs, many=True).data)

    def post(self, request, trip_id):
        trip, _ = _get_trip_and_membership(request.user, trip_id, require_editor=True)
        with transaction.atomic():
            max_ver = Itinerary.objects.filter(trip=trip).aggregate(m=Max("version_number"))["m"] or 0
            next_ver = max_ver + 1
            desired_status = request.data.get("status", Itinerary.Status.ACTIVE)
            if desired_status == Itinerary.Status.ACTIVE:
                Itinerary.objects.filter(trip=trip, status=Itinerary.Status.ACTIVE).update(
                    status=Itinerary.Status.ARCHIVED
                )

            serializer = ItinerarySummarySerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            itinerary = serializer.save(
                trip=trip,
                version_number=next_ver,
                status=desired_status,
                created_by=request.user,
            )

        log_audit_event(
            request,
            action="ITINERARY_CREATED",
            entity_type="Itinerary",
            entity_id=itinerary.id,
            after_json={"version_number": itinerary.version_number, "status": itinerary.status},
        )
        return Response(ItineraryDetailSerializer(itinerary).data, status=status.HTTP_201_CREATED)


class ItineraryDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, trip_id, itinerary_id):
        trip, _ = _get_trip_and_membership(request.user, trip_id)
        itinerary = get_object_or_404(Itinerary, id=itinerary_id, trip=trip)
        return Response(ItineraryDetailSerializer(itinerary).data)

    def patch(self, request, trip_id, itinerary_id):
        trip, _ = _get_trip_and_membership(request.user, trip_id, require_editor=True)
        itinerary = get_object_or_404(Itinerary, id=itinerary_id, trip=trip)
        before = {"title": itinerary.title, "status": itinerary.status}

        with transaction.atomic():
            if request.data.get("status") == Itinerary.Status.ACTIVE:
                Itinerary.objects.filter(trip=trip, status=Itinerary.Status.ACTIVE).exclude(
                    id=itinerary.id
                ).update(status=Itinerary.Status.ARCHIVED)

            serializer = ItinerarySummarySerializer(itinerary, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            serializer.save()

        log_audit_event(
            request,
            action="ITINERARY_UPDATED",
            entity_type="Itinerary",
            entity_id=itinerary.id,
            before_json=before,
            after_json={"title": itinerary.title, "status": itinerary.status},
        )
        return Response(ItineraryDetailSerializer(itinerary).data)


class ItineraryCloneView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, trip_id, itinerary_id):
        trip, _ = _get_trip_and_membership(request.user, trip_id, require_editor=True)
        source = get_object_or_404(Itinerary, id=itinerary_id, trip=trip)

        with transaction.atomic():
            max_ver = Itinerary.objects.filter(trip=trip).aggregate(m=Max("version_number"))["m"] or 0
            next_ver = max_ver + 1
            cloned = Itinerary.objects.create(
                trip=trip,
                version_number=next_ver,
                title=request.data.get("title") or f"{source.title} (v{next_ver})",
                status=Itinerary.Status.DRAFT,
                notes=source.notes,
                created_by=request.user,
            )
            for item in source.items.all():
                ItineraryItem.objects.create(
                    itinerary=cloned,
                    offer_quote=item.offer_quote,
                    item_type=item.item_type,
                    title=item.title,
                    location_name=item.location_name,
                    latitude=item.latitude,
                    longitude=item.longitude,
                    start_at_utc=item.start_at_utc,
                    end_at_utc=item.end_at_utc,
                    iana_timezone=item.iana_timezone,
                    estimated_cost=item.estimated_cost,
                    currency=item.currency,
                    source_mode=item.source_mode,
                    notes=item.notes,
                )

        log_audit_event(
            request,
            action="ITINERARY_CLONED",
            entity_type="Itinerary",
            entity_id=cloned.id,
            after_json={"source_id": str(source.id), "version_number": cloned.version_number},
        )
        return Response(ItineraryDetailSerializer(cloned).data, status=status.HTTP_201_CREATED)


class ItineraryItemCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, trip_id, itinerary_id):
        trip, _ = _get_trip_and_membership(request.user, trip_id, require_editor=True)
        itinerary = get_object_or_404(Itinerary, id=itinerary_id, trip=trip)
        serializer = ItineraryItemSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        item = serializer.save(itinerary=itinerary)

        log_audit_event(
            request,
            action="ITINERARY_ITEM_ADDED",
            entity_type="ItineraryItem",
            entity_id=item.id,
            after_json={"title": item.title, "item_type": item.item_type},
        )
        return Response(ItineraryDetailSerializer(itinerary).data, status=status.HTTP_201_CREATED)


class ItineraryItemDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, trip_id, itinerary_id, item_id):
        trip, _ = _get_trip_and_membership(request.user, trip_id, require_editor=True)
        itinerary = get_object_or_404(Itinerary, id=itinerary_id, trip=trip)
        item = get_object_or_404(ItineraryItem, id=item_id, itinerary=itinerary)

        serializer = ItineraryItemSerializer(
            item, data=request.data, partial=True, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()

        log_audit_event(
            request,
            action="ITINERARY_ITEM_UPDATED",
            entity_type="ItineraryItem",
            entity_id=item.id,
            after_json={"title": item.title},
        )
        return Response(ItineraryDetailSerializer(itinerary).data)

    def delete(self, request, trip_id, itinerary_id, item_id):
        trip, _ = _get_trip_and_membership(request.user, trip_id, require_editor=True)
        itinerary = get_object_or_404(Itinerary, id=itinerary_id, trip=trip)
        item = get_object_or_404(ItineraryItem, id=item_id, itinerary=itinerary)
        deleted_id = item.id
        item.delete()

        log_audit_event(
            request,
            action="ITINERARY_ITEM_DELETED",
            entity_type="ItineraryItem",
            entity_id=deleted_id,
        )
        return Response(ItineraryDetailSerializer(itinerary).data)