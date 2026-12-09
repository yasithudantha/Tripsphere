from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.audit import log_audit_event
from bookings.models import BookingRecord
from bookings.policy_service import build_trip_ics_calendar
from bookings.serializers import BookingRecordSerializer
from trips.models import Trip, TripMember

EDITOR_ROLES = {
    r
    for r in (
        getattr(TripMember.MemberRole, "ORGANISER", None),
        getattr(TripMember.MemberRole, "EDITOR", None),
        getattr(TripMember.MemberRole, "CO_ORGANISER", None),
    )
    if r
}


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
        raise PermissionDenied("Only trip organisers or editors can modify bookings.")
    return membership.trip, membership


class BookingListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, trip_id):
        trip, _ = _get_trip_and_membership(request.user, trip_id)
        qs = BookingRecord.objects.filter(trip=trip)

        b_status = request.query_params.get("status")
        if b_status:
            qs = qs.filter(status=b_status.strip().upper())

        b_type = request.query_params.get("booking_type")
        if b_type:
            qs = qs.filter(booking_type=b_type.strip().upper())

        return Response(BookingRecordSerializer(qs, many=True).data)

    def post(self, request, trip_id):
        trip, _ = _get_trip_and_membership(request.user, trip_id, require_editor=True)
        serializer = BookingRecordSerializer(
            data=request.data, context={"request": request, "trip": trip}
        )
        serializer.is_valid(raise_exception=True)
        booking = serializer.save()

        log_audit_event(
            request,
            action="BOOKING_CREATED",
            entity_type="BookingRecord",
            entity_id=booking.id,
            after_json={
                "title": booking.title,
                "booking_type": booking.booking_type,
                "confirmation_code": booking.confirmation_code,
                "status": booking.status,
                "total_amount": str(booking.total_amount),
                "currency": booking.currency,
            },
        )
        return Response(BookingRecordSerializer(booking).data, status=status.HTTP_201_CREATED)


class BookingDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, trip_id, booking_id):
        trip, _ = _get_trip_and_membership(request.user, trip_id)
        booking = get_object_or_404(BookingRecord, id=booking_id, trip=trip)
        return Response(BookingRecordSerializer(booking).data)

    def patch(self, request, trip_id, booking_id):
        trip, _ = _get_trip_and_membership(request.user, trip_id, require_editor=True)
        booking = get_object_or_404(BookingRecord, id=booking_id, trip=trip)
        before = {
            "status": booking.status,
            "confirmation_code": booking.confirmation_code,
            "total_amount": str(booking.total_amount),
        }
        serializer = BookingRecordSerializer(
            booking, data=request.data, partial=True, context={"request": request, "trip": trip}
        )
        serializer.is_valid(raise_exception=True)
        booking = serializer.save()

        log_audit_event(
            request,
            action="BOOKING_UPDATED",
            entity_type="BookingRecord",
            entity_id=booking.id,
            before_json=before,
            after_json={
                "status": booking.status,
                "confirmation_code": booking.confirmation_code,
                "total_amount": str(booking.total_amount),
            },
        )
        return Response(BookingRecordSerializer(booking).data)

    def delete(self, request, trip_id, booking_id):
        trip, _ = _get_trip_and_membership(request.user, trip_id, require_editor=True)
        booking = get_object_or_404(BookingRecord, id=booking_id, trip=trip)
        deleted_id = booking.id
        booking.delete()

        log_audit_event(
            request,
            action="BOOKING_DELETED",
            entity_type="BookingRecord",
            entity_id=deleted_id,
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class TripCalendarIcsExportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, trip_id):
        trip, _ = _get_trip_and_membership(request.user, trip_id)
        ics_payload = build_trip_ics_calendar(trip)
        response = HttpResponse(ics_payload, content_type="text/calendar; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="tripsphere-{trip.id}.ics"'
        return response