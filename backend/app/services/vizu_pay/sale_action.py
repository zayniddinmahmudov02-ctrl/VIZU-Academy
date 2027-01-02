"""The time-limited A1–C1 action (owner 2026-12-29; run again until 10 January, owner 2027-01-02).

Until 2027-01-10 23:59:59 (Asia/Tashkent) the only course offer on sale is the A1–C1 package: 1 000 000 struck through, 200 000 so'm, "-80%".
Nothing is written to the database: this is an overlay on the configured offers (offers.effective), decided by the SERVER clock on every call, so the previous
prices and packages come back by themselves at the deadline. Orders keep the price and levels they were created with; access already bought is not touched.

While it runs nothing else lowers the price of the action package: no promo code, no medal reward, no VIZU Coin; course promo codes cannot be
redeemed either (Multilevel codes are another product and stay). Afterwards VC pay at most half again
(services/coin/checkout.py). settings.SALE_ACTION_ENDS_AT: the first moment without the action, ISO 8601 with offset; empty = no action (kill switch)."""

from datetime import datetime, timezone

from app.core.config import settings

PLAN = "A1_C1"
PRICE = 200_000
ORIGINAL_PRICE = 1_000_000
DISCOUNT_PERCENT = 80


def _now() -> datetime:
    return datetime.now(timezone.utc)


def ends_at() -> datetime | None:
    try:
        value = datetime.fromisoformat((settings.SALE_ACTION_ENDS_AT or "").strip())
    except ValueError:
        return None
    return value if value.tzinfo else None  # a time without offset is ambiguous: no action


def active() -> bool:
    end = ends_at()
    return end is not None and _now() < end


def applies_to(plan: str | None) -> bool:
    """`plan` is the action package while the action runs: no further discount of any kind."""
    return plan == PLAN and active()


def apply(offers: dict[str, dict]) -> None:
    """Puts the action on the per-call copy of the configured offers. Without the A1–C1 package nothing changes: the action never closes all sales."""
    if PLAN not in offers or not active():
        return
    for code, cfg in offers.items():
        if code == PLAN:
            cfg.update(sale_price=PRICE, original_price=ORIGINAL_PRICE, discount_percent=DISCOUNT_PERCENT)
        else:
            cfg.update(status="DISABLED", active=False)  # not listed, not orderable
