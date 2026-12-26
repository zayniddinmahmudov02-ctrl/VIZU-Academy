"""mock_attempt_sections: score / auto_score / override_score may be 0–100 (was 0–75).

A Goethe B1 module is scored 0–100 (services/mock_exam/goethe_b1.py); the other exams keep their own limits in code. Only the three CHECK constraints are
replaced (same names — the "0_75" in them is historic); no column or row changes, every existing row satisfies the wider range.

Downgrade: restores 0–75 and therefore fails while a Goethe B1 section with a score above 75 exists.

Revision ID: b1f7c3a9d2e5
Revises: d7a2e9c4b1f6
Create Date: 2026-12-26
"""
from typing import Sequence, Union

from alembic import op

revision: str = "b1f7c3a9d2e5"
down_revision: Union[str, Sequence[str], None] = "d7a2e9c4b1f6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

T = "mock_attempt_sections"
CHECKS = (("ck_mock_attempt_sections_score_0_75", "score"), ("ck_mock_attempt_sections_auto_score_0_75", "auto_score"),
          ("ck_mock_attempt_sections_override_0_75", "override_score"))


def _replace(maximum: int) -> None:
    for name, column in CHECKS:
        op.drop_constraint(name, T, type_="check")
        op.create_check_constraint(name, T, f"{column} IS NULL OR ({column} >= 0 AND {column} <= {maximum})")


def upgrade() -> None:
    _replace(100)


def downgrade() -> None:
    _replace(75)
