from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP
import json
from urllib.error import URLError
from urllib.request import urlopen

from django.utils import timezone
from budgets.models import FxRateSnapshot

# Reference units per 1 USD (used as deterministic offline/non-ECB pivot fallback)
USD_PER_UNIT: dict[str, Decimal] = {
    "USD": Decimal("1.00000000"),
    "LKR": Decimal("0.00333333"),  # 1 USD ~ 300.00 LKR
    "EUR": Decimal("1.08500000"),
    "GBP": Decimal("1.27000000"),
    "JPY": Decimal("0.00665000"),
    "SGD": Decimal("0.74500000"),
    "AUD": Decimal("0.65500000"),
    "CAD": Decimal("0.73000000"),
    "INR": Decimal("0.01190000"),
    "THB": Decimal("0.02850000"),
    "AED": Decimal("0.27229400"),
}

RATE_QUANT = Decimal("0.00000001")
MONEY_QUANT = Decimal("0.01")


def convert_amount(amount: Decimal, rate: Decimal) -> Decimal:
    return (amount * rate).quantize(MONEY_QUANT, rounding=ROUND_HALF_UP)


def _fetch_frankfurter_rate(source_currency: str, target_currency: str) -> Decimal | None:
    url = f"https://api.frankfurter.app/latest?from={source_currency}&to={target_currency}"
    try:
        with urlopen(url, timeout=2.5) as resp:
            if resp.status != 200:
                return None
            payload = json.loads(resp.read().decode("utf-8"))
            raw_rate = payload.get("rates", {}).get(target_currency)
            if raw_rate is None:
                return None
            return Decimal(str(raw_rate)).quantize(RATE_QUANT, rounding=ROUND_HALF_UP)
    except (URLError, TimeoutError, ValueError, KeyError, OSError):
        return None


def _compute_reference_rate(source_currency: str, target_currency: str) -> Decimal:
    src_usd = USD_PER_UNIT.get(source_currency, Decimal("1.00000000"))
    dst_usd = USD_PER_UNIT.get(target_currency, Decimal("1.00000000"))
    return (src_usd / dst_usd).quantize(RATE_QUANT, rounding=ROUND_HALF_UP)


def resolve_fx_snapshot(
    source_currency: str,
    target_currency: str,
    *,
    manual_rate: Decimal | None = None,
    force_refresh: bool = False,
) -> FxRateSnapshot:
    src = source_currency.strip().upper()
    dst = target_currency.strip().upper()

    if src == dst:
        existing = FxRateSnapshot.objects.filter(
            source_currency=src, target_currency=dst, source="IDENTITY"
        ).first()
        if existing:
            return existing
        return FxRateSnapshot.objects.create(
            source_currency=src,
            target_currency=dst,
            rate=Decimal("1.00000000"),
            source="IDENTITY",
        )

    if manual_rate is not None:
        quantized_manual = Decimal(str(manual_rate)).quantize(RATE_QUANT, rounding=ROUND_HALF_UP)
        return FxRateSnapshot.objects.create(
            source_currency=src,
            target_currency=dst,
            rate=quantized_manual,
            source="MANUAL_OVERRIDE",
        )

    if not force_refresh:
        cutoff = timezone.now() - timedelta(hours=6)
        recent = FxRateSnapshot.objects.filter(
            source_currency=src,
            target_currency=dst,
            fetched_at_utc__gte=cutoff,
        ).first()
        if recent is not None:
            return recent

    live_rate = _fetch_frankfurter_rate(src, dst)
    if live_rate is not None and live_rate > Decimal("0"):
        return FxRateSnapshot.objects.create(
            source_currency=src,
            target_currency=dst,
            rate=live_rate,
            source="FRANKFURTER_ECB",
        )

    fallback_rate = _compute_reference_rate(src, dst)
    return FxRateSnapshot.objects.create(
        source_currency=src,
        target_currency=dst,
        rate=fallback_rate,
        source="OFFLINE_REFERENCE",
    )