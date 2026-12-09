from datetime import datetime, timezone as dt_timezone
from decimal import Decimal, ROUND_HALF_UP

from bookings.models import BookingRecord
from bookings.policy_service import evaluate_booking_windows
from budgets.models import ExpenseEntry, TripBudget
from itineraries.models import Itinerary
from itineraries.validator import validate_itinerary
from notifications.models import AlertNotification, NotificationPreference
from trips.models import TripMember


def _upsert_alert(
    *,
    recipient,
    trip,
    category: str,
    severity: str,
    dedup_key: str,
    title: str,
    message: str,
    action_url: str,
    metadata_json: dict,
) -> AlertNotification | None:
    existing = AlertNotification.objects.filter(
        recipient=recipient, dedup_key=dedup_key
    ).first()
    if existing is not None:
        if existing.is_dismissed:
            return None
        existing.trip = trip
        existing.category = category
        existing.severity = severity
        existing.title = title
        existing.message = message
        existing.action_url = action_url
        existing.metadata_json = metadata_json
        existing.save(
            update_fields=[
                "trip",
                "category",
                "severity",
                "title",
                "message",
                "action_url",
                "metadata_json",
                "updated_at",
            ]
        )
        return existing

    return AlertNotification.objects.create(
        recipient=recipient,
        trip=trip,
        category=category,
        severity=severity,
        dedup_key=dedup_key,
        title=title,
        message=message,
        action_url=action_url,
        metadata_json=metadata_json,
    )


