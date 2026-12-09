from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
import hashlib
from suppliers.models import SupplierProvider


@dataclass(frozen=True)
class OfferSearchQuery:
    vertical: str
    origin: str
    destination: str
    start_date: date
    end_date: date
    party_size: int
    currency: str
    iana_timezone: str = "UTC"


@dataclass(frozen=True)
class NormalizedOffer:
    external_offer_ref: str
    title: str
    origin_code: str
    destination_code: str
    departure_or_checkin_utc: datetime
    arrival_or_checkout_utc: datetime
    iana_timezone: str
    unit_price: Decimal
    taxes_and_fees: Decimal
    total_price: Decimal
    currency: str
    cancellation_policy: str
    source_mode: str
    metadata_json: dict


class BaseSupplierAdapter(ABC):
    def __init__(self, provider: SupplierProvider):
        self.provider = provider

    @abstractmethod
    def search(self, query: OfferSearchQuery) -> list[NormalizedOffer]:
        raise NotImplementedError


def _money(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


CURRENCY_MULTIPLIERS = {
    "USD": Decimal("1.00"),
    "EUR": Decimal("0.92"),
    "GBP": Decimal("0.79"),
    "LKR": Decimal("300.00"),
    "JPY": Decimal("150.00"),
}

VERTICAL_BASE_RATES = {
    "FLIGHT": Decimal("180.00"),
    "HOTEL": Decimal("95.00"),
    "RAIL": Decimal("24.00"),
    "BUS": Decimal("12.00"),
    "CAR_RENTAL": Decimal("45.00"),
    "EVENT": Decimal("35.00"),
}

TIERS = [
    ("Saver", Decimal("0.85"), "Non-refundable; date change fee applies", 6, 4),
    ("Standard", Decimal("1.00"), "Free cancellation up to 48 hours before start", 9, 3),
    ("Flex Plus", Decimal("1.30"), "100% refundable up to 2 hours before start", 14, 2),
]


class DeterministicSimulatorAdapter(BaseSupplierAdapter):
    """Local-first deterministic simulator producing reproducible offers across all 6 verticals."""

    def search(self, query: OfferSearchQuery) -> list[NormalizedOffer]:
        if not self.provider.is_enabled or self.provider.source_mode == SupplierProvider.SourceMode.MANUAL_FALLBACK:
            return []

        base_usd = VERTICAL_BASE_RATES.get(self.provider.vertical, Decimal("50.00"))
        fx = CURRENCY_MULTIPLIERS.get(query.currency, Decimal("1.00"))
        nights_or_days = max(1, (query.end_date - query.start_date).days)
        multiplier_units = (
            nights_or_days
            if self.provider.vertical in {"HOTEL", "CAR_RENTAL"}
            else max(1, query.party_size)
        )

        offers: list[NormalizedOffer] = []
        for idx, (tier_name, tier_factor, policy, dep_hour, duration_hours) in enumerate(TIERS):
            seed_str = f"{self.provider.code}|{query.vertical}|{query.origin}|{query.destination}|{query.start_date}|{query.party_size}|{idx}"
            digest = hashlib.sha256(seed_str.encode("utf-8")).hexdigest()
            jitter_pct = Decimal(int(digest[:4], 16) % 21 - 10) / Decimal("100")  # -0.10 to +0.10

            unit = _money(base_usd * fx * tier_factor * (Decimal("1.00") + jitter_pct))
            subtotal = _money(unit * Decimal(multiplier_units))
            taxes = _money(subtotal * Decimal("0.12"))
            total = _money(subtotal + taxes)

            start_dt = datetime.combine(query.start_date, time(dep_hour, 0), tzinfo=timezone.utc)
            if self.provider.vertical in {"HOTEL", "CAR_RENTAL"}:
                end_dt = datetime.combine(
                    query.start_date + timedelta(days=nights_or_days), time(11, 0), tzinfo=timezone.utc
                )
            else:
                end_dt = start_dt + timedelta(hours=duration_hours)

            origin_label = query.origin or query.destination
            title = (
                f"{self.provider.name} — {tier_name} ({origin_label} → {query.destination})"
                if query.origin
                else f"{self.provider.name} — {tier_name} ({query.destination})"
            )

            offers.append(
                NormalizedOffer(
                    external_offer_ref=f"{self.provider.code}-{digest[:10].upper()}",
                    title=title,
                    origin_code=query.origin,
                    destination_code=query.destination,
                    departure_or_checkin_utc=start_dt,
                    arrival_or_checkout_utc=end_dt,
                    iana_timezone=query.iana_timezone,
                    unit_price=unit,
                    taxes_and_fees=taxes,
                    total_price=total,
                    currency=query.currency,
                    cancellation_policy=policy,
                    source_mode=self.provider.source_mode,
                    metadata_json={
                        "tier": tier_name,
                        "party_size": query.party_size,
                        "units": multiplier_units,
                        "provider_code": self.provider.code,
                    },
                )
            )
        return offers


def get_adapter_for_provider(provider: SupplierProvider) -> BaseSupplierAdapter:
    return DeterministicSimulatorAdapter(provider)