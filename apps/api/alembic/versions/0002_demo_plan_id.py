"""Assign a stable public identity to every demo plan."""

import sqlalchemy as sa

from alembic import op

revision = "0002_demo_plan_id"
down_revision = "0001_demo"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "demo_plan_sessions",
        sa.Column(
            "plan_id", sa.Uuid(), nullable=False, server_default=sa.text("gen_random_uuid()")
        ),
    )
    op.create_unique_constraint("unique_demo_plan_id", "demo_plan_sessions", ["plan_id"])
    op.alter_column("demo_plan_sessions", "plan_id", server_default=None)


def downgrade() -> None:
    op.drop_constraint("unique_demo_plan_id", "demo_plan_sessions", type_="unique")
    op.drop_column("demo_plan_sessions", "plan_id")
