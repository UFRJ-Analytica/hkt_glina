"""Persist synthetic succession cases and single-use invitations."""

import sqlalchemy as sa

from alembic import op

revision = "0003_demo_succession"
down_revision = "0002_demo_plan_id"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "demo_succession_cases",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "plan_id",
            sa.Uuid(),
            sa.ForeignKey("demo_plan_sessions.plan_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("plan_version", sa.Integer(), nullable=False),
        sa.Column("plan_revision", sa.Integer(), nullable=False),
        sa.Column("beneficiary_id", sa.String(64), nullable=False),
        sa.Column("report_key", sa.Uuid(), nullable=False),
        sa.Column("reported_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("invitation_digest", sa.String(64), nullable=False),
        sa.Column("invitation_expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("redeemed_at", sa.DateTime(timezone=True)),
        sa.Column("beneficiary_session_digest", sa.String(64)),
        sa.Column("beneficiary_session_expires_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("plan_id", name="unique_succession_plan"),
        sa.UniqueConstraint("invitation_digest", name="unique_succession_invitation"),
        sa.UniqueConstraint("beneficiary_session_digest", name="unique_beneficiary_session"),
        sa.CheckConstraint(
            "(redeemed_at IS NULL AND beneficiary_session_digest IS NULL "
            "AND beneficiary_session_expires_at IS NULL) OR "
            "(redeemed_at IS NOT NULL AND beneficiary_session_digest IS NOT NULL "
            "AND beneficiary_session_expires_at IS NOT NULL "
            "AND reported_at <= redeemed_at AND redeemed_at < invitation_expires_at "
            "AND redeemed_at < beneficiary_session_expires_at)",
            name="valid_succession_redemption",
        ),
        sa.CheckConstraint(
            "reported_at < invitation_expires_at AND plan_version > 0 AND plan_revision > 0",
            name="valid_succession_reporting",
        ),
    )


def downgrade() -> None:
    op.drop_table("demo_succession_cases")
