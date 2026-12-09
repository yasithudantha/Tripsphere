from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP

from django.http import Http404
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.audit import log_audit_event
from budgets.fx_service import convert_amount, resolve_fx_snapshot
from budgets.models import ExpenseEntry, TripBudget
from budgets.serializers import (
    ExpenseEntrySerializer,
    FxRateSnapshotSerializer,
    TripBudgetSerializer,
)
from itineraries.models import Itinerary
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
        raise PermissionDenied("Only trip organisers or editors can modify budgets and expenses.")
    return membership.trip, membership


def _build_budget_summary(trip: Trip, budget: TripBudget) -> dict:
    base_currency = trip.base_currency.upper()
    expenses = list(ExpenseEntry.objects.filter(trip=trip))

    totals_by_status = {
        ExpenseEntry.Status.PLANNED: Decimal("0.00"),
        ExpenseEntry.Status.COMMITTED: Decimal("0.00"),
        ExpenseEntry.Status.PAID: Decimal("0.00"),
    }
    totals_by_category: dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))

    for exp in expenses:
        totals_by_status[exp.status] += exp.converted_amount_base
        totals_by_category[exp.category] += exp.converted_amount_base

    total_tracked = (
        totals_by_status[ExpenseEntry.Status.PLANNED]
        + totals_by_status[ExpenseEntry.Status.COMMITTED]
        + totals_by_status[ExpenseEntry.Status.PAID]
    )

    # Active itinerary estimated cost baseline converted to base_currency
    itinerary_baseline = Decimal("0.00")
    active_itin = (
        Itinerary.objects.filter(trip=trip, status=Itinerary.Status.ACTIVE)
        .prefetch_related("items")
        .first()
    )
    if active_itin is not None:
        for item in active_itin.items.all():
            if item.estimated_cost > Decimal("0.00"):
                snap = resolve_fx_snapshot(item.currency, base_currency)
                itinerary_baseline += convert_amount(item.estimated_cost, snap.rate)

    if budget.total_cap is None or budget.total_cap <= Decimal("0.00"):
        remaining_cap = None
        utilization_pct = None
        alert_level = "UNSET"
    else:
        remaining_cap = f"{(budget.total_cap - total_tracked):.2f}"
        pct = ((total_tracked / budget.total_cap) * Decimal("100")).quantize(
            Decimal("0.1"), rounding=ROUND_HALF_UP
        )
        utilization_pct = float(pct)
        if total_tracked > budget.total_cap:
            alert_level = "EXCEEDED"
        elif pct >= Decimal(str(budget.alert_threshold_pct)):
            alert_level = "WARNING"
        else:
            alert_level = "OK"

    return {
        "budget": TripBudgetSerializer(budget).data,
        "summary": {
            "base_currency": base_currency,
            "expense_count": len(expenses),
            "planned_total": f"{totals_by_status[ExpenseEntry.Status.PLANNED]:.2f}",
            "committed_total": f"{totals_by_status[ExpenseEntry.Status.COMMITTED]:.2f}",
            "paid_total": f"{totals_by_status[ExpenseEntry.Status.PAID]:.2f}",
            "total_tracked": f"{total_tracked:.2f}",
            "itinerary_estimated_baseline": f"{itinerary_baseline:.2f}",
            "remaining_cap": remaining_cap,
            "utilization_pct": utilization_pct,
            "alert_level": alert_level,
            "by_category": {
                cat: f"{amt:.2f}" for cat, amt in sorted(totals_by_category.items())
            },
        },
    }


class TripBudgetDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, trip_id):
        trip, _ = _get_trip_and_membership(request.user, trip_id)
        budget, _ = TripBudget.objects.get_or_create(trip=trip)
        return Response(_build_budget_summary(trip, budget))

    def patch(self, request, trip_id):
        trip, _ = _get_trip_and_membership(request.user, trip_id, require_editor=True)
        budget, _ = TripBudget.objects.get_or_create(trip=trip)
        before = {
            "total_cap": str(budget.total_cap) if budget.total_cap is not None else None,
            "alert_threshold_pct": budget.alert_threshold_pct,
        }
        serializer = TripBudgetSerializer(budget, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save(updated_by=request.user)

        log_audit_event(
            request,
            action="TRIP_BUDGET_UPDATED",
            entity_type="TripBudget",
            entity_id=budget.id,
            before_json=before,
            after_json={
                "total_cap": str(budget.total_cap) if budget.total_cap is not None else None,
                "alert_threshold_pct": budget.alert_threshold_pct,
            },
        )
        return Response(_build_budget_summary(trip, budget))


class ExpenseListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, trip_id):
        trip, _ = _get_trip_and_membership(request.user, trip_id)
        qs = ExpenseEntry.objects.select_related("fx_snapshot", "itinerary_item").filter(trip=trip)

        category = request.query_params.get("category")
        if category:
            qs = qs.filter(category=category.strip().upper())

        exp_status = request.query_params.get("status")
        if exp_status:
            qs = qs.filter(status=exp_status.strip().upper())

        return Response(ExpenseEntrySerializer(qs, many=True).data)

    def post(self, request, trip_id):
        trip, _ = _get_trip_and_membership(request.user, trip_id, require_editor=True)
        TripBudget.objects.get_or_create(trip=trip)

        serializer = ExpenseEntrySerializer(
            data=request.data, context={"request": request, "trip": trip}
        )
        serializer.is_valid(raise_exception=True)
        expense = serializer.save()

        log_audit_event(
            request,
            action="EXPENSE_CREATED",
            entity_type="ExpenseEntry",
            entity_id=expense.id,
            after_json={
                "title": expense.title,
                "original_amount": str(expense.original_amount),
                "original_currency": expense.original_currency,
                "converted_amount_base": str(expense.converted_amount_base),
                "base_currency": expense.base_currency,
            },
        )
        return Response(ExpenseEntrySerializer(expense).data, status=status.HTTP_201_CREATED)


class ExpenseDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, trip_id, expense_id):
        trip, _ = _get_trip_and_membership(request.user, trip_id, require_editor=True)
        expense = get_object_or_404(ExpenseEntry, id=expense_id, trip=trip)
        before = {
            "title": expense.title,
            "original_amount": str(expense.original_amount),
            "status": expense.status,
        }
        serializer = ExpenseEntrySerializer(
            expense, data=request.data, partial=True, context={"request": request, "trip": trip}
        )
        serializer.is_valid(raise_exception=True)
        expense = serializer.save()

        log_audit_event(
            request,
            action="EXPENSE_UPDATED",
            entity_type="ExpenseEntry",
            entity_id=expense.id,
            before_json=before,
            after_json={
                "title": expense.title,
                "original_amount": str(expense.original_amount),
                "converted_amount_base": str(expense.converted_amount_base),
                "status": expense.status,
            },
        )
        return Response(ExpenseEntrySerializer(expense).data)

    def delete(self, request, trip_id, expense_id):
        trip, _ = _get_trip_and_membership(request.user, trip_id, require_editor=True)
        expense = get_object_or_404(ExpenseEntry, id=expense_id, trip=trip)
        deleted_id = expense.id
        expense.delete()

        log_audit_event(
            request,
            action="EXPENSE_DELETED",
            entity_type="ExpenseEntry",
            entity_id=deleted_id,
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class FxRateSnapshotView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        src = (request.query_params.get("from") or "").strip().upper()
        dst = (request.query_params.get("to") or "").strip().upper()
        if len(src) != 3 or len(dst) != 3:
            raise ValidationError({"currency": "Query parameters 'from' and 'to' must be 3-letter ISO-4217 codes."})
        snap = resolve_fx_snapshot(src, dst)
        return Response(FxRateSnapshotSerializer(snap).data)

    def post(self, request):
        src = (request.data.get("source_currency") or "").strip().upper()
        dst = (request.data.get("target_currency") or "").strip().upper()
        if len(src) != 3 or len(dst) != 3:
            raise ValidationError({"currency": "Both 'source_currency' and 'target_currency' must be 3-letter ISO-4217 codes."})
        force = bool(request.data.get("force_refresh", False))
        snap = resolve_fx_snapshot(src, dst, force_refresh=force)
        return Response(FxRateSnapshotSerializer(snap).data, status=status.HTTP_201_CREATED)