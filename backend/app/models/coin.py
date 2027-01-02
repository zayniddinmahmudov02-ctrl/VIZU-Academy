"""VIZU Coin (VC): the platform's virtual economy. Integer VC units only, no floats anywhere.

* The LEDGER is the source of truth: `coin_ledger_transactions` (one business event) + `coin_ledger_entries` (balanced debit / credit legs, sum(D) = sum(C)). Rows are immutable
  (database triggers refuse UPDATE / DELETE); a correction is a new REVERSAL transaction that points at the original (`reversal_of`, unique).
* `coin_ledger_accounts.balance` is the cached running balance of one account (credits - debits), updated in the same database transaction as the entries under a row lock and
  checked against the entries by the reconciliation (services/coin/reconcile.py). User accounts can never be negative (CHECK).
  User accounts: EARNED / PURCHASED / PROMO (spendable) and RES_EARNED / RES_PURCHASED / RES_PROMO (reserved by a pending cash-out); system accounts: ISSUE_* (counterparty of every credit
  that creates VC, so it runs negative = total issued), SHOP, REDEEMED, FEES, EXPIRED.
* The user id of every financial table is a plain UUID without a foreign key on purpose: financial history must outlive the user row and the immutable ledger cannot be touched by
  an ON DELETE action.
* Cash-out (`coin_redemption_*`) is fully modelled but closed: see services/coin/settings.py (feature flags default off, server master locks in core/config.py).
* There is no table, column or endpoint for user-to-user transfers (permanently out of scope)."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel

# ---- wallet -----------------------------------------------------------------------------------------------------------------------------------------------------------------

WALLET_STATUSES = ("ACTIVE", "RESTRICTED", "FROZEN", "CLOSED")
KYC_STATUSES = ("NONE", "PENDING", "VERIFIED", "REJECTED")


class CoinWallet(BaseModel):
    __tablename__ = "coin_wallets"
    __table_args__ = (
        UniqueConstraint("user_id", name="uq_coin_wallets_user"),
        CheckConstraint("status IN ('ACTIVE','RESTRICTED','FROZEN','CLOSED')", name="ck_coin_wallets_status"),
        CheckConstraint("kyc_status IN ('NONE','PENDING','VERIFIED','REJECTED')", name="ck_coin_wallets_kyc"),
        Index("ix_coin_wallets_status", "status"),
    )

    user_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    status: Mapped[str] = mapped_column(String(12), nullable=False, default="ACTIVE", server_default="ACTIVE")
    status_reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    status_changed_by: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    status_changed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    kyc_status: Mapped[str] = mapped_column(String(10), nullable=False, default="NONE", server_default="NONE")
    kyc_verified_by: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    kyc_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


# ---- ledger -----------------------------------------------------------------------------------------------------------------------------------------------------------------

USER_ACCOUNT_CODES = ("EARNED", "PURCHASED", "PROMO", "RES_EARNED", "RES_PURCHASED", "RES_PROMO")
SYSTEM_ACCOUNT_CODES = ("ISSUE_EARNED", "ISSUE_PURCHASED", "ISSUE_PROMO", "SHOP", "COURSES", "REDEEMED", "FEES", "EXPIRED")
TX_TYPES = (
    "EARN_REWARD", "PURCHASE", "PURCHASE_BONUS", "PROMOTIONAL_CREDIT", "ADMIN_CREDIT", "SPEND", "REFUND", "ADMIN_DEBIT", "REDEMPTION_REQUEST", "REDEMPTION_RESERVE",
    "REDEMPTION_RELEASE", "REDEMPTION_PAID", "REDEMPTION_FEE", "REVERSAL", "EXPIRATION",
)


class CoinLedgerAccount(BaseModel):
    __tablename__ = "coin_ledger_accounts"
    __table_args__ = (
        CheckConstraint("kind IN ('USER','SYSTEM')", name="ck_coin_ledger_accounts_kind"),
        CheckConstraint("(kind = 'USER') = (user_id IS NOT NULL)", name="ck_coin_ledger_accounts_owner"),
        CheckConstraint("kind = 'SYSTEM' OR balance >= 0", name="ck_coin_ledger_accounts_no_negative"),
        Index("uq_coin_ledger_accounts_user_code", "user_id", "code", unique=True, postgresql_where=text("user_id IS NOT NULL")),
        Index("uq_coin_ledger_accounts_system_code", "code", unique=True, postgresql_where=text("user_id IS NULL")),
    )

    kind: Mapped[str] = mapped_column(String(6), nullable=False)
    code: Mapped[str] = mapped_column(String(20), nullable=False)
    user_id: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    balance: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0, server_default="0")


class CoinLedgerTransaction(BaseModel):
    __tablename__ = "coin_ledger_transactions"
    __table_args__ = (
        UniqueConstraint("reference", name="uq_coin_ledger_transactions_reference"),
        UniqueConstraint("idempotency_key", name="uq_coin_ledger_transactions_idem"),
        CheckConstraint("amount > 0", name="ck_coin_ledger_transactions_amount"),
        CheckConstraint("status = 'COMPLETED'", name="ck_coin_ledger_transactions_status"),
        Index("uq_coin_ledger_transactions_reversal_of", "reversal_of", unique=True, postgresql_where=text("reversal_of IS NOT NULL")),
        Index("ix_coin_ledger_transactions_user", "user_id", "created_at"),
        Index("ix_coin_ledger_transactions_related", "related_type", "related_id"),
        Index("ix_coin_ledger_transactions_type", "type", "created_at"),
    )

    reference: Mapped[str] = mapped_column(String(40), nullable=False)
    type: Mapped[str] = mapped_column(String(24), nullable=False)
    user_id: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    amount: Mapped[int] = mapped_column(BigInteger, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="VC", server_default="VC")
    source_category: Mapped[str | None] = mapped_column(String(10), nullable=True)
    related_type: Mapped[str | None] = mapped_column(String(30), nullable=True)
    related_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    idempotency_key: Mapped[str] = mapped_column(String(160), nullable=False)
    status: Mapped[str] = mapped_column(String(10), nullable=False, default="COMPLETED", server_default="COMPLETED")
    description_key: Mapped[str | None] = mapped_column(String(40), nullable=True)
    description: Mapped[str | None] = mapped_column(String(300), nullable=True)
    reversal_of: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("coin_ledger_transactions.id", ondelete="RESTRICT"), nullable=True)
    meta: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=text("now()"))


class CoinLedgerEntry(BaseModel):
    __tablename__ = "coin_ledger_entries"
    __table_args__ = (
        CheckConstraint("direction IN ('D','C')", name="ck_coin_ledger_entries_direction"),
        CheckConstraint("amount > 0", name="ck_coin_ledger_entries_amount"),
        Index("ix_coin_ledger_entries_tx", "transaction_id"),
        Index("ix_coin_ledger_entries_account", "account_id", "created_at"),
    )

    transaction_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("coin_ledger_transactions.id", ondelete="RESTRICT"), nullable=False)
    account_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("coin_ledger_accounts.id", ondelete="RESTRICT"), nullable=False)
    direction: Mapped[str] = mapped_column(String(1), nullable=False)
    amount: Mapped[int] = mapped_column(BigInteger, nullable=False)


# ---- rewards ----------------------------------------------------------------------------------------------------------------------------------------------------------------

REWARD_EVENT_TYPES = (
    "lesson_completed", "module_completed", "learning_path_completed", "course_completed", "test_completed", "test_score", "test_perfect", "test_first_attempt_pass",
    "crossword_room_completed", "crossword_completed", "battle_victory", "game_achievement", "tournament_achievement", "daily_login", "streak_7", "streak_30",
    "challenge_completed", "medal_earned", "campaign",
    # official economy (2026-12-07): activity events with their own server-side trackers (services/coin/activity.py)
    "dictionary_words", "music_listening", "movie_completed", "modelltest_completed", "book_read", "checkers_match_completed", "battle_match_completed",
    "video_lesson_watched", "course_purchased", "mock_purchased",
    # VIZU Dialog (2026-12-09): a finished dialogue topic, paid once per student and topic (services/coin/hooks.py:dialog_completed)
    "dialog_completed",
)


class CoinRewardRule(BaseModel):
    __tablename__ = "coin_reward_rules"
    __table_args__ = (
        UniqueConstraint("code", name="uq_coin_reward_rules_code"),
        CheckConstraint("amount > 0", name="ck_coin_reward_rules_amount"),
        CheckConstraint("min_score IS NULL OR (min_score >= 0 AND min_score <= 100)", name="ck_coin_reward_rules_score"),
        CheckConstraint("daily_limit IS NULL OR daily_limit >= 1", name="ck_coin_reward_rules_daily"),
        CheckConstraint("weekly_limit IS NULL OR weekly_limit >= 1", name="ck_coin_reward_rules_weekly"),
        CheckConstraint("monthly_limit IS NULL OR monthly_limit >= 1", name="ck_coin_reward_rules_monthly"),
        CheckConstraint("max_total IS NULL OR max_total >= 1", name="ck_coin_reward_rules_max_total"),
        Index("ix_coin_reward_rules_event", "event_type", "is_active"),
    )

    code: Mapped[str] = mapped_column(String(60), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)
    event_type: Mapped[str] = mapped_column(String(40), nullable=False)
    amount: Mapped[int] = mapped_column(BigInteger, nullable=False)
    level: Mapped[str | None] = mapped_column(String(4), nullable=True)
    min_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    required_activity: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    daily_limit: Mapped[int | None] = mapped_column(Integer, nullable=True)
    weekly_limit: Mapped[int | None] = mapped_column(Integer, nullable=True)
    monthly_limit: Mapped[int | None] = mapped_column(Integer, nullable=True)
    max_total: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    repeatable: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    starts_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    priority: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    campaign: Mapped[str | None] = mapped_column(String(60), nullable=True)
    updated_by: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)


class CoinRewardEvent(BaseModel):
    """One granted reward. The unique key (user, rule, event reference) is the duplicate guard: the same lesson / attempt / match can never pay the same rule twice."""

    __tablename__ = "coin_reward_events"
    __table_args__ = (
        UniqueConstraint("user_id", "rule_id", "event_ref", name="uq_coin_reward_events_once"),
        CheckConstraint("amount > 0", name="ck_coin_reward_events_amount"),
        Index("ix_coin_reward_events_user_rule", "user_id", "rule_id", "created_at"),
        Index("ix_coin_reward_events_user", "user_id", "created_at"),
    )

    user_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    rule_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("coin_reward_rules.id", ondelete="RESTRICT"), nullable=False)
    event_type: Mapped[str] = mapped_column(String(40), nullable=False)
    event_ref: Mapped[str] = mapped_column(String(120), nullable=False)
    amount: Mapped[int] = mapped_column(BigInteger, nullable=False)
    ledger_transaction_id: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("coin_ledger_transactions.id", ondelete="RESTRICT"), nullable=True)


# ---- VC purchases -----------------------------------------------------------------------------------------------------------------------------------------------------------


class CoinPackage(BaseModel):
    __tablename__ = "coin_packages"
    __table_args__ = (
        UniqueConstraint("code", name="uq_coin_packages_code"),
        CheckConstraint("vc_amount > 0 AND bonus_vc >= 0 AND price_uzs > 0", name="ck_coin_packages_values"),
        CheckConstraint("per_user_limit IS NULL OR per_user_limit >= 1", name="ck_coin_packages_limit"),
    )

    code: Mapped[str] = mapped_column(String(40), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)
    vc_amount: Mapped[int] = mapped_column(BigInteger, nullable=False)
    bonus_vc: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0, server_default="0")
    price_uzs: Mapped[int] = mapped_column(BigInteger, nullable=False)
    image_url: Mapped[str | None] = mapped_column(String(300), nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    per_user_limit: Mapped[int | None] = mapped_column(Integer, nullable=True)
    starts_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    promo_label: Mapped[str | None] = mapped_column(String(40), nullable=True)


ORDER_STATUSES = ("PENDING", "AWAITING_REVIEW", "PAID", "FAILED", "CANCELLED", "REFUNDED")


class CoinPurchaseOrder(BaseModel):
    __tablename__ = "coin_purchase_orders"
    __table_args__ = (
        CheckConstraint("status IN ('PENDING','AWAITING_REVIEW','PAID','FAILED','CANCELLED','REFUNDED')", name="ck_coin_purchase_orders_status"),
        CheckConstraint("vc_amount > 0 AND bonus_vc >= 0 AND price_uzs > 0", name="ck_coin_purchase_orders_values"),
        UniqueConstraint("credit_tx_id", name="uq_coin_purchase_orders_credit_tx"),
        Index("ix_coin_purchase_orders_user", "user_id", "created_at"),
        Index("ix_coin_purchase_orders_status", "status", "created_at"),
        Index("uq_coin_purchase_orders_gateway_ref", "gateway", "gateway_reference", unique=True, postgresql_where=text("gateway_reference IS NOT NULL")),
    )

    user_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    package_id: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("coin_packages.id", ondelete="SET NULL"), nullable=True)
    package_name: Mapped[str] = mapped_column(String(120), nullable=False)
    vc_amount: Mapped[int] = mapped_column(BigInteger, nullable=False)
    bonus_vc: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0, server_default="0")
    price_uzs: Mapped[int] = mapped_column(BigInteger, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="UZS", server_default="UZS")
    gateway: Mapped[str] = mapped_column(String(30), nullable=False, default="manual", server_default="manual")
    gateway_reference: Mapped[str | None] = mapped_column(String(255), nullable=True)
    payer_note: Mapped[str | None] = mapped_column(String(300), nullable=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="PENDING", server_default="PENDING")
    status_reason: Mapped[str | None] = mapped_column(String(300), nullable=True)
    reviewed_by: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    credit_tx_id: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("coin_ledger_transactions.id", ondelete="RESTRICT"), nullable=True)
    refund_tx_id: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("coin_ledger_transactions.id", ondelete="RESTRICT"), nullable=True)


class CoinPaymentEvent(BaseModel):
    """Every verified provider message (provider, transaction id, status) once - the replay guard of the purchase callbacks."""

    __tablename__ = "coin_payment_events"
    __table_args__ = (
        UniqueConstraint("provider", "transaction_id", "event_status", name="uq_coin_payment_events_once"),
        Index("ix_coin_payment_events_order", "order_id"),
    )

    order_id: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("coin_purchase_orders.id", ondelete="SET NULL"), nullable=True)
    provider: Mapped[str] = mapped_column(String(30), nullable=False)
    transaction_id: Mapped[str] = mapped_column(String(255), nullable=False)
    event_status: Mapped[str] = mapped_column(String(12), nullable=False)
    amount: Mapped[int] = mapped_column(BigInteger, nullable=False)
    currency: Mapped[str] = mapped_column(String(10), nullable=False)
    result: Mapped[str] = mapped_column(String(16), nullable=False)
    detail: Mapped[str | None] = mapped_column(String(300), nullable=True)


# ---- shop -------------------------------------------------------------------------------------------------------------------------------------------------------------------

SHOP_CATEGORIES = ("AVATAR", "FRAME", "THEME", "BADGE", "HINT", "CROSSWORD_HINT", "GAME_FEATURE", "COLLECTIBLE", "SEASONAL", "ACCESS", "BACKGROUND", "PROMO", "MENU_BACKGROUND")
DELIVERY_METHODS = ("INVENTORY", "MANUAL")


class CoinShopProduct(BaseModel):
    __tablename__ = "coin_shop_products"
    __table_args__ = (
        UniqueConstraint("code", name="uq_coin_shop_products_code"),
        CheckConstraint("price_vc > 0", name="ck_coin_shop_products_price"),
        CheckConstraint("stock IS NULL OR stock >= 0", name="ck_coin_shop_products_stock"),
        CheckConstraint("per_user_limit IS NULL OR per_user_limit >= 1", name="ck_coin_shop_products_limit"),
        CheckConstraint("delivery_method IN ('INVENTORY','MANUAL')", name="ck_coin_shop_products_delivery"),
        Index("ix_coin_shop_products_category", "category", "is_active"),
    )

    code: Mapped[str] = mapped_column(String(60), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)
    image_url: Mapped[str | None] = mapped_column(String(300), nullable=True)
    category: Mapped[str] = mapped_column(String(20), nullable=False)
    price_vc: Mapped[int] = mapped_column(BigInteger, nullable=False)
    stock: Mapped[int | None] = mapped_column(Integer, nullable=True)
    per_user_limit: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    starts_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    delivery_method: Mapped[str] = mapped_column(String(10), nullable=False, default="INVENTORY", server_default="INVENTORY")
    delivery_payload: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")


class CoinShopOrder(BaseModel):
    __tablename__ = "coin_shop_orders"
    __table_args__ = (
        UniqueConstraint("idempotency_key", name="uq_coin_shop_orders_idem"),
        CheckConstraint("status IN ('COMPLETED','AWAITING_FULFILLMENT','FAILED','REFUNDED')", name="ck_coin_shop_orders_status"),
        CheckConstraint("price_vc > 0 AND quantity >= 1", name="ck_coin_shop_orders_values"),
        Index("ix_coin_shop_orders_user", "user_id", "created_at"),
        Index("ix_coin_shop_orders_product", "product_id", "status"),
    )

    user_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    product_id: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("coin_shop_products.id", ondelete="SET NULL"), nullable=True)
    product_name: Mapped[str] = mapped_column(String(120), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    price_vc: Mapped[int] = mapped_column(BigInteger, nullable=False)
    status: Mapped[str] = mapped_column(String(22), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(120), nullable=False)
    spend_tx_id: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("coin_ledger_transactions.id", ondelete="RESTRICT"), nullable=True)
    refund_tx_id: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("coin_ledger_transactions.id", ondelete="RESTRICT"), nullable=True)
    failure_reason: Mapped[str | None] = mapped_column(String(300), nullable=True)
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class CoinUserItem(BaseModel):
    """What a student owns from the shop (inventory delivery)."""

    __tablename__ = "coin_user_items"
    __table_args__ = (
        UniqueConstraint("user_id", "product_id", name="uq_coin_user_items_user_product"),
        CheckConstraint("quantity >= 0", name="ck_coin_user_items_quantity"),
    )

    user_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    product_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("coin_shop_products.id", ondelete="RESTRICT"), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    equipped: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")


# ---- activity trackers + VC course payment (official economy, 2026-12-07) ----------------------------------------------------------------------------------------------------

class CoinActivityProgress(BaseModel):
    """Server-side progress that turns raw activity into rewards: distinct dictionary words, trusted listening / watching seconds, read pages, the daily-login streak.
    One row per (user, kind, item). `value` is the credited amount (words, seconds, pages, streak days), `units_paid` the reward units already booked from it,
    `last_position` / `last_report_at` the previous report (a position can only advance as fast as real time passes)."""

    __tablename__ = "coin_activity_progress"
    __table_args__ = (
        UniqueConstraint("user_id", "kind", "item_key", name="uq_coin_activity_progress_item"),
        CheckConstraint("value >= 0 AND units_paid >= 0", name="ck_coin_activity_progress_values"),
    )

    user_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String(24), nullable=False)
    item_key: Mapped[str] = mapped_column(String(100), nullable=False)
    value: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0, server_default="0")
    units_paid: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    last_position: Mapped[int | None] = mapped_column(Integer, nullable=True)
    last_report_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    data: Mapped[dict | None] = mapped_column(JSONB, nullable=True)


class CoinVcOffer(BaseModel):
    """An Angebote course package (`course_packages.code`) an administrator allows to be paid with VC. No row = not payable with VC."""

    __tablename__ = "coin_vc_offers"
    __table_args__ = (UniqueConstraint("offer_code", name="uq_coin_vc_offers_code"),)

    offer_code: Mapped[str] = mapped_column(String(40), nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    updated_by: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)


# ---- cash-out (fully built, closed by default) ------------------------------------------------------------------------------------------------------------------------------

REDEMPTION_STATUSES = ("PENDING", "UNDER_REVIEW", "APPROVED", "PROCESSING", "PAID", "REJECTED", "CANCELLED", "FAILED")


class CoinPayoutAccount(BaseModel):
    __tablename__ = "coin_payout_accounts"
    __table_args__ = (
        UniqueConstraint("user_id", "method", "account", name="uq_coin_payout_accounts_once"),
        Index("ix_coin_payout_accounts_account", "method", "account"),
    )

    user_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    method: Mapped[str] = mapped_column(String(30), nullable=False)
    account: Mapped[str] = mapped_column(String(80), nullable=False)
    holder_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    verified_by: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class CoinExchangeRate(BaseModel):
    """UZS paid out for one VC (cash-out only; VC is never worth anything inside the platform except through the shop prices)."""

    __tablename__ = "coin_exchange_rates"
    __table_args__ = (CheckConstraint("uzs_per_vc > 0", name="ck_coin_exchange_rates_value"), Index("ix_coin_exchange_rates_from", "effective_from"))

    uzs_per_vc: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    effective_from: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=text("now()"))
    note: Mapped[str | None] = mapped_column(String(300), nullable=True)
    created_by: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)


class CoinRedemptionRequest(BaseModel):
    __tablename__ = "coin_redemption_requests"
    __table_args__ = (
        UniqueConstraint("idempotency_key", name="uq_coin_redemption_requests_idem"),
        CheckConstraint(
            "status IN ('PENDING','UNDER_REVIEW','APPROVED','PROCESSING','PAID','REJECTED','CANCELLED','FAILED')", name="ck_coin_redemption_requests_status"
        ),
        CheckConstraint("vc_gross > 0 AND vc_fee >= 0 AND vc_net > 0 AND vc_gross = vc_fee + vc_net", name="ck_coin_redemption_requests_vc"),
        CheckConstraint("uzs_net >= 0", name="ck_coin_redemption_requests_uzs"),
        Index("ix_coin_redemption_requests_user", "user_id", "created_at"),
        Index("ix_coin_redemption_requests_status", "status", "created_at"),
    )

    user_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    status: Mapped[str] = mapped_column(String(12), nullable=False, default="PENDING", server_default="PENDING")
    vc_gross: Mapped[int] = mapped_column(BigInteger, nullable=False)
    vc_fee: Mapped[int] = mapped_column(BigInteger, nullable=False)
    vc_net: Mapped[int] = mapped_column(BigInteger, nullable=False)
    rate_uzs_per_vc: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    uzs_net: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    payout_method: Mapped[str] = mapped_column(String(30), nullable=False)
    payout_account_id: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("coin_payout_accounts.id", ondelete="SET NULL"), nullable=True)
    payout_account_masked: Mapped[str | None] = mapped_column(String(40), nullable=True)
    settings_snapshot: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    status_reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    reviewed_by: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    idempotency_key: Mapped[str] = mapped_column(String(120), nullable=False)
    reserve_tx_id: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("coin_ledger_transactions.id", ondelete="RESTRICT"), nullable=True)
    release_tx_id: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("coin_ledger_transactions.id", ondelete="RESTRICT"), nullable=True)
    paid_tx_id: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("coin_ledger_transactions.id", ondelete="RESTRICT"), nullable=True)
    payout_reference: Mapped[str | None] = mapped_column(String(255), nullable=True)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class CoinRedemptionItem(BaseModel):
    """How many VC of each origin a request holds (EARNED / PURCHASED / PROMO) - the origin is never lost."""

    __tablename__ = "coin_redemption_items"
    __table_args__ = (
        UniqueConstraint("request_id", "category", name="uq_coin_redemption_items_once"),
        CheckConstraint("category IN ('EARNED','PURCHASED','PROMO')", name="ck_coin_redemption_items_category"),
        CheckConstraint("vc_amount > 0", name="ck_coin_redemption_items_amount"),
    )

    request_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("coin_redemption_requests.id", ondelete="RESTRICT"), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(10), nullable=False)
    vc_amount: Mapped[int] = mapped_column(BigInteger, nullable=False)


class CoinRedemptionPayout(BaseModel):
    """One payout attempt. At most one attempt per request can be INITIATED or CONFIRMED (partial unique index) - no duplicate payout."""

    __tablename__ = "coin_redemption_payouts"
    __table_args__ = (
        CheckConstraint("status IN ('INITIATED','CONFIRMED','FAILED')", name="ck_coin_redemption_payouts_status"),
        Index("uq_coin_redemption_payouts_open", "request_id", unique=True, postgresql_where=text("status IN ('INITIATED','CONFIRMED')")),
        Index("uq_coin_redemption_payouts_ref", "provider", "provider_reference", unique=True, postgresql_where=text("provider_reference IS NOT NULL")),
    )

    request_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("coin_redemption_requests.id", ondelete="RESTRICT"), nullable=False, index=True)
    attempt_no: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    provider: Mapped[str] = mapped_column(String(30), nullable=False)
    provider_reference: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(String(10), nullable=False)
    amount_uzs: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    detail: Mapped[str | None] = mapped_column(String(300), nullable=True)
    initiated_by: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)


# ---- settings, permissions, audit, reconciliation, risk ---------------------------------------------------------------------------------------------------------------------


class CoinFeatureSetting(BaseModel):
    __tablename__ = "coin_feature_settings"
    __table_args__ = (UniqueConstraint("key", name="uq_coin_feature_settings_key"),)

    key: Mapped[str] = mapped_column(String(60), nullable=False)
    value: Mapped[dict | list | str | int | bool | None] = mapped_column(JSONB, nullable=True)
    updated_by: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)


class CoinAdminPermission(BaseModel):
    """High-risk economy permissions (ECONOMY_CASHOUT_ACTIVATE, ECONOMY_CASHOUT_REVIEW, ECONOMY_WALLET_ADJUST, ECONOMY_KYC_VERIFY). A role alone never carries them."""

    __tablename__ = "coin_admin_permissions"
    __table_args__ = (UniqueConstraint("user_id", "permission", name="uq_coin_admin_permissions_once"),)

    user_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    permission: Mapped[str] = mapped_column(String(40), nullable=False)
    granted_by: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)


class CoinAuditLog(BaseModel):
    __tablename__ = "coin_audit_logs"
    __table_args__ = (Index("ix_coin_audit_logs_entity", "entity", "entity_id"), Index("ix_coin_audit_logs_created", "created_at"))

    actor_id: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    action: Mapped[str] = mapped_column(String(60), nullable=False)
    entity: Mapped[str] = mapped_column(String(40), nullable=False)
    entity_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    target_user_id: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    before: Mapped[dict | list | None] = mapped_column(JSONB, nullable=True)
    after: Mapped[dict | list | None] = mapped_column(JSONB, nullable=True)
    reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)


class CoinReconciliationRun(BaseModel):
    __tablename__ = "coin_reconciliation_runs"

    status: Mapped[str] = mapped_column(String(10), nullable=False)
    accounts_checked: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    transactions_checked: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    mismatches: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    triggered_by: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)


class CoinRiskFlag(BaseModel):
    __tablename__ = "coin_risk_flags"
    __table_args__ = (
        CheckConstraint("status IN ('OPEN','DISMISSED','CONFIRMED')", name="ck_coin_risk_flags_status"),
        Index("ix_coin_risk_flags_status", "status", "created_at"),
        Index("uq_coin_risk_flags_open", "user_id", "kind", unique=True, postgresql_where=text("status = 'OPEN'")),
    )

    user_id: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    kind: Mapped[str] = mapped_column(String(40), nullable=False)
    severity: Mapped[str] = mapped_column(String(8), nullable=False, default="MEDIUM", server_default="MEDIUM")
    detail: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    status: Mapped[str] = mapped_column(String(10), nullable=False, default="OPEN", server_default="OPEN")
    resolved_by: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    resolved_note: Mapped[str | None] = mapped_column(String(300), nullable=True)
