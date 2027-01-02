"""Central plan/pricing configuration for VIZU Pay.

Prices are placeholders in UZS pending real business figures — change here,
nowhere else. Not wired to any external gateway (see gateways.py).
"""

# PLAN_TRIAL is kept only so historical orders/audit log rows referencing
# it (created back when the 7-day trial existed) still resolve a label —
# the trial feature itself is fully removed: no endpoint grants it, and it
# is deliberately absent from PAID_PLANS/ALL_PLANS so nothing new can be
# created with this plan.
PLAN_TRIAL = "TRIAL"
PLAN_PROMO = "PROMO"
PLAN_MONTH_1 = "MONTH_1"
PLAN_MONTH_3 = "MONTH_3"
PLAN_MONTH_6 = "MONTH_6"
PLAN_MONTH_12 = "MONTH_12"

from .offers import GA1_PLAN, GA2_PLAN, GB1_PLAN, ML_PREMIUM_PLAN, OFFER_CODES, TEACHER_COURSE_PLAN, offer_label  # noqa: E402

# Time-based Premium plans. No longer sold (replaced by the Angebote course
# offers in offers.py) but kept so historical orders, revenue and labels
# still resolve, and existing Premium users keep their access.
PAID_PLANS = {PLAN_MONTH_1, PLAN_MONTH_3, PLAN_MONTH_6, PLAN_MONTH_12}
ALL_PLANS = PAID_PLANS | {PLAN_TRIAL, PLAN_PROMO, ML_PREMIUM_PLAN, GA1_PLAN, GA2_PLAN, GB1_PLAN, TEACHER_COURSE_PLAN} | OFFER_CODES

# Every plan that represents real money — used by the admin revenue figures.
REVENUE_PLANS = PAID_PLANS | OFFER_CODES | {ML_PREMIUM_PLAN, GA1_PLAN, GA2_PLAN, GB1_PLAN, TEACHER_COURSE_PLAN}

PLAN_CONFIG = {
    PLAN_TRIAL: {"days": 7, "price": 0, "label": "7-Day Trial (discontinued)"},
    PLAN_PROMO: {"days": 0, "price": 0, "label": "Promo Code"},
    PLAN_MONTH_1: {"days": 30, "price": 49_000, "label": "1 Month"},
    PLAN_MONTH_3: {"days": 90, "price": 129_000, "label": "3 Months"},
    PLAN_MONTH_6: {"days": 180, "price": 229_000, "label": "6 Months"},
    PLAN_MONTH_12: {"days": 365, "price": 399_000, "label": "12 Months"},
}

# Manual bank transfer — authoritative card numbers, the ONLY place they are
# defined (served by GET /vizu-pay/payment-cards to the checkout). Do not
# change without explicit instruction; must stay identical to what the
# Telegram bot shows. 2026-10-20: 9860 3501 4490 7192 -> 9860 0401 1406 3742;
# the Visa card was removed the same day.
# 2027-01-01: 9860 0401 1406 3742 -> 5614 6848 0981 9145 (site only; the bot is a separate service).
# 2027-01-02: that card is shown as UzCard, a Visa card was added under it, both held by Mahmudov Z (site only).
PAYMENT_CARDS = [
    {"label": "UzCard", "number": "5614684809819145", "holder": "Mahmudov Z"},
    {"label": "Visa", "number": "4916991206255445", "holder": "Mahmudov Z"},
]

# Methods a new order may be submitted with. The student no longer chooses one:
# the checkout sends UZCARD. HUMO is still accepted for pages opened before
# that; TELEGRAM / MASTERCARD are refused, old orders keep their stored value.
PAYMENT_METHOD_UZCARD = "UZCARD"
PAYMENT_METHOD_HUMO = "HUMO"
PAYMENT_METHOD_VISA = "VISA"
PAYMENT_METHOD_TRIAL = "TRIAL"
PAYMENT_METHOD_PROMO = "PROMO"

PAYMENT_METHODS = {
    PAYMENT_METHOD_UZCARD,
    PAYMENT_METHOD_HUMO,
    PAYMENT_METHOD_VISA,
}

STATUS_PENDING = "PENDING"
STATUS_APPROVED = "APPROVED"
STATUS_REJECTED = "REJECTED"
STATUS_EXPIRED = "EXPIRED"
STATUS_REFUNDED = "REFUNDED"
STATUS_CANCELLED = "CANCELLED"  # the student cancelled a pending order, or the Super Admin revoked a manual grant
STATUS_FAILED = "FAILED"  # an automated payment provider reported the payment as failed (never counted as a rejection)

# gateway of an access a Super Admin granted by hand (final_amount 0, not a purchase: excluded from revenue / purchase counts)
GATEWAY_ADMIN_GRANT = "admin_grant"

ORDER_REVIEW_WINDOW_DAYS = 3

# A user is blocked from submitting new payment requests once this many of
# their orders have been rejected by an admin (never for cancellations,
# uploads failures, or system-level duplicate rejections — see
# VizuPayService.create_order/AdminVizuPayService.reject_order, the only
# place this counter is ever incremented). Not a stored field — computed
# from COUNT(status=REJECTED), so no migration and no risk of the counter
# drifting from the actual order history.
MAX_REJECTIONS = 3


def plan_label(plan: str) -> str:
    return offer_label(plan) or PLAN_CONFIG.get(plan, {}).get("label", plan)


def plan_days(plan: str) -> int:
    return PLAN_CONFIG.get(plan, {}).get("days", 0)


def plan_price(plan: str) -> int:
    return PLAN_CONFIG.get(plan, {}).get("price", 0)
