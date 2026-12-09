"""VIZU Dialog reward: one ACTIVE VIZU Coin rule `dialog_completed` = 10 VC for a finished dialogue topic (owner, 2026-12-09: "har bir dialog uchun 10 vc to'lansin").

Additive: one row in `coin_reward_rules` (no schema change). The engine pays it once per student and topic (event reference `dialog:<topic id>`), so repeating a topic pays nothing more.
The rule is NOT part of the 14 official rules, so the "official rules on / off" switch of Admin -> VIZU Economy does not touch it; it is switched in Belohnungen like any other rule.
Nothing is paid for dialogues finished before this migration (no backfill). Downgrade removes the rule only when it has paid nothing.

Revision ID: d9a3f6b1c8e2
Revises: e7b3d1a94c25
Create Date: 2026-12-09
"""

import uuid

import sqlalchemy as sa
from alembic import op

revision = "d9a3f6b1c8e2"
down_revision = "e7b3d1a94c25"
branch_labels = None
depends_on = None

CODE = "dialog_completed"
RULE_ID = str(uuid.uuid5(uuid.NAMESPACE_URL, f"vizu-wallet-rule:{CODE}"))


def upgrade() -> None:
    # explicit CAST so that `alembic upgrade --sql` (offline preview) can render the statement
    op.execute(sa.text(
        "INSERT INTO coin_reward_rules (id, code, name, event_type, amount, repeatable, priority, is_active) "
        "SELECT CAST(:id AS uuid), :code, :name, :code, 10, true, 0, true "
        "WHERE NOT EXISTS (SELECT 1 FROM coin_reward_rules WHERE code = :code)").bindparams(id=RULE_ID, code=CODE, name="VIZU-Dialog yakunlandi (10 VC)"))


def downgrade() -> None:
    op.execute(sa.text(
        "DELETE FROM coin_reward_rules WHERE code = :code AND NOT EXISTS (SELECT 1 FROM coin_reward_events e WHERE e.rule_id = coin_reward_rules.id)").bindparams(code=CODE))
