"""VIZU Wallet economy: activity trackers, VC course payment flag, the official reward rules and the profile background / frame shop catalogue.

Additive: two new tables (`coin_activity_progress`, `coin_vc_offers`) and rows.
* Reward rules: the three example rules whose amounts differ from the owner's official table are corrected (lesson 10, 7-day streak 20, crossword 5; they are inactive and have paid nothing)
  and the missing official rules are added. EVERY official rule starts INACTIVE: nothing is paid until an administrator switches the rules on (Admin -> VIZU Economy -> Belohnungen).
* Shop: 7 profile backgrounds (30 VC) and 8 profile frames (10 VC), style tokens in `delivery_payload.style` (no images, no raw CSS), one per student, active.
* No wallet, balance or VC is created for anybody; no existing row of another module is touched.
Downgrade drops the two tables and removes the seeded catalogue items / rules that nobody has used (rules with reward events and products with orders or inventory stay).

Revision ID: d4b7f1a9c6e2
Revises: b5e1c8a2d7f3
Create Date: 2026-12-07
"""

import uuid

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "d4b7f1a9c6e2"
down_revision = "b5e1c8a2d7f3"
branch_labels = None
depends_on = None

# code, name, event_type, amount, min_score, daily_limit, priority
NEW_RULES = [
    ("daily_login", "Kundalik kirish", "daily_login", 2, None, 1, 0),
    ("dictionary_words", "Lug'at: har 10 ta so'z", "dictionary_words", 1, None, 20, 0),
    ("music_listening", "Musiqa: har 10 daqiqa", "music_listening", 5, None, 12, 0),
    ("movie_completed", "Film to'liq ko'rildi", "movie_completed", 20, 95, None, 0),
    ("modelltest_completed", "Modelltest yakunlandi", "modelltest_completed", 10, None, 5, 0),
    ("book_read", "Kitob o'qildi (10 bet)", "book_read", 4, 10, None, 0),
    ("checkers_match_completed", "Shashka reytingli o'yini", "checkers_match_completed", 3, None, 20, 0),
    ("battle_match_completed", "VIZU Battle reytingli o'yini", "battle_match_completed", 3, None, 20, 0),
    ("video_lesson_watched", "Video dars to'liq ko'rildi", "video_lesson_watched", 3, 90, None, 0),
    ("course_purchased", "Kurs xaridi", "course_purchased", 20, None, None, 0),
    ("mock_purchased", "Mock Test xaridi", "mock_purchased", 20, None, None, 0),
]
CORRECTED = {"lesson_completed": 10, "streak_7": 20, "crossword_room_completed": 5}

BACKGROUNDS = [  # code, name, kind, colors, angle, tone
    ("bg_navy", "Navy", "solid", ["#0b1f4d"], 135, "dark"),
    ("bg_royal_blue", "Royal blue", "gradient", ["#1d4ed8", "#1e3a8a"], 135, "dark"),
    ("bg_gold_gradient", "Gold gradient", "gradient", ["#f5d776", "#c8962d", "#8a6516"], 135, "light"),
    ("bg_emerald", "Emerald", "gradient", ["#065f46", "#10b981"], 135, "dark"),
    ("bg_burgundy", "Burgundy", "gradient", ["#5b0f2a", "#9f1d4a"], 135, "dark"),
    ("bg_dark_premium", "Dark premium", "gradient", ["#0a0a0a", "#1f1f2e", "#3b2f63"], 160, "dark"),
    ("bg_light_minimal", "Light minimal", "gradient", ["#f8fafc", "#e2e8f0"], 135, "light"),
]
FRAMES = [  # code, name, colors, width, glow
    ("frame_gold", "Gold", ["#fde68a", "#d4a017", "#92620a"], 4, True),
    ("frame_silver", "Silver", ["#f1f5f9", "#94a3b8", "#64748b"], 4, False),
    ("frame_blue", "Blue", ["#60a5fa", "#2563eb"], 4, False),
    ("frame_premium_navy", "Premium navy", ["#1e3a8a", "#0b1f4d"], 5, True),
    ("frame_geometric", "Geometric", ["#22d3ee", "#6366f1", "#ec4899"], 4, False),
    ("frame_academic", "Academic", ["#7c2d12", "#d4a017"], 4, False),
    ("frame_achievement", "Achievement", ["#fbbf24", "#f97316", "#dc2626"], 4, True),
    ("frame_seasonal", "Seasonal", ["#34d399", "#22d3ee", "#a78bfa"], 4, False),
]


def _uuid(kind: str, code: str) -> uuid.UUID:
    return uuid.uuid5(uuid.NAMESPACE_URL, f"vizu-wallet-{kind}:{code}")


