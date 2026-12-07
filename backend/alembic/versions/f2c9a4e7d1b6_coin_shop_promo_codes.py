"""VIZU Coin Shop: discount promo codes for the video courses (10 / 20 / 30 / 40 / 50 %).

Additive: five rows in `coin_shop_products` (category PROMO), no table or column changes. Buying one with VC issues the student a personal, single-use code from the existing promo-code
system (`promo_codes`, category COURSES); at checkout the percentage is taken from the price that is already reduced (offer sale price), so it stacks on the existing discount.
Prices (owner): 10 % = 250 VC, 20 % = 500 VC, 30 % = 650 VC, 40 % = 800 VC, 50 % = 1000 VC.
Downgrade removes the five products when nobody has ordered them; products with orders stay (issued codes are never touched).

Revision ID: f2c9a4e7d1b6
Revises: e7c2a5d9b1f4
Create Date: 2026-12-07
"""

import json
import uuid

import sqlalchemy as sa
from alembic import op

revision = "f2c9a4e7d1b6"
down_revision = "e7c2a5d9b1f4"
branch_labels = None
depends_on = None

TIERS = [(10, 250), (20, 500), (30, 650), (40, 800), (50, 1000)]  # percent, price in VC


def _id(percent: int) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"vizu-coin-shop-product:promo_{percent}"))


def upgrade() -> None:
    for i, (percent, price) in enumerate(TIERS):
        op.execute(sa.text(
            "INSERT INTO coin_shop_products (id, code, name, description, category, price_vc, per_user_limit, is_active, delivery_method, delivery_payload, sort_order) "
            "VALUES (CAST(:id AS uuid), :code, :name, :description, 'PROMO', :price_vc, NULL, true, 'INVENTORY', CAST(:payload AS jsonb), :sort_order)").bindparams(
                id=_id(percent), code=f"promo_{percent}", name=f"Promo kod: video kurslarga −{percent}%",
                description=f"Video kurslar (A1–C1) uchun shaxsiy, bir martalik promo kod. Hozirgi chegirmali narxga yana {percent}% chegirma beradi.",
                price_vc=price, payload=json.dumps({"discount_percent": percent}), sort_order=300 + i))


def downgrade() -> None:
    op.get_bind().execute(sa.text("DELETE FROM coin_shop_products p WHERE p.code = ANY(:codes) AND NOT EXISTS (SELECT 1 FROM coin_shop_orders o WHERE o.product_id = p.id)"),
                          {"codes": [f"promo_{p}" for p, _ in TIERS]})
