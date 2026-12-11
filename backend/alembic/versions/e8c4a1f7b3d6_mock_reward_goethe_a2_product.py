"""Medal reward product GOETHE_A2 (the free Goethe A2 Modelltests for a completed A2 course).

Additive: the two CHECK constraints on `mock_reward_rules.product` and `mock_reward_entitlements.product` also allow 'GOETHE_A2', and the A2 rule
(seeded in e1f6b3a9c8d4 with no product) now points at it. The rule itself stays exactly as it is (disabled until a Super Admin enables it): nothing is
granted by deploying. No student, payment, order or entitlement row is touched.
Downgrade sets 'GOETHE_A2' back to NULL in both tables (rewards that pointed at it then open nothing) and restores the two old constraints.

Revision ID: e8c4a1f7b3d6
Revises: d5a1f7c3e9b2
Create Date: 2026-12-11
"""

from alembic import op

revision = "e8c4a1f7b3d6"
down_revision = "d5a1f7c3e9b2"
branch_labels = None
depends_on = None

OLD = "product IS NULL OR product IN ('GOETHE_A1','MULTILEVEL')"
NEW = "product IS NULL OR product IN ('GOETHE_A1','GOETHE_A2','MULTILEVEL')"
TABLES = (("mock_reward_rules", "ck_mock_reward_rules_product"), ("mock_reward_entitlements", "ck_mock_reward_ent_product"))


def _swap(condition: str) -> None:
    for table, name in TABLES:
        op.drop_constraint(name, table, type_="check")
        op.create_check_constraint(name, table, condition)


def upgrade() -> None:
    _swap(NEW)
    op.execute("UPDATE mock_reward_rules SET product = 'GOETHE_A2' WHERE course_level = 'A2' AND product IS NULL")


def downgrade() -> None:
    for table, _ in TABLES:
        op.execute(f"UPDATE {table} SET product = NULL WHERE product = 'GOETHE_A2'")
    _swap(OLD)