def upgrade() -> None:
    op.create_table(
        "coin_activity_progress",
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("kind", sa.String(length=24), nullable=False),
        sa.Column("item_key", sa.String(length=100), nullable=False),
        sa.Column("value", sa.BigInteger(), server_default="0", nullable=False),
        sa.Column("units_paid", sa.Integer(), server_default="0", nullable=False),
        sa.Column("last_position", sa.Integer(), nullable=True),
        sa.Column("last_report_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("data", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("value >= 0 AND units_paid >= 0", name="ck_coin_activity_progress_values"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "kind", "item_key", name="uq_coin_activity_progress_item"),
    )
    op.create_index(op.f("ix_coin_activity_progress_user_id"), "coin_activity_progress", ["user_id"], unique=False)
    op.create_table(
        "coin_vc_offers",
        sa.Column("offer_code", sa.String(length=40), nullable=False),
        sa.Column("enabled", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("updated_by", sa.UUID(), nullable=True),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("offer_code", name="uq_coin_vc_offers_code"),
    )

    bind = op.get_bind()
    for code, amount in CORRECTED.items():  # inactive example rules that never paid anything
        bind.execute(sa.text("UPDATE coin_reward_rules SET amount = :a WHERE code = :c AND is_active = false"), {"a": amount, "c": code})

    rules = sa.table(
        "coin_reward_rules", sa.column("id", postgresql.UUID(as_uuid=True)), sa.column("code", sa.String), sa.column("name", sa.String), sa.column("event_type", sa.String),
        sa.column("amount", sa.BigInteger), sa.column("min_score", sa.Integer), sa.column("daily_limit", sa.Integer), sa.column("repeatable", sa.Boolean),
        sa.column("priority", sa.Integer), sa.column("is_active", sa.Boolean),
    )
    op.bulk_insert(rules, [
        {"id": _uuid("rule", r[0]), "code": r[0], "name": r[1], "event_type": r[2], "amount": r[3], "min_score": r[4], "daily_limit": r[5], "repeatable": True, "priority": r[6],
         "is_active": False}
        for r in NEW_RULES
    ])

    products = sa.table(
        "coin_shop_products", sa.column("id", postgresql.UUID(as_uuid=True)), sa.column("code", sa.String), sa.column("name", sa.String), sa.column("description", sa.String),
        sa.column("category", sa.String), sa.column("price_vc", sa.BigInteger), sa.column("per_user_limit", sa.Integer), sa.column("is_active", sa.Boolean),
        sa.column("delivery_method", sa.String), sa.column("delivery_payload", postgresql.JSONB), sa.column("sort_order", sa.Integer),
    )
    rows = []
    for i, (code, name, kind, colors, angle, tone) in enumerate(BACKGROUNDS):
        rows.append({"id": _uuid("product", code), "code": code, "name": f"Profil foni: {name}", "description": "Profilingiz uchun fon dizayni.", "category": "BACKGROUND",
                     "price_vc": 30, "per_user_limit": 1, "is_active": True, "delivery_method": "INVENTORY",
                     "delivery_payload": {"style": {"kind": kind, "colors": colors, "angle": angle, "tone": tone}}, "sort_order": 100 + i})
    for i, (code, name, colors, width, glow) in enumerate(FRAMES):
        rows.append({"id": _uuid("product", code), "code": code, "name": f"Profil ramkasi: {name}", "description": "Profil rasmingiz uchun ramka.", "category": "FRAME",
                     "price_vc": 10, "per_user_limit": 1, "is_active": True, "delivery_method": "INVENTORY",
                     "delivery_payload": {"style": {"kind": "ring", "colors": colors, "width": width, "glow": glow}}, "sort_order": 200 + i})
    op.bulk_insert(products, rows)


def downgrade() -> None:
    bind = op.get_bind()
    bind.execute(sa.text("DELETE FROM coin_reward_rules WHERE code = ANY(:codes) AND NOT EXISTS (SELECT 1 FROM coin_reward_events e WHERE e.rule_id = coin_reward_rules.id)"),
                 {"codes": [r[0] for r in NEW_RULES]})
    bind.execute(sa.text(
        "DELETE FROM coin_shop_products p WHERE p.code = ANY(:codes) AND NOT EXISTS (SELECT 1 FROM coin_shop_orders o WHERE o.product_id = p.id) "
        "AND NOT EXISTS (SELECT 1 FROM coin_user_items i WHERE i.product_id = p.id)"), {"codes": [b[0] for b in BACKGROUNDS] + [f[0] for f in FRAMES]})
    op.drop_table("coin_vc_offers")
    op.drop_index(op.f("ix_coin_activity_progress_user_id"), table_name="coin_activity_progress")
    op.drop_table("coin_activity_progress")
