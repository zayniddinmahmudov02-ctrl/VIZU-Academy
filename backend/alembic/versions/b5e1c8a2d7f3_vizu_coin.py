"""VIZU Coin (VC): wallets, immutable double-entry ledger, reward rules, VC purchases, shop, cash-out (closed) - 22 new tables, 7 inactive example reward rules.

Additive only: no existing table, column or row is touched.
* Ledger: coin_ledger_accounts (cached balance, user accounts can never go negative), coin_ledger_transactions + coin_ledger_entries. Three triggers make the history immutable
  (UPDATE / DELETE on transactions, entries and coin_audit_logs raise) and a deferred constraint trigger refuses to commit a transaction whose debits and credits differ.
* Money tables carry the user id WITHOUT a foreign key on purpose (financial history outlives the user row; the immutable ledger cannot take ON DELETE actions).
* Seed: 7 reward rules from the owner's example values, all INACTIVE (nothing is paid until an admin switches a rule on). No wallet, balance, package, product or exchange rate is seeded;
  cash-out stays closed (feature flags default false in code, server master locks in core/config.py).
Downgrade drops all coin_* tables and the trigger functions (every wallet, balance and ledger row is lost): take a backup first; never run it on production automatically.

Revision ID: b5e1c8a2d7f3
Revises: a9d4e7c1b3f6
Create Date: 2026-12-07
"""

import uuid

import sqlalchemy as sa
from alembic import op
from sqlalchemy import Text
from sqlalchemy.dialects import postgresql

revision = "b5e1c8a2d7f3"
down_revision = "a9d4e7c1b3f6"
branch_labels = None
depends_on = None

# code, name, event_type, amount, min_score, daily, weekly, monthly, max_total, repeatable, priority
RULES = [
    ("lesson_completed", "Dars yakunlandi", "lesson_completed", 5, None, 10, None, None, None, True, 0),
    ("test_score_90", "Test natijasi 90% va yuqori", "test_completed", 10, 90, 5, None, None, None, True, 10),
    ("crossword_room_completed", "Krossvord xonasi yakunlandi", "crossword_room_completed", 8, None, 10, None, None, None, True, 0),
    ("battle_victory", "VIZU Battle g'alabasi", "battle_victory", 10, None, 5, None, None, None, True, 0),
    ("streak_7", "7 kunlik seriya", "streak_7", 25, None, None, None, None, None, True, 0),
    ("course_completed", "Kurs yakunlandi", "course_completed", 100, None, None, None, None, None, True, 0),
    ("medal_earned", "Medal olindi", "medal_earned", 50, None, None, None, None, None, True, 0),
]

TRIGGER_STATEMENTS = [
    """CREATE FUNCTION coin_immutable() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'VIZU Coin: % rows are immutable (write a reversal transaction instead)', TG_TABLE_NAME USING ERRCODE = 'integrity_constraint_violation';
END;
$$ LANGUAGE plpgsql""",
    "CREATE TRIGGER trg_coin_ledger_transactions_immutable BEFORE UPDATE OR DELETE ON coin_ledger_transactions FOR EACH ROW EXECUTE FUNCTION coin_immutable()",
    "CREATE TRIGGER trg_coin_ledger_entries_immutable BEFORE UPDATE OR DELETE ON coin_ledger_entries FOR EACH ROW EXECUTE FUNCTION coin_immutable()",
    "CREATE TRIGGER trg_coin_audit_logs_immutable BEFORE UPDATE OR DELETE ON coin_audit_logs FOR EACH ROW EXECUTE FUNCTION coin_immutable()",
    """CREATE FUNCTION coin_check_balanced() RETURNS trigger AS $$
DECLARE d bigint; c bigint; total bigint;
BEGIN
    SELECT COALESCE(SUM(amount) FILTER (WHERE direction = 'D'), 0), COALESCE(SUM(amount) FILTER (WHERE direction = 'C'), 0)
      INTO d, c FROM coin_ledger_entries WHERE transaction_id = NEW.transaction_id;
    SELECT amount INTO total FROM coin_ledger_transactions WHERE id = NEW.transaction_id;
    IF d <> c OR d <> total THEN
        RAISE EXCEPTION 'VIZU Coin: transaction % is not balanced (debit %, credit %, amount %)', NEW.transaction_id, d, c, total USING ERRCODE = 'integrity_constraint_violation';
    END IF;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql""",
    "CREATE CONSTRAINT TRIGGER trg_coin_ledger_entries_balanced AFTER INSERT ON coin_ledger_entries DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION coin_check_balanced()",
]


