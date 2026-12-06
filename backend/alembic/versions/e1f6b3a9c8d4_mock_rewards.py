"""Free Mock Modelltest rewards for completed course levels (medal reward, "Free Course Completion Reward").

Additive only: three new tables and seed rows; no existing table, column or row is changed.
* mock_reward_rules: one row per course level A1–C1 (which medal unlocks which Modelltest product). Seeded DISABLED.
* mock_reward_entitlements: the reward of one student for one level (unique per user + level, revocable, history stays).
* mock_reward_events: grant / revoke history (rows are only added).
* seed: five level-completion medals `level-a1` … `level-c1` in the category "level_medals" (condition `LEVEL_COURSE_COMPLETED`,
  INACTIVE, no discount reward) and the five rules A1 → GOETHE_A1, A2 → none (no A2 Modelltests exist yet), B1 / B2 / C1 → MULTILEVEL.
  Nothing is awarded or granted until a Super Admin activates the medals and enables the rules; no student, payment or order is touched.
Downgrade drops the three tables (the reward history is lost) and removes the five seeded medals only if nobody has earned them.

Revision ID: e1f6b3a9c8d4
Revises: d7a3c5e9b1f2
Create Date: 2026-12-06
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "e1f6b3a9c8d4"
down_revision = "d7a3c5e9b1f2"
branch_labels = None
depends_on = None

UUID = postgresql.UUID(as_uuid=True)
LEVELS = ("A1", "A2", "B1", "B2", "C1")
# level -> (product, de name, uz name, icon, color)
MEDALS = {
    "A1": ("GOETHE_A1", "A1 Kurs abgeschlossen", "A1 kursi yakunlandi", "star", "green"),
    "A2": (None, "A2 Kurs abgeschlossen", "A2 kursi yakunlandi", "star", "blue"),
    "B1": ("MULTILEVEL", "B1 Kurs abgeschlossen", "B1 kursi yakunlandi", "trophy", "purple"),
    "B2": ("MULTILEVEL", "B2 Kurs abgeschlossen", "B2 kursi yakunlandi", "trophy", "gold"),
    "C1": ("MULTILEVEL", "C1 Kurs abgeschlossen", "C1 kursi yakunlandi", "crown", "red"),
}


def _base():
    return [
        sa.Column("id", UUID, primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    ]


def _ts(name, nullable=True):
    return sa.Column(name, sa.DateTime(timezone=True), nullable=nullable)


def upgrade() -> None:
    op.create_table(
        "mock_reward_rules", *_base(),
        sa.Column("course_level", sa.String(2), nullable=False),
        sa.Column("achievement_id", UUID, sa.ForeignKey("achievements.id", ondelete="SET NULL"), nullable=True),
        sa.Column("product", sa.String(20), nullable=True),
        sa.Column("is_enabled", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("grant_existing", sa.Boolean(), nullable=False, server_default="false"),
        _ts("enabled_at"),
        sa.Column("valid_days", sa.Integer(), nullable=True),
        sa.Column("updated_by_id", UUID, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.UniqueConstraint("course_level", name="uq_mock_reward_rules_course_level"),
        sa.CheckConstraint("course_level IN ('A1','A2','B1','B2','C1')", name="ck_mock_reward_rules_level"),
        sa.CheckConstraint("product IS NULL OR product IN ('GOETHE_A1','MULTILEVEL')", name="ck_mock_reward_rules_product"),
    )
    op.create_index("ix_mock_reward_rules_achievement_id", "mock_reward_rules", ["achievement_id"])

    op.create_table(
        "mock_reward_entitlements", *_base(),
        sa.Column("user_id", UUID, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("achievement_id", UUID, sa.ForeignKey("achievements.id", ondelete="SET NULL"), nullable=True),
        sa.Column("course_level", sa.String(2), nullable=False),
        sa.Column("reward_type", sa.String(30), nullable=False, server_default="COURSE_COMPLETION"),
        sa.Column("product", sa.String(20), nullable=True),
        sa.Column("status", sa.String(10), nullable=False, server_default="ACTIVE"),
        sa.Column("source", sa.String(10), nullable=False, server_default="AUTO"),
        _ts("granted_at", nullable=False),
        _ts("expires_at"),
        sa.Column("granted_by_id", UUID, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        _ts("revoked_at"),
        sa.Column("revoked_by_id", UUID, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("revocation_reason", sa.Text(), nullable=True),
        sa.Column("details", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.UniqueConstraint("user_id", "course_level", name="uq_mock_reward_user_level"),
        sa.CheckConstraint("course_level IN ('A1','A2','B1','B2','C1')", name="ck_mock_reward_ent_level"),
        sa.CheckConstraint("status IN ('ACTIVE','REVOKED')", name="ck_mock_reward_ent_status"),
        sa.CheckConstraint("source IN ('AUTO','BACKFILL','ADMIN')", name="ck_mock_reward_ent_source"),
        sa.CheckConstraint("product IS NULL OR product IN ('GOETHE_A1','MULTILEVEL')", name="ck_mock_reward_ent_product"),
    )
    op.create_index("ix_mock_reward_entitlements_user_id", "mock_reward_entitlements", ["user_id"])
    op.create_index("ix_mock_reward_entitlements_achievement_id", "mock_reward_entitlements", ["achievement_id"])
    op.create_index("ix_mock_reward_ent_product_status", "mock_reward_entitlements", ["product", "status"])

    op.create_table(
        "mock_reward_events", *_base(),
        sa.Column("entitlement_id", UUID, sa.ForeignKey("mock_reward_entitlements.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", UUID, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("action", sa.String(20), nullable=False),
        sa.Column("source", sa.String(10), nullable=False),
        sa.Column("actor_id", UUID, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("reason", sa.Text(), nullable=True),
    )
    op.create_index("ix_mock_reward_events_user_id", "mock_reward_events", ["user_id"])
    op.create_index("ix_mock_reward_events_ent", "mock_reward_events", ["entitlement_id", "created_at"])

    # ---- seed: five inactive level medals + five disabled rules (stable ids from md5, idempotent)
    for order, level in enumerate(LEVELS, start=10):
        product, name_de, name_uz, icon, color = MEDALS[level]
        op.execute(sa.text("""
            INSERT INTO achievements (id, key, category_id, name_de, name_uz, description_de, description_uz, icon_preset, icon_color,
                                      condition_type, condition_params, reward_type, reward_value, reward_offers, reward_combine_with_promo,
                                      is_active, order_index)
            SELECT md5('achievement:level-' || :lv)::uuid, 'level-' || :lv, c.id, :name_de, :name_uz,
                   'Du hast alle Lektionen des Kurses ' || :uplv || ' erfolgreich abgeschlossen.',
                   :uplv || ' kursining barcha darslarini muvaffaqiyatli yakunlading.',
                   :icon, :color, 'LEVEL_COURSE_COMPLETED', jsonb_build_object('level', CAST(:uplv AS text)),
                   'NONE', 0, '[]'::jsonb, false, false, :ord
            FROM achievement_categories c WHERE c.key = 'level_medals'
            ON CONFLICT (key) DO NOTHING
        """).bindparams(lv=level.lower(), uplv=level, name_de=name_de, name_uz=name_uz, icon=icon, color=color, ord=order))
        op.execute(sa.text("""
            INSERT INTO mock_reward_rules (id, course_level, achievement_id, product, is_enabled, grant_existing)
            SELECT md5('mock-reward-rule:' || :uplv)::uuid, CAST(:uplv AS varchar), a.id, CAST(:product AS varchar), false, false
            FROM (SELECT 1) x LEFT JOIN achievements a ON a.key = 'level-' || :lv
            ON CONFLICT (course_level) DO NOTHING
        """).bindparams(lv=level.lower(), uplv=level, product=product))


def downgrade() -> None:
    op.drop_table("mock_reward_events")
    op.drop_table("mock_reward_entitlements")
    op.drop_table("mock_reward_rules")
    # the seeded medals go only when nobody earned them (earned medals are student history)
    op.execute("""
        DELETE FROM achievements a WHERE a.key IN ('level-a1','level-a2','level-b1','level-b2','level-c1')
        AND NOT EXISTS (SELECT 1 FROM user_achievements ua WHERE ua.achievement_id = a.id)
    """)