def evaluate_user_alerts(user, trip_id=None, now_utc: datetime | None = None) -> int:
    prefs, _ = NotificationPreference.objects.get_or_create(user=user)
    if not prefs.in_app_enabled:
        return 0

    now = now_utc or datetime.now(dt_timezone.utc)
    touched = 0

    # 1. Pending group trip invitations
    pending_invites = TripMember.objects.select_related("trip").filter(
        user=user, invite_status=TripMember.InviteStatus.INVITED
    )
    if trip_id:
        pending_invites = pending_invites.filter(trip_id=trip_id)

    for inv in pending_invites:
        alert = _upsert_alert(
            recipient=user,
            trip=inv.trip,
            category=AlertNotification.Category.TRIP_INVITE,
            severity=AlertNotification.Severity.INFO,
            dedup_key=f"trip-invite-{inv.id}",
            title=f"Trip Invitation: {inv.trip.title}",
            message=f"You have a pending invitation to join '{inv.trip.title}' as {inv.member_role}.",
            action_url=f"/trips/{inv.trip.id}",
            metadata_json={"trip_id": str(inv.trip.id), "member_role": inv.member_role},
        )
        if alert is not None:
            touched += 1

    # Accepted trips for active rule evaluation
    memberships = TripMember.objects.select_related("trip").filter(
        user=user, invite_status=TripMember.InviteStatus.ACCEPTED
    )
    if trip_id:
        memberships = memberships.filter(trip_id=trip_id)

    for membership in memberships:
        trip = membership.trip
        if trip.status == "ARCHIVED":
            continue

        # 2. Booking Wallet rules: Expiring cancellation deadlines, HOLD bookings, upcoming departures
        bookings = BookingRecord.objects.filter(trip=trip).exclude(
            status__in=[BookingRecord.Status.CANCELLED, BookingRecord.Status.COMPLETED]
        )
        for b in bookings:
            eval_info = evaluate_booking_windows(b, now_utc=now)

            if (
                prefs.cancellation_alerts_enabled
                and eval_info["cancellation_window_status"] == "EXPIRING_SOON"
            ):
                hrs = eval_info["hours_until_cancellation_deadline"]
                alert = _upsert_alert(
                    recipient=user,
                    trip=trip,
                    category=AlertNotification.Category.CANCELLATION_DEADLINE,
                    severity=AlertNotification.Severity.CRITICAL,
                    dedup_key=f"booking-cancel-{b.id}",
                    title=f"Free Cancellation Expiring: {b.title}",
                    message=(
                        f"Booking '{b.title}' ({b.confirmation_code or b.booking_type}) "
                        f"free-cancellation window closes in {hrs}h."
                    ),
                    action_url=f"/trips/{trip.id}",
                    metadata_json={
                        "booking_id": str(b.id),
                        "hours_remaining": hrs,
                    },
                )
                if alert is not None:
                    touched += 1

            if prefs.cancellation_alerts_enabled and b.status == BookingRecord.Status.HOLD:
                alert = _upsert_alert(
                    recipient=user,
                    trip=trip,
                    category=AlertNotification.Category.BOOKING_HOLD,
                    severity=AlertNotification.Severity.WARNING,
                    dedup_key=f"booking-hold-{b.id}",
                    title=f"Booking On Hold: {b.title}",
                    message=(
                        f"'{b.title}' is still in HOLD status. Confirm or ticket before provider hold expires."
                    ),
                    action_url=f"/trips/{trip.id}",
                    metadata_json={"booking_id": str(b.id)},
                )
                if alert is not None:
                    touched += 1

            hrs_start = eval_info["hours_until_start"]
            if prefs.departure_reminders_enabled and 0 <= hrs_start <= 48.0:
                sev = (
                    AlertNotification.Severity.WARNING
                    if hrs_start <= 6.0
                    else AlertNotification.Severity.INFO
                )
                alert = _upsert_alert(
                    recipient=user,
                    trip=trip,
                    category=AlertNotification.Category.DEPARTURE_REMINDER,
                    severity=sev,
                    dedup_key=f"booking-depart-{b.id}",
                    title=f"Upcoming {b.booking_type}: {b.title}",
                    message=(
                        f"Starts in {hrs_start}h"
                        + (f" at {b.location_name}." if b.location_name else ".")
                    ),
                    action_url=f"/trips/{trip.id}",
                    metadata_json={
                        "booking_id": str(b.id),
                        "hours_until_start": hrs_start,
                    },
                )
                if alert is not None:
                    touched += 1

        # 3. Active Itinerary deterministic schedule conflicts (M05)
        if prefs.schedule_conflict_alerts_enabled:
            active_itin = (
                Itinerary.objects.filter(trip=trip, status=Itinerary.Status.ACTIVE)
                .prefetch_related("items")
                .first()
            )
            if active_itin is not None:
                report = validate_itinerary(active_itin)
                if report["error_count"] > 0 or report["warning_count"] > 0:
                    sev = (
                        AlertNotification.Severity.CRITICAL
                        if report["error_count"] > 0
                        else AlertNotification.Severity.WARNING
                    )
                    first_msg = report["issues"][0]["message"] if report["issues"] else ""
                    alert = _upsert_alert(
                        recipient=user,
                        trip=trip,
                        category=AlertNotification.Category.SCHEDULE_CONFLICT,
                        severity=sev,
                        dedup_key=f"itin-validation-{active_itin.id}",
                        title=f"Schedule Issue in {active_itin.title} (v{active_itin.version_number})",
                        message=(
                            f"{report['error_count']} conflict(s), {report['warning_count']} warning(s). "
                            f"{first_msg}"
                        ).strip(),
                        action_url=f"/trips/{trip.id}",
                        metadata_json={
                            "itinerary_id": str(active_itin.id),
                            "error_count": report["error_count"],
                            "warning_count": report["warning_count"],
                        },
                    )
                    if alert is not None:
                        touched += 1

        # 4. Budget threshold & cap overrun alerts (M07)
        if prefs.budget_alerts_enabled:
            budget = TripBudget.objects.filter(trip=trip).first()
            if budget is not None and budget.total_cap and budget.total_cap > Decimal("0.00"):
                total_tracked = sum(
                    (
                        e.converted_amount_base
                        for e in ExpenseEntry.objects.filter(trip=trip)
                    ),
                    Decimal("0.00"),
                )
                pct = ((total_tracked / budget.total_cap) * Decimal("100")).quantize(
                    Decimal("0.1"), rounding=ROUND_HALF_UP
                )
                if total_tracked > budget.total_cap:
                    alert = _upsert_alert(
                        recipient=user,
                        trip=trip,
                        category=AlertNotification.Category.BUDGET_ALERT,
                        severity=AlertNotification.Severity.CRITICAL,
                        dedup_key=f"budget-exceeded-{trip.id}",
                        title=f"Budget Exceeded: {trip.title}",
                        message=(
                            f"Tracked spending ({trip.base_currency} {total_tracked:.2f}) exceeds "
                            f"trip cap ({trip.base_currency} {budget.total_cap:.2f}) at {pct}%."
                        ),
                        action_url=f"/trips/{trip.id}",
                        metadata_json={
                            "trip_id": str(trip.id),
                            "utilization_pct": float(pct),
                        },
                    )
                    if alert is not None:
                        touched += 1
                elif pct >= Decimal(str(budget.alert_threshold_pct)):
                    alert = _upsert_alert(
                        recipient=user,
                        trip=trip,
                        category=AlertNotification.Category.BUDGET_ALERT,
                        severity=AlertNotification.Severity.WARNING,
                        dedup_key=f"budget-warning-{trip.id}",
                        title=f"Budget Threshold Reached: {trip.title}",
                        message=(
                            f"Tracked spending reached {pct}% of your {trip.base_currency} "
                            f"{budget.total_cap:.2f} cap (threshold {budget.alert_threshold_pct}%)."
                        ),
                        action_url=f"/trips/{trip.id}",
                        metadata_json={
                            "trip_id": str(trip.id),
                            "utilization_pct": float(pct),
                        },
                    )
                    if alert is not None:
                        touched += 1

    return touched