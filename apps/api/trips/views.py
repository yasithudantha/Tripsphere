from datetime import datetime, timezone
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.audit import log_audit_event
from trips.models import Trip, TripMember
from trips.serializers import TripInviteSerializer, TripMemberSerializer, TripSerializer


def _get_trip_and_membership(user, trip_id):
    membership = (
        TripMember.objects.select_related("trip")
        .filter(trip_id=trip_id, user=user)
        .exclude(invite_status=TripMember.InviteStatus.DECLINED)
        .first()
    )
    if membership is None:
        raise Http404("Trip not found.")
    return membership.trip, membership


def _require_accepted_organiser(membership: TripMember):
    if (
        membership.invite_status != TripMember.InviteStatus.ACCEPTED
        or membership.member_role != TripMember.MemberRole.ORGANISER
    ):
        raise PermissionDenied("Only an accepted trip organiser can perform this action.")


class TripListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        trips = (
            Trip.objects.filter(members__user=request.user)
            .exclude(members__invite_status=TripMember.InviteStatus.DECLINED)
            .distinct()
            .order_by("-created_at")
        )
        return Response(TripSerializer(trips, many=True, context={"request": request}).data)

    @transaction.atomic
    def post(self, request):
        serializer = TripSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        trip = serializer.save(owner_user=request.user)

        TripMember.objects.create(
            trip=trip,
            user=request.user,
            member_role=TripMember.MemberRole.ORGANISER,
            invite_status=TripMember.InviteStatus.ACCEPTED,
            joined_at=datetime.now(timezone.utc),
        )

        payload = TripSerializer(trip, context={"request": request}).data
        log_audit_event(
            request,
            action="TRIP_CREATED",
            entity_type="Trip",
            entity_id=trip.id,
            after_json=payload,
        )
        return Response(payload, status=status.HTTP_201_CREATED)


class TripDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, trip_id):
        trip, _ = _get_trip_and_membership(request.user, trip_id)
        return Response(TripSerializer(trip, context={"request": request}).data)

    def patch(self, request, trip_id):
        trip, membership = _get_trip_and_membership(request.user, trip_id)
        _require_accepted_organiser(membership)

        before = TripSerializer(trip, context={"request": request}).data
        serializer = TripSerializer(trip, data=request.data, partial=True, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        after = TripSerializer(trip, context={"request": request}).data

        log_audit_event(
            request,
            action="TRIP_UPDATED",
            entity_type="Trip",
            entity_id=trip.id,
            before_json=before,
            after_json=after,
        )
        return Response(after)

    def delete(self, request, trip_id):
        trip, membership = _get_trip_and_membership(request.user, trip_id)
        _require_accepted_organiser(membership)

        snapshot = TripSerializer(trip, context={"request": request}).data
        tid = trip.id
        trip.delete()
        log_audit_event(
            request,
            action="TRIP_DELETED",
            entity_type="Trip",
            entity_id=tid,
            before_json=snapshot,
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class TripMemberListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, trip_id):
        trip, membership = _get_trip_and_membership(request.user, trip_id)
        if membership.invite_status != TripMember.InviteStatus.ACCEPTED:
            raise PermissionDenied("Accept the trip invitation before viewing group members.")
        members = trip.members.select_related("user").all()
        return Response(TripMemberSerializer(members, many=True).data)

    def post(self, request, trip_id):
        trip, membership = _get_trip_and_membership(request.user, trip_id)
        _require_accepted_organiser(membership)

        serializer = TripInviteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        target_user = serializer.validated_data["email"]
        role = serializer.validated_data["member_role"]

        existing = TripMember.objects.filter(trip=trip, user=target_user).first()
        if existing and existing.invite_status != TripMember.InviteStatus.DECLINED:
            raise ValidationError({"email": "This user is already a member or has a pending invite."})

        if existing:
            existing.member_role = role
            existing.invite_status = TripMember.InviteStatus.INVITED
            existing.joined_at = None
            existing.save(update_fields=["member_role", "invite_status", "joined_at", "updated_at"])
            member_obj = existing
        else:
            member_obj = TripMember.objects.create(
                trip=trip,
                user=target_user,
                member_role=role,
                invite_status=TripMember.InviteStatus.INVITED,
            )

        out = TripMemberSerializer(member_obj).data
        log_audit_event(
            request,
            action="TRIP_MEMBER_INVITED",
            entity_type="TripMember",
            entity_id=member_obj.id,
            after_json=out,
        )
        return Response(out, status=status.HTTP_201_CREATED)


class TripMemberDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, trip_id, member_id):
        trip, caller_membership = _get_trip_and_membership(request.user, trip_id)
        target = get_object_or_404(TripMember.objects.select_related("user"), id=member_id, trip=trip)
        before = TripMemberSerializer(target).data

        # Case 1: Invited user accepting or declining their own invite
        if "invite_status" in request.data:
            if target.user != request.user:
                raise PermissionDenied("Only the invited user can accept or decline their invitation.")
            new_invite = request.data["invite_status"]
            if new_invite not in {TripMember.InviteStatus.ACCEPTED, TripMember.InviteStatus.DECLINED}:
                raise ValidationError({"invite_status": "Must be ACCEPTED or DECLINED."})
            target.invite_status = new_invite
            if new_invite == TripMember.InviteStatus.ACCEPTED and target.joined_at is None:
                target.joined_at = datetime.now(timezone.utc)
            target.save(update_fields=["invite_status", "joined_at", "updated_at"])

        # Case 2: Organiser updating a member's role
        if "member_role" in request.data:
            _require_accepted_organiser(caller_membership)
            new_role = request.data["member_role"]
            if new_role not in {TripMember.MemberRole.ORGANISER, TripMember.MemberRole.PARTICIPANT}:
                raise ValidationError({"member_role": "Must be ORGANISER or PARTICIPANT."})
            if (
                target.member_role == TripMember.MemberRole.ORGANISER
                and new_role == TripMember.MemberRole.PARTICIPANT
                and trip.members.filter(
                    member_role=TripMember.MemberRole.ORGANISER,
                    invite_status=TripMember.InviteStatus.ACCEPTED,
                ).count() <= 1
            ):
                raise ValidationError({"member_role": "Trip must retain at least one accepted organiser."})
            target.member_role = new_role
            target.save(update_fields=["member_role", "updated_at"])

        after = TripMemberSerializer(target).data
        log_audit_event(
            request,
            action="TRIP_MEMBER_UPDATED",
            entity_type="TripMember",
            entity_id=target.id,
            before_json=before,
            after_json=after,
        )
        return Response(after)

    def delete(self, request, trip_id, member_id):
        trip, caller_membership = _get_trip_and_membership(request.user, trip_id)
        target = get_object_or_404(TripMember, id=member_id, trip=trip)

        if target.user != request.user:
            _require_accepted_organiser(caller_membership)

        if (
            target.member_role == TripMember.MemberRole.ORGANISER
            and target.invite_status == TripMember.InviteStatus.ACCEPTED
            and trip.members.filter(
                member_role=TripMember.MemberRole.ORGANISER,
                invite_status=TripMember.InviteStatus.ACCEPTED,
            ).count() <= 1
        ):
            raise ValidationError({"detail": "Cannot remove the last accepted organiser from a trip."})

        snapshot = TripMemberSerializer(target).data
        mid = target.id
        target.delete()
        log_audit_event(
            request,
            action="TRIP_MEMBER_REMOVED",
            entity_type="TripMember",
            entity_id=mid,
            before_json=snapshot,
        )
        return Response(status=status.HTTP_204_NO_CONTENT)