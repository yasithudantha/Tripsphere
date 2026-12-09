from datetime import datetime, timezone as dt_timezone
from bookings.models import BookingRecord
from itineraries.models import Itinerary
from trips.models import Trip


def evaluate_booking_windows(booking: BookingRecord, now_utc: datetime | None = None) -> dict:
    now = now_utc or datetime.now(dt_timezone.utc)
    hours_to_start = round((booking.start_at_utc - now).total_seconds() / 3600.0, 2)

    if booking.status == BookingRecord.Status.CANCELLED:
        return {
            "cancellation_window_status": "CANCELLED",
            "hours_until_cancellation_deadline": None,
            "hours_until_start": hours_to_start,
            "is_cancellable_free": False,
        }

    if booking.refundability == BookingRecord.Refundability.NON_REFUNDABLE:
        return {
            "cancellation_window_status": "NON_REFUNDABLE",
            "hours_until_cancellation_deadline": None,
            "hours_until_start": hours_to_start,
            "is_cancellable_free": False,
        }

    if booking.cancellation_deadline_utc is None:
        return {
            "cancellation_window_status": "NO_DEADLINE_RECORDED",
            "hours_until_cancellation_deadline": None,
            "hours_until_start": hours_to_start,
            "is_cancellable_free": booking.refundability == BookingRecord.Refundability.FULL_REFUND,
        }

    hours_to_deadline = round(
        (booking.cancellation_deadline_utc - now).total_seconds() / 3600.0, 2
    )
    if hours_to_deadline <= 0:
        window_status = "DEADLINE_PASSED"
        is_free = False
    elif hours_to_deadline <= 24.0:
        window_status = "EXPIRING_SOON"
        is_free = booking.refundability == BookingRecord.Refundability.FULL_REFUND
    else:
        window_status = "FREE_CANCELLATION_OPEN"
        is_free = booking.refundability == BookingRecord.Refundability.FULL_REFUND

    return {
        "cancellation_window_status": window_status,
        "hours_until_cancellation_deadline": hours_to_deadline,
        "hours_until_start": hours_to_start,
        "is_cancellable_free": is_free,
    }


def _ics_escape(value: str) -> str:
    return (
        value.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\r\n", "\\n")
        .replace("\n", "\\n")
    )


def _format_ics_utc(dt: datetime) -> str:
    utc_dt = dt.astimezone(dt_timezone.utc)
    return utc_dt.strftime("%Y%m%dT%H%M%SZ")


def build_trip_ics_calendar(trip: Trip) -> str:
    now_stamp = _format_ics_utc(datetime.now(dt_timezone.utc))
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//TripSphere//Journey Calendar 1.0//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:{_ics_escape(trip.title)}",
    ]

    bookings = BookingRecord.objects.filter(trip=trip).exclude(
        status=BookingRecord.Status.CANCELLED
    )
    for b in bookings:
        desc_parts = [f"Type: {b.booking_type}", f"Status: {b.status}"]
        if b.provider_name:
            desc_parts.append(f"Provider: {b.provider_name}")
        if b.confirmation_code:
            desc_parts.append(f"Confirmation/PNR: {b.confirmation_code}")
        if b.cancellation_deadline_utc:
            desc_parts.append(
                f"Cancellation Deadline (UTC): {b.cancellation_deadline_utc.isoformat()}"
            )
        if b.notes:
            desc_parts.append(b.notes)

        summary = f"[{b.booking_type}] {b.title}"
        if b.confirmation_code:
            summary += f" ({b.confirmation_code})"

        lines.extend(
            [
                "BEGIN:VEVENT",
                f"UID:booking-{b.id}@tripsphere.local",
                f"DTSTAMP:{now_stamp}",
                f"DTSTART:{_format_ics_utc(b.start_at_utc)}",
                f"DTEND:{_format_ics_utc(b.end_at_utc)}",
                f"SUMMARY:{_ics_escape(summary)}",
                f"LOCATION:{_ics_escape(b.location_name)}",
                f"DESCRIPTION:{_ics_escape(' | '.join(desc_parts))}",
                "STATUS:CONFIRMED",
                "BEGIN:VALARM",
                "TRIGGER:-PT24H",
                "ACTION:DISPLAY",
                f"DESCRIPTION:24h reminder: {_ics_escape(b.title)}",
                "END:VALARM",
                "END:VEVENT",
            ]
        )

    active_itin = (
        Itinerary.objects.filter(trip=trip, status=Itinerary.Status.ACTIVE)
        .prefetch_related("items")
        .first()
    )
    if active_itin is not None:
        for item in active_itin.items.all():
            desc = f"Itinerary v{active_itin.version_number} ({item.item_type}) | TZ: {item.iana_timezone}"
            if item.notes:
                desc += f" | {item.notes}"
            lines.extend(
                [
                    "BEGIN:VEVENT",
                    f"UID:itin-item-{item.id}@tripsphere.local",
                    f"DTSTAMP:{now_stamp}",
                    f"DTSTART:{_format_ics_utc(item.start_at_utc)}",
                    f"DTEND:{_format_ics_utc(item.end_at_utc)}",
                    f"SUMMARY:{_ics_escape(f'[PLAN] {item.title}')}",
                    f"LOCATION:{_ics_escape(item.location_name)}",
                    f"DESCRIPTION:{_ics_escape(desc)}",
                    "END:VEVENT",
                ]
            )

    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"