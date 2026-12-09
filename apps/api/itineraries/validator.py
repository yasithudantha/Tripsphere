from collections import defaultdict
from decimal import Decimal
import math
from zoneinfo import ZoneInfo
from itineraries.models import Itinerary, ItineraryItem


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = (
        math.sin(dphi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    )
    return 2.0 * r * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


def validate_itinerary(itinerary: Itinerary) -> dict:
    """Deterministic schedule conflict, buffer, bounds, and transit feasibility check."""
    trip = itinerary.trip
    items = list(
        itinerary.items.all().order_by("start_at_utc", "end_at_utc", "created_at")
    )
    issues: list[dict] = []
    totals_by_currency: dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))

    for item in items:
        totals_by_currency[item.currency] += item.estimated_cost

        if item.end_at_utc <= item.start_at_utc:
            issues.append(
                {
                    "severity": "ERROR",
                    "code": "INVALID_TIME_RANGE",
                    "item_ids": [str(item.id)],
                    "message": f"'{item.title}' ends at or before its start time.",
                }
            )

        local_start_date = item.start_at_utc.astimezone(ZoneInfo(item.iana_timezone)).date()
        if local_start_date < trip.start_date or local_start_date > trip.end_date:
            issues.append(
                {
                    "severity": "ERROR",
                    "code": "OUTSIDE_TRIP_DATES",
                    "item_ids": [str(item.id)],
                    "message": (
                        f"'{item.title}' starts on {local_start_date.isoformat()} ({item.iana_timezone}), "
                        f"outside trip dates {trip.start_date.isoformat()} to {trip.end_date.isoformat()}."
                    ),
                }
            )

    # Pairwise checks across timed non-lodging segments
    timed_items = [i for i in items if i.item_type != ItineraryItem.ItemType.LODGING]
    for idx in range(1, len(timed_items)):
        prev = timed_items[idx - 1]
        curr = timed_items[idx]
        gap_seconds = (curr.start_at_utc - prev.end_at_utc).total_seconds()
        gap_minutes = int(gap_seconds // 60)

        if gap_seconds < 0:
            overlap_mins = abs(gap_minutes)
            issues.append(
                {
                    "severity": "ERROR",
                    "code": "OVERLAPPING_SEGMENTS",
                    "item_ids": [str(prev.id), str(curr.id)],
                    "message": (
                        f"'{curr.title}' overlaps with '{prev.title}' by {overlap_mins} minute(s)."
                    ),
                }
            )
            continue

        if curr.item_type == ItineraryItem.ItemType.FLIGHT and gap_minutes < 90:
            issues.append(
                {
                    "severity": "WARNING",
                    "code": "INSUFFICIENT_FLIGHT_BUFFER",
                    "item_ids": [str(prev.id), str(curr.id)],
                    "message": (
                        f"Only {gap_minutes} min between '{prev.title}' and flight '{curr.title}' "
                        f"(recommend >= 90 min airport buffer)."
                    ),
                }
            )
        elif (
            gap_minutes < 30
            and prev.item_type != ItineraryItem.ItemType.TRANSFER
            and curr.item_type != ItineraryItem.ItemType.TRANSFER
        ):
            issues.append(
                {
                    "severity": "WARNING",
                    "code": "TIGHT_TURNAROUND",
                    "item_ids": [str(prev.id), str(curr.id)],
                    "message": (
                        f"Tight {gap_minutes} min gap between '{prev.title}' and '{curr.title}' "
                        f"with no transfer segment."
                    ),
                }
            )

        if (
            prev.latitude is not None
            and prev.longitude is not None
            and curr.latitude is not None
            and curr.longitude is not None
            and curr.item_type != ItineraryItem.ItemType.FLIGHT
        ):
            dist_km = _haversine_km(
                float(prev.latitude),
                float(prev.longitude),
                float(curr.latitude),
                float(curr.longitude),
            )
            if dist_km > 5.0:
                max_ground_speed_kmh = 120.0
                if gap_minutes == 0 or (dist_km / (gap_minutes / 60.0)) > max_ground_speed_kmh:
                    issues.append(
                        {
                            "severity": "WARNING",
                            "code": "IMPOSSIBLE_TRANSIT_SPEED",
                            "item_ids": [str(prev.id), str(curr.id)],
                            "message": (
                                f"'{prev.title}' to '{curr.title}' is {dist_km:.1f} km apart "
                                f"with only {gap_minutes} min available."
                            ),
                        }
                    )

    error_count = sum(1 for i in issues if i["severity"] == "ERROR")
    warning_count = sum(1 for i in issues if i["severity"] == "WARNING")

    return {
        "is_valid": error_count == 0,
        "error_count": error_count,
        "warning_count": warning_count,
        "item_count": len(items),
        "estimated_total_by_currency": {
            cur: f"{amt:.2f}" for cur, amt in sorted(totals_by_currency.items())
        },
        "issues": issues,
    }