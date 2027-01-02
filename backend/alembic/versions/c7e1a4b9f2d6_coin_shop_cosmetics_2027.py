"""VIZU Shop: 4 avatar frames, 4 profile background effects and 4 menu backgrounds (burgundy, green, grau, diamond).

Data only, no table or column changes. Upgrade adds 12 rows to `coin_shop_products` and switches OFF the 15 backgrounds / frames seeded by d4b7f1a9c6e2 (nothing is deleted: a student
who owns one keeps it). Downgrade removes the new rows that nobody ordered or owns (the others are switched off) and switches the old ones on again.

Revision ID: c7e1a4b9f2d6
Revises: f3a9c1d7e2b4
"""
import json
import uuid

import sqlalchemy as sa
from alembic import op

revision = "c7e1a4b9f2d6"
down_revision = "f3a9c1d7e2b4"
branch_labels = None
depends_on = None

OLD_CODES = [
    "bg_navy", "bg_royal_blue", "bg_gold_gradient", "bg_emerald", "bg_burgundy", "bg_dark_premium", "bg_light_minimal",
    "frame_gold", "frame_silver", "frame_blue", "frame_premium_navy", "frame_geometric", "frame_academic", "frame_achievement", "frame_seasonal",
]
COLOURS = [("burgundy", "Burgundy"), ("green", "Green"), ("grau", "Grau"), ("diamond", "Olmos")]


def _ring(colors, width=5, glow=True, effect=None):
    return {"kind": "ring", "colors": colors, "width": width, "glow": glow, **({"effect": effect} if effect else {})}


def _fill(colors, angle, effect=None):
    return {"kind": "gradient", "colors": colors, "angle": angle, "tone": "dark", **({"effect": effect} if effect else {})}


# code prefix, category, name, description, price (VC), sort order, styles by colour
GROUPS = [
    ("avatar", "FRAME", "Avatar Frame", "Profil rasmingiz uchun ramka.", 10, 10, {
        "burgundy": _ring(["#fb7185", "#9f1239", "#4c0519"]),
        "green": _ring(["#86efac", "#15803d", "#14532d"]),
        "grau": _ring(["#e5e7eb", "#6b7280", "#374151"], glow=False),
        "diamond": _ring(["#ecfeff", "#0891b2", "#a5f3fc"], width=6, effect="diamond"),
    }),
    ("fon", "BACKGROUND", "Fon", "Profilingiz uchun fon effekti.", 30, 20, {
        "burgundy": _fill(["#3f0a1f", "#7f1d3f", "#a3264f"], 135, "shine"),
        "green": _fill(["#052e1c", "#0f6b3f", "#15803d"], 135, "shine"),
        "grau": _fill(["#1f2937", "#4b5563", "#6b7280"], 135, "shine"),
        "diamond": _fill(["#0c4a6e", "#0369a1", "#4f46e5"], 135, "diamond"),
    }),
    ("menu", "MENU_BACKGROUND", "Menyu foni", "Menyu uchun fon.", 30, 30, {
        "burgundy": _fill(["#2a0713", "#5b0f2a", "#3a0a1b"], 180),
        "green": _fill(["#04210f", "#0b4a2b", "#062e1a"], 180),
        "grau": _fill(["#111827", "#374151", "#1f2937"], 180),
        "diamond": _fill(["#061a33", "#0b4a6f", "#1e1b4b"], 180, "diamond"),
    }),
]
NEW_CODES = [f"{prefix}_{key}" for prefix, *_ in GROUPS for key, _ in COLOURS]


def upgrade() -> None:
    for prefix, category, title, description, price, order, styles in GROUPS:
        for i, (key, colour) in enumerate(COLOURS):
            code = f"{prefix}_{key}"
            op.execute(sa.text(
                "INSERT INTO coin_shop_products (id, code, name, description, category, price_vc, per_user_limit, is_active, delivery_method, delivery_payload, sort_order) "
                "VALUES (CAST(:id AS uuid), :code, :name, :description, :category, :price_vc, 1, true, 'INVENTORY', CAST(:payload AS jsonb), :sort_order)").bindparams(
                    id=str(uuid.uuid5(uuid.NAMESPACE_URL, f"vizu-cosmetic-2027:{code}")), code=code, name=f"{title}: {colour}", description=description, category=category,
                    price_vc=price, payload=json.dumps({"style": styles[key]}), sort_order=order + i))
    for code in OLD_CODES:  # one statement per code: the offline --sql preview renders plain values
        op.execute(sa.text("UPDATE coin_shop_products SET is_active = false WHERE code = :code").bindparams(code=code))


def downgrade() -> None:
    bind = op.get_bind()
    bind.execute(sa.text(
        "DELETE FROM coin_shop_products p WHERE p.code = ANY(:codes) AND NOT EXISTS (SELECT 1 FROM coin_shop_orders o WHERE o.product_id = p.id) "
        "AND NOT EXISTS (SELECT 1 FROM coin_user_items i WHERE i.product_id = p.id)"), {"codes": NEW_CODES})
    bind.execute(sa.text("UPDATE coin_shop_products SET is_active = false WHERE code = ANY(:codes)"), {"codes": NEW_CODES})
    bind.execute(sa.text("UPDATE coin_shop_products SET is_active = true WHERE code = ANY(:codes)"), {"codes": OLD_CODES})