def _seed() -> None:
    rules = sa.table(
        "coin_reward_rules", sa.column("id", postgresql.UUID(as_uuid=True)), sa.column("code", sa.String), sa.column("name", sa.String), sa.column("event_type", sa.String),
        sa.column("amount", sa.BigInteger), sa.column("min_score", sa.Integer), sa.column("daily_limit", sa.Integer), sa.column("weekly_limit", sa.Integer),
        sa.column("monthly_limit", sa.Integer), sa.column("max_total", sa.BigInteger), sa.column("repeatable", sa.Boolean), sa.column("priority", sa.Integer),
        sa.column("is_active", sa.Boolean),
    )
    op.bulk_insert(rules, [
        {"id": uuid.uuid5(uuid.NAMESPACE_URL, f"vizu-coin-rule:{r[0]}"), "code": r[0], "name": r[1], "event_type": r[2], "amount": r[3], "min_score": r[4],
         "daily_limit": r[5], "weekly_limit": r[6], "monthly_limit": r[7], "max_total": r[8], "repeatable": r[9], "priority": r[10], "is_active": False}
        for r in RULES
    ])


def upgrade() -> None:
    op.create_table('coin_admin_permissions',
    sa.Column('user_id', sa.UUID(), nullable=False),
    sa.Column('permission', sa.String(length=40), nullable=False),
    sa.Column('granted_by', sa.UUID(), nullable=True),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('user_id', 'permission', name='uq_coin_admin_permissions_once')
    )
    op.create_index(op.f('ix_coin_admin_permissions_user_id'), 'coin_admin_permissions', ['user_id'], unique=False)
    op.create_table('coin_audit_logs',
    sa.Column('actor_id', sa.UUID(), nullable=True),
    sa.Column('action', sa.String(length=60), nullable=False),
    sa.Column('entity', sa.String(length=40), nullable=False),
    sa.Column('entity_id', sa.String(length=80), nullable=True),
    sa.Column('target_user_id', sa.UUID(), nullable=True),
    sa.Column('before', postgresql.JSONB(astext_type=Text()), nullable=True),
    sa.Column('after', postgresql.JSONB(astext_type=Text()), nullable=True),
    sa.Column('reason', sa.String(length=500), nullable=True),
    sa.Column('ip_address', sa.String(length=64), nullable=True),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_coin_audit_logs_created', 'coin_audit_logs', ['created_at'], unique=False)
    op.create_index('ix_coin_audit_logs_entity', 'coin_audit_logs', ['entity', 'entity_id'], unique=False)
    op.create_table('coin_exchange_rates',
    sa.Column('uzs_per_vc', sa.Numeric(precision=14, scale=4), nullable=False),
    sa.Column('effective_from', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('note', sa.String(length=300), nullable=True),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('uzs_per_vc > 0', name='ck_coin_exchange_rates_value'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_coin_exchange_rates_from', 'coin_exchange_rates', ['effective_from'], unique=False)
    op.create_table('coin_feature_settings',
    sa.Column('key', sa.String(length=60), nullable=False),
    sa.Column('value', postgresql.JSONB(astext_type=Text()), nullable=True),
    sa.Column('updated_by', sa.UUID(), nullable=True),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('key', name='uq_coin_feature_settings_key')
    )
    op.create_table('coin_ledger_accounts',
    sa.Column('kind', sa.String(length=6), nullable=False),
    sa.Column('code', sa.String(length=20), nullable=False),
    sa.Column('user_id', sa.UUID(), nullable=True),
    sa.Column('balance', sa.BigInteger(), server_default='0', nullable=False),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("(kind = 'USER') = (user_id IS NOT NULL)", name='ck_coin_ledger_accounts_owner'),
    sa.CheckConstraint("kind = 'SYSTEM' OR balance >= 0", name='ck_coin_ledger_accounts_no_negative'),
    sa.CheckConstraint("kind IN ('USER','SYSTEM')", name='ck_coin_ledger_accounts_kind'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('uq_coin_ledger_accounts_system_code', 'coin_ledger_accounts', ['code'], unique=True, postgresql_where=sa.text('user_id IS NULL'))
    op.create_index('uq_coin_ledger_accounts_user_code', 'coin_ledger_accounts', ['user_id', 'code'], unique=True, postgresql_where=sa.text('user_id IS NOT NULL'))
    op.create_table('coin_ledger_transactions',
    sa.Column('reference', sa.String(length=40), nullable=False),
    sa.Column('type', sa.String(length=24), nullable=False),
    sa.Column('user_id', sa.UUID(), nullable=True),
    sa.Column('amount', sa.BigInteger(), nullable=False),
    sa.Column('currency', sa.String(length=3), server_default='VC', nullable=False),
    sa.Column('source_category', sa.String(length=10), nullable=True),
    sa.Column('related_type', sa.String(length=30), nullable=True),
    sa.Column('related_id', sa.String(length=80), nullable=True),
    sa.Column('idempotency_key', sa.String(length=160), nullable=False),
    sa.Column('status', sa.String(length=10), server_default='COMPLETED', nullable=False),
    sa.Column('description_key', sa.String(length=40), nullable=True),
    sa.Column('description', sa.String(length=300), nullable=True),
    sa.Column('reversal_of', sa.UUID(), nullable=True),
    sa.Column('meta', postgresql.JSONB(astext_type=Text()), nullable=True),
    sa.Column('completed_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("status = 'COMPLETED'", name='ck_coin_ledger_transactions_status'),
    sa.CheckConstraint('amount > 0', name='ck_coin_ledger_transactions_amount'),
    sa.ForeignKeyConstraint(['reversal_of'], ['coin_ledger_transactions.id'], ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('idempotency_key', name='uq_coin_ledger_transactions_idem'),
    sa.UniqueConstraint('reference', name='uq_coin_ledger_transactions_reference')
    )
    op.create_index('ix_coin_ledger_transactions_related', 'coin_ledger_transactions', ['related_type', 'related_id'], unique=False)
    op.create_index('ix_coin_ledger_transactions_type', 'coin_ledger_transactions', ['type', 'created_at'], unique=False)
    op.create_index('ix_coin_ledger_transactions_user', 'coin_ledger_transactions', ['user_id', 'created_at'], unique=False)
    op.create_index('uq_coin_ledger_transactions_reversal_of', 'coin_ledger_transactions', ['reversal_of'], unique=True, postgresql_where=sa.text('reversal_of IS NOT NULL'))
    op.create_table('coin_packages',
    sa.Column('code', sa.String(length=40), nullable=False),
    sa.Column('name', sa.String(length=120), nullable=False),
    sa.Column('description', sa.String(length=500), nullable=True),
    sa.Column('vc_amount', sa.BigInteger(), nullable=False),
    sa.Column('bonus_vc', sa.BigInteger(), server_default='0', nullable=False),
    sa.Column('price_uzs', sa.BigInteger(), nullable=False),
    sa.Column('image_url', sa.String(length=300), nullable=True),
    sa.Column('sort_order', sa.Integer(), server_default='0', nullable=False),
    sa.Column('is_active', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('per_user_limit', sa.Integer(), nullable=True),
    sa.Column('starts_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('ends_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('promo_label', sa.String(length=40), nullable=True),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('per_user_limit IS NULL OR per_user_limit >= 1', name='ck_coin_packages_limit'),
    sa.CheckConstraint('vc_amount > 0 AND bonus_vc >= 0 AND price_uzs > 0', name='ck_coin_packages_values'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('code', name='uq_coin_packages_code')
    )
    op.create_table('coin_payout_accounts',
    sa.Column('user_id', sa.UUID(), nullable=False),
    sa.Column('method', sa.String(length=30), nullable=False),
    sa.Column('account', sa.String(length=80), nullable=False),
    sa.Column('holder_name', sa.String(length=120), nullable=True),
    sa.Column('verified', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('verified_by', sa.UUID(), nullable=True),
    sa.Column('verified_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('user_id', 'method', 'account', name='uq_coin_payout_accounts_once')
    )
    op.create_index('ix_coin_payout_accounts_account', 'coin_payout_accounts', ['method', 'account'], unique=False)
    op.create_index(op.f('ix_coin_payout_accounts_user_id'), 'coin_payout_accounts', ['user_id'], unique=False)
    op.create_table('coin_reconciliation_runs',
    sa.Column('status', sa.String(length=10), nullable=False),
    sa.Column('accounts_checked', sa.Integer(), server_default='0', nullable=False),
    sa.Column('transactions_checked', sa.Integer(), server_default='0', nullable=False),
    sa.Column('mismatches', postgresql.JSONB(astext_type=Text()), nullable=True),
    sa.Column('triggered_by', sa.UUID(), nullable=True),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('coin_reward_rules',
    sa.Column('code', sa.String(length=60), nullable=False),
    sa.Column('name', sa.String(length=160), nullable=False),
    sa.Column('description', sa.String(length=500), nullable=True),
    sa.Column('event_type', sa.String(length=40), nullable=False),
    sa.Column('amount', sa.BigInteger(), nullable=False),
    sa.Column('level', sa.String(length=4), nullable=True),
    sa.Column('min_score', sa.Integer(), nullable=True),
    sa.Column('required_activity', postgresql.JSONB(astext_type=Text()), nullable=True),
    sa.Column('daily_limit', sa.Integer(), nullable=True),
    sa.Column('weekly_limit', sa.Integer(), nullable=True),
    sa.Column('monthly_limit', sa.Integer(), nullable=True),
    sa.Column('max_total', sa.BigInteger(), nullable=True),
    sa.Column('repeatable', sa.Boolean(), server_default='true', nullable=False),
    sa.Column('starts_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('ends_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('is_active', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('priority', sa.Integer(), server_default='0', nullable=False),
    sa.Column('campaign', sa.String(length=60), nullable=True),
    sa.Column('updated_by', sa.UUID(), nullable=True),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('amount > 0', name='ck_coin_reward_rules_amount'),
    sa.CheckConstraint('daily_limit IS NULL OR daily_limit >= 1', name='ck_coin_reward_rules_daily'),
    sa.CheckConstraint('max_total IS NULL OR max_total >= 1', name='ck_coin_reward_rules_max_total'),
    sa.CheckConstraint('min_score IS NULL OR (min_score >= 0 AND min_score <= 100)', name='ck_coin_reward_rules_score'),
    sa.CheckConstraint('monthly_limit IS NULL OR monthly_limit >= 1', name='ck_coin_reward_rules_monthly'),
    sa.CheckConstraint('weekly_limit IS NULL OR weekly_limit >= 1', name='ck_coin_reward_rules_weekly'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('code', name='uq_coin_reward_rules_code')
    )
    op.create_index('ix_coin_reward_rules_event', 'coin_reward_rules', ['event_type', 'is_active'], unique=False)
    op.create_table('coin_risk_flags',
    sa.Column('user_id', sa.UUID(), nullable=True),
    sa.Column('kind', sa.String(length=40), nullable=False),
    sa.Column('severity', sa.String(length=8), server_default='MEDIUM', nullable=False),
    sa.Column('detail', postgresql.JSONB(astext_type=Text()), nullable=True),
    sa.Column('status', sa.String(length=10), server_default='OPEN', nullable=False),
    sa.Column('resolved_by', sa.UUID(), nullable=True),
    sa.Column('resolved_note', sa.String(length=300), nullable=True),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("status IN ('OPEN','DISMISSED','CONFIRMED')", name='ck_coin_risk_flags_status'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_coin_risk_flags_status', 'coin_risk_flags', ['status', 'created_at'], unique=False)
    op.create_index('uq_coin_risk_flags_open', 'coin_risk_flags', ['user_id', 'kind'], unique=True, postgresql_where=sa.text("status = 'OPEN'"))
    op.create_table('coin_shop_products',
    sa.Column('code', sa.String(length=60), nullable=False),
    sa.Column('name', sa.String(length=120), nullable=False),
    sa.Column('description', sa.String(length=500), nullable=True),
    sa.Column('image_url', sa.String(length=300), nullable=True),
    sa.Column('category', sa.String(length=20), nullable=False),
    sa.Column('price_vc', sa.BigInteger(), nullable=False),
    sa.Column('stock', sa.Integer(), nullable=True),
    sa.Column('per_user_limit', sa.Integer(), nullable=True),
    sa.Column('is_active', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('starts_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('ends_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('delivery_method', sa.String(length=10), server_default='INVENTORY', nullable=False),
    sa.Column('delivery_payload', postgresql.JSONB(astext_type=Text()), nullable=True),
    sa.Column('sort_order', sa.Integer(), server_default='0', nullable=False),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("delivery_method IN ('INVENTORY','MANUAL')", name='ck_coin_shop_products_delivery'),
    sa.CheckConstraint('per_user_limit IS NULL OR per_user_limit >= 1', name='ck_coin_shop_products_limit'),
    sa.CheckConstraint('price_vc > 0', name='ck_coin_shop_products_price'),
    sa.CheckConstraint('stock IS NULL OR stock >= 0', name='ck_coin_shop_products_stock'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('code', name='uq_coin_shop_products_code')
    )
    op.create_index('ix_coin_shop_products_category', 'coin_shop_products', ['category', 'is_active'], unique=False)
    op.create_table('coin_wallets',
    sa.Column('user_id', sa.UUID(), nullable=False),
    sa.Column('status', sa.String(length=12), server_default='ACTIVE', nullable=False),
    sa.Column('status_reason', sa.String(length=500), nullable=True),
    sa.Column('status_changed_by', sa.UUID(), nullable=True),
    sa.Column('status_changed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('kyc_status', sa.String(length=10), server_default='NONE', nullable=False),
    sa.Column('kyc_verified_by', sa.UUID(), nullable=True),
    sa.Column('kyc_verified_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("kyc_status IN ('NONE','PENDING','VERIFIED','REJECTED')", name='ck_coin_wallets_kyc'),
    sa.CheckConstraint("status IN ('ACTIVE','RESTRICTED','FROZEN','CLOSED')", name='ck_coin_wallets_status'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('user_id', name='uq_coin_wallets_user')
    )
    op.create_index('ix_coin_wallets_status', 'coin_wallets', ['status'], unique=False)
    op.create_table('coin_ledger_entries',
    sa.Column('transaction_id', sa.UUID(), nullable=False),
    sa.Column('account_id', sa.UUID(), nullable=False),
    sa.Column('direction', sa.String(length=1), nullable=False),
    sa.Column('amount', sa.BigInteger(), nullable=False),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("direction IN ('D','C')", name='ck_coin_ledger_entries_direction'),
    sa.CheckConstraint('amount > 0', name='ck_coin_ledger_entries_amount'),
    sa.ForeignKeyConstraint(['account_id'], ['coin_ledger_accounts.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['transaction_id'], ['coin_ledger_transactions.id'], ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_coin_ledger_entries_account', 'coin_ledger_entries', ['account_id', 'created_at'], unique=False)
    op.create_index('ix_coin_ledger_entries_tx', 'coin_ledger_entries', ['transaction_id'], unique=False)
    op.create_table('coin_purchase_orders',
    sa.Column('user_id', sa.UUID(), nullable=False),
    sa.Column('package_id', sa.UUID(), nullable=True),
    sa.Column('package_name', sa.String(length=120), nullable=False),
    sa.Column('vc_amount', sa.BigInteger(), nullable=False),
    sa.Column('bonus_vc', sa.BigInteger(), server_default='0', nullable=False),
    sa.Column('price_uzs', sa.BigInteger(), nullable=False),
    sa.Column('currency', sa.String(length=3), server_default='UZS', nullable=False),
    sa.Column('gateway', sa.String(length=30), server_default='manual', nullable=False),
    sa.Column('gateway_reference', sa.String(length=255), nullable=True),
    sa.Column('payer_note', sa.String(length=300), nullable=True),
    sa.Column('status', sa.String(length=16), server_default='PENDING', nullable=False),
    sa.Column('status_reason', sa.String(length=300), nullable=True),
    sa.Column('reviewed_by', sa.UUID(), nullable=True),
    sa.Column('paid_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('credit_tx_id', sa.UUID(), nullable=True),
    sa.Column('refund_tx_id', sa.UUID(), nullable=True),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("status IN ('PENDING','AWAITING_REVIEW','PAID','FAILED','CANCELLED','REFUNDED')", name='ck_coin_purchase_orders_status'),
    sa.CheckConstraint('vc_amount > 0 AND bonus_vc >= 0 AND price_uzs > 0', name='ck_coin_purchase_orders_values'),
    sa.ForeignKeyConstraint(['credit_tx_id'], ['coin_ledger_transactions.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['package_id'], ['coin_packages.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['refund_tx_id'], ['coin_ledger_transactions.id'], ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('credit_tx_id', name='uq_coin_purchase_orders_credit_tx')
    )
    op.create_index('ix_coin_purchase_orders_status', 'coin_purchase_orders', ['status', 'created_at'], unique=False)
    op.create_index('ix_coin_purchase_orders_user', 'coin_purchase_orders', ['user_id', 'created_at'], unique=False)
    op.create_index('uq_coin_purchase_orders_gateway_ref', 'coin_purchase_orders', ['gateway', 'gateway_reference'], unique=True, postgresql_where=sa.text('gateway_reference IS NOT NULL'))
    op.create_table('coin_redemption_requests',
    sa.Column('user_id', sa.UUID(), nullable=False),
    sa.Column('status', sa.String(length=12), server_default='PENDING', nullable=False),
    sa.Column('vc_gross', sa.BigInteger(), nullable=False),
    sa.Column('vc_fee', sa.BigInteger(), nullable=False),
    sa.Column('vc_net', sa.BigInteger(), nullable=False),
    sa.Column('rate_uzs_per_vc', sa.Numeric(precision=14, scale=4), nullable=False),
    sa.Column('uzs_net', sa.Numeric(precision=18, scale=2), nullable=False),
    sa.Column('payout_method', sa.String(length=30), nullable=False),
    sa.Column('payout_account_id', sa.UUID(), nullable=True),
    sa.Column('payout_account_masked', sa.String(length=40), nullable=True),
    sa.Column('settings_snapshot', postgresql.JSONB(astext_type=Text()), nullable=True),
    sa.Column('status_reason', sa.String(length=500), nullable=True),
    sa.Column('reviewed_by', sa.UUID(), nullable=True),
    sa.Column('reviewed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('idempotency_key', sa.String(length=120), nullable=False),
    sa.Column('reserve_tx_id', sa.UUID(), nullable=True),
    sa.Column('release_tx_id', sa.UUID(), nullable=True),
    sa.Column('paid_tx_id', sa.UUID(), nullable=True),
    sa.Column('payout_reference', sa.String(length=255), nullable=True),
    sa.Column('paid_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("status IN ('PENDING','UNDER_REVIEW','APPROVED','PROCESSING','PAID','REJECTED','CANCELLED','FAILED')", name='ck_coin_redemption_requests_status'),
    sa.CheckConstraint('uzs_net >= 0', name='ck_coin_redemption_requests_uzs'),
    sa.CheckConstraint('vc_gross > 0 AND vc_fee >= 0 AND vc_net > 0 AND vc_gross = vc_fee + vc_net', name='ck_coin_redemption_requests_vc'),
    sa.ForeignKeyConstraint(['paid_tx_id'], ['coin_ledger_transactions.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['payout_account_id'], ['coin_payout_accounts.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['release_tx_id'], ['coin_ledger_transactions.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['reserve_tx_id'], ['coin_ledger_transactions.id'], ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('idempotency_key', name='uq_coin_redemption_requests_idem')
    )
    op.create_index('ix_coin_redemption_requests_status', 'coin_redemption_requests', ['status', 'created_at'], unique=False)
    op.create_index('ix_coin_redemption_requests_user', 'coin_redemption_requests', ['user_id', 'created_at'], unique=False)
    op.create_table('coin_reward_events',
    sa.Column('user_id', sa.UUID(), nullable=False),
    sa.Column('rule_id', sa.UUID(), nullable=False),
    sa.Column('event_type', sa.String(length=40), nullable=False),
    sa.Column('event_ref', sa.String(length=120), nullable=False),
    sa.Column('amount', sa.BigInteger(), nullable=False),
    sa.Column('ledger_transaction_id', sa.UUID(), nullable=True),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('amount > 0', name='ck_coin_reward_events_amount'),
    sa.ForeignKeyConstraint(['ledger_transaction_id'], ['coin_ledger_transactions.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['rule_id'], ['coin_reward_rules.id'], ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('user_id', 'rule_id', 'event_ref', name='uq_coin_reward_events_once')
    )
    op.create_index('ix_coin_reward_events_user', 'coin_reward_events', ['user_id', 'created_at'], unique=False)
    op.create_index('ix_coin_reward_events_user_rule', 'coin_reward_events', ['user_id', 'rule_id', 'created_at'], unique=False)
    op.create_table('coin_shop_orders',
    sa.Column('user_id', sa.UUID(), nullable=False),
    sa.Column('product_id', sa.UUID(), nullable=True),
    sa.Column('product_name', sa.String(length=120), nullable=False),
    sa.Column('quantity', sa.Integer(), server_default='1', nullable=False),
    sa.Column('price_vc', sa.BigInteger(), nullable=False),
    sa.Column('status', sa.String(length=22), nullable=False),
    sa.Column('idempotency_key', sa.String(length=120), nullable=False),
    sa.Column('spend_tx_id', sa.UUID(), nullable=True),
    sa.Column('refund_tx_id', sa.UUID(), nullable=True),
    sa.Column('failure_reason', sa.String(length=300), nullable=True),
    sa.Column('delivered_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("status IN ('COMPLETED','AWAITING_FULFILLMENT','FAILED','REFUNDED')", name='ck_coin_shop_orders_status'),
    sa.CheckConstraint('price_vc > 0 AND quantity >= 1', name='ck_coin_shop_orders_values'),
    sa.ForeignKeyConstraint(['product_id'], ['coin_shop_products.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['refund_tx_id'], ['coin_ledger_transactions.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['spend_tx_id'], ['coin_ledger_transactions.id'], ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('idempotency_key', name='uq_coin_shop_orders_idem')
    )
    op.create_index('ix_coin_shop_orders_product', 'coin_shop_orders', ['product_id', 'status'], unique=False)
    op.create_index('ix_coin_shop_orders_user', 'coin_shop_orders', ['user_id', 'created_at'], unique=False)
    op.create_table('coin_user_items',
    sa.Column('user_id', sa.UUID(), nullable=False),
    sa.Column('product_id', sa.UUID(), nullable=False),
    sa.Column('quantity', sa.Integer(), server_default='1', nullable=False),
    sa.Column('equipped', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('quantity >= 0', name='ck_coin_user_items_quantity'),
    sa.ForeignKeyConstraint(['product_id'], ['coin_shop_products.id'], ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('user_id', 'product_id', name='uq_coin_user_items_user_product')
    )
    op.create_index(op.f('ix_coin_user_items_user_id'), 'coin_user_items', ['user_id'], unique=False)
    op.create_table('coin_payment_events',
    sa.Column('order_id', sa.UUID(), nullable=True),
    sa.Column('provider', sa.String(length=30), nullable=False),
    sa.Column('transaction_id', sa.String(length=255), nullable=False),
    sa.Column('event_status', sa.String(length=12), nullable=False),
    sa.Column('amount', sa.BigInteger(), nullable=False),
    sa.Column('currency', sa.String(length=10), nullable=False),
    sa.Column('result', sa.String(length=16), nullable=False),
    sa.Column('detail', sa.String(length=300), nullable=True),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['order_id'], ['coin_purchase_orders.id'], ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('provider', 'transaction_id', 'event_status', name='uq_coin_payment_events_once')
    )
    op.create_index('ix_coin_payment_events_order', 'coin_payment_events', ['order_id'], unique=False)
    op.create_table('coin_redemption_items',
    sa.Column('request_id', sa.UUID(), nullable=False),
    sa.Column('category', sa.String(length=10), nullable=False),
    sa.Column('vc_amount', sa.BigInteger(), nullable=False),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("category IN ('EARNED','PURCHASED','PROMO')", name='ck_coin_redemption_items_category'),
    sa.CheckConstraint('vc_amount > 0', name='ck_coin_redemption_items_amount'),
    sa.ForeignKeyConstraint(['request_id'], ['coin_redemption_requests.id'], ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('request_id', 'category', name='uq_coin_redemption_items_once')
    )
    op.create_index(op.f('ix_coin_redemption_items_request_id'), 'coin_redemption_items', ['request_id'], unique=False)
    op.create_table('coin_redemption_payouts',
    sa.Column('request_id', sa.UUID(), nullable=False),
    sa.Column('attempt_no', sa.Integer(), server_default='1', nullable=False),
    sa.Column('provider', sa.String(length=30), nullable=False),
    sa.Column('provider_reference', sa.String(length=255), nullable=True),
    sa.Column('status', sa.String(length=10), nullable=False),
    sa.Column('amount_uzs', sa.Numeric(precision=18, scale=2), nullable=False),
    sa.Column('detail', sa.String(length=300), nullable=True),
    sa.Column('initiated_by', sa.UUID(), nullable=True),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("status IN ('INITIATED','CONFIRMED','FAILED')", name='ck_coin_redemption_payouts_status'),
    sa.ForeignKeyConstraint(['request_id'], ['coin_redemption_requests.id'], ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_coin_redemption_payouts_request_id'), 'coin_redemption_payouts', ['request_id'], unique=False)
    op.create_index('uq_coin_redemption_payouts_open', 'coin_redemption_payouts', ['request_id'], unique=True, postgresql_where=sa.text("status IN ('INITIATED','CONFIRMED')"))
    op.create_index('uq_coin_redemption_payouts_ref', 'coin_redemption_payouts', ['provider', 'provider_reference'], unique=True, postgresql_where=sa.text('provider_reference IS NOT NULL'))
    # ### end Alembic commands ###
    for statement in TRIGGER_STATEMENTS:
        op.execute(statement)
    _seed()


def downgrade() -> None:
    op.drop_index('uq_coin_redemption_payouts_ref', table_name='coin_redemption_payouts', postgresql_where=sa.text('provider_reference IS NOT NULL'))
    op.drop_index('uq_coin_redemption_payouts_open', table_name='coin_redemption_payouts', postgresql_where=sa.text("status IN ('INITIATED','CONFIRMED')"))
    op.drop_index(op.f('ix_coin_redemption_payouts_request_id'), table_name='coin_redemption_payouts')
    op.drop_table('coin_redemption_payouts')
    op.drop_index(op.f('ix_coin_redemption_items_request_id'), table_name='coin_redemption_items')
    op.drop_table('coin_redemption_items')
    op.drop_index('ix_coin_payment_events_order', table_name='coin_payment_events')
    op.drop_table('coin_payment_events')
    op.drop_index(op.f('ix_coin_user_items_user_id'), table_name='coin_user_items')
    op.drop_table('coin_user_items')
    op.drop_index('ix_coin_shop_orders_user', table_name='coin_shop_orders')
    op.drop_index('ix_coin_shop_orders_product', table_name='coin_shop_orders')
    op.drop_table('coin_shop_orders')
    op.drop_index('ix_coin_reward_events_user_rule', table_name='coin_reward_events')
    op.drop_index('ix_coin_reward_events_user', table_name='coin_reward_events')
    op.drop_table('coin_reward_events')
    op.drop_index('ix_coin_redemption_requests_user', table_name='coin_redemption_requests')
    op.drop_index('ix_coin_redemption_requests_status', table_name='coin_redemption_requests')
    op.drop_table('coin_redemption_requests')
    op.drop_index('uq_coin_purchase_orders_gateway_ref', table_name='coin_purchase_orders', postgresql_where=sa.text('gateway_reference IS NOT NULL'))
    op.drop_index('ix_coin_purchase_orders_user', table_name='coin_purchase_orders')
    op.drop_index('ix_coin_purchase_orders_status', table_name='coin_purchase_orders')
    op.drop_table('coin_purchase_orders')
    op.drop_index('ix_coin_ledger_entries_tx', table_name='coin_ledger_entries')
    op.drop_index('ix_coin_ledger_entries_account', table_name='coin_ledger_entries')
    op.drop_table('coin_ledger_entries')
    op.drop_index('ix_coin_wallets_status', table_name='coin_wallets')
    op.drop_table('coin_wallets')
    op.drop_index('ix_coin_shop_products_category', table_name='coin_shop_products')
    op.drop_table('coin_shop_products')
    op.drop_index('uq_coin_risk_flags_open', table_name='coin_risk_flags', postgresql_where=sa.text("status = 'OPEN'"))
    op.drop_index('ix_coin_risk_flags_status', table_name='coin_risk_flags')
    op.drop_table('coin_risk_flags')
    op.drop_index('ix_coin_reward_rules_event', table_name='coin_reward_rules')
    op.drop_table('coin_reward_rules')
    op.drop_table('coin_reconciliation_runs')
    op.drop_index(op.f('ix_coin_payout_accounts_user_id'), table_name='coin_payout_accounts')
    op.drop_index('ix_coin_payout_accounts_account', table_name='coin_payout_accounts')
    op.drop_table('coin_payout_accounts')
    op.drop_table('coin_packages')
    op.drop_index('uq_coin_ledger_transactions_reversal_of', table_name='coin_ledger_transactions', postgresql_where=sa.text('reversal_of IS NOT NULL'))
    op.drop_index('ix_coin_ledger_transactions_user', table_name='coin_ledger_transactions')
    op.drop_index('ix_coin_ledger_transactions_type', table_name='coin_ledger_transactions')
    op.drop_index('ix_coin_ledger_transactions_related', table_name='coin_ledger_transactions')
    op.drop_table('coin_ledger_transactions')
    op.drop_index('uq_coin_ledger_accounts_user_code', table_name='coin_ledger_accounts', postgresql_where=sa.text('user_id IS NOT NULL'))
    op.drop_index('uq_coin_ledger_accounts_system_code', table_name='coin_ledger_accounts', postgresql_where=sa.text('user_id IS NULL'))
    op.drop_table('coin_ledger_accounts')
    op.drop_table('coin_feature_settings')
    op.drop_index('ix_coin_exchange_rates_from', table_name='coin_exchange_rates')
    op.drop_table('coin_exchange_rates')
    op.drop_index('ix_coin_audit_logs_entity', table_name='coin_audit_logs')
    op.drop_index('ix_coin_audit_logs_created', table_name='coin_audit_logs')
    op.drop_table('coin_audit_logs')
    op.drop_index(op.f('ix_coin_admin_permissions_user_id'), table_name='coin_admin_permissions')
    op.drop_table('coin_admin_permissions')
    # ### end Alembic commands ###
    op.execute("DROP FUNCTION IF EXISTS coin_check_balanced()")
    op.execute("DROP FUNCTION IF EXISTS coin_immutable()")
