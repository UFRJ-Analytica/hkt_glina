"""Persist assigned guardians, snapshot-bound confirmations, and guardian sessions."""

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

from alembic import op

revision = "0005_demo_guardians"
down_revision = "0004_demo_evidence"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "demo_succession_cases",
        sa.Column("guardian_revision", sa.Integer(), nullable=False, server_default="1"),
    )
    op.add_column(
        "demo_succession_cases",
        sa.Column(
            "guardian_snapshot_digest",
            sa.String(64),
            nullable=False,
            server_default="",
        ),
    )
    op.add_column(
        "demo_succession_cases",
        sa.Column("guardian_quorum_reached_at", sa.DateTime(timezone=True)),
    )
    op.create_check_constraint(
        "positive_guardian_revision",
        "demo_succession_cases",
        "guardian_revision > 0",
    )
    op.alter_column("demo_succession_cases", "guardian_revision", server_default=None)
    op.alter_column("demo_succession_cases", "guardian_snapshot_digest", server_default=None)

    op.create_table(
        "demo_guardian_sessions",
        sa.Column("token_digest", sa.String(64), primary_key=True),
        sa.Column("person_id", sa.String(64), nullable=False),
        sa.Column("display_name", sa.String(120), nullable=False),
        sa.Column("credential_label", sa.String(120), nullable=False),
        sa.Column("organization_id", sa.String(64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "demo_case_guardians",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "case_id",
            sa.Uuid(),
            sa.ForeignKey("demo_succession_cases.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("organization_id", sa.String(64), nullable=False),
        sa.Column("person_id", sa.String(64), nullable=False),
        sa.Column("display_name", sa.String(120), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("assigned_revision", sa.Integer(), nullable=False),
        sa.Column("assigned_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "case_id", "person_id", "assigned_revision", name="unique_case_guardian_person_rev"
        ),
        sa.CheckConstraint(
            "status IN ('ACTIVE', 'REPLACED')", name="valid_case_guardian_status"
        ),
        sa.CheckConstraint("assigned_revision > 0", name="positive_guardian_assigned_revision"),
    )
    op.create_index("ix_demo_case_guardians_case_id", "demo_case_guardians", ["case_id"])

    op.create_table(
        "demo_guardian_confirmations",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "case_id",
            sa.Uuid(),
            sa.ForeignKey("demo_succession_cases.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("organization_id", sa.String(64), nullable=False),
        sa.Column("person_id", sa.String(64), nullable=False),
        sa.Column("display_name", sa.String(120), nullable=False),
        sa.Column("credential_label", sa.String(120), nullable=False),
        sa.Column("plan_version", sa.Integer(), nullable=False),
        sa.Column("guardian_revision", sa.Integer(), nullable=False),
        sa.Column("snapshot_digest", sa.String(64), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("note", sa.Text()),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "case_id",
            "person_id",
            "snapshot_digest",
            name="unique_guardian_confirmation_per_snapshot",
        ),
        sa.CheckConstraint(
            "status IN ('ACTIVE', 'SUPERSEDED')",
            name="valid_guardian_confirmation_status",
        ),
        sa.CheckConstraint(
            "plan_version > 0 AND guardian_revision > 0",
            name="positive_confirmation_versions",
        ),
    )
    op.create_index(
        "ix_demo_guardian_confirmations_case_id", "demo_guardian_confirmations", ["case_id"]
    )

    op.create_table(
        "demo_guardian_confirmation_receipts",
        sa.Column(
            "case_id",
            sa.Uuid(),
            sa.ForeignKey("demo_succession_cases.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("person_id", sa.String(64), primary_key=True),
        sa.Column("key", sa.String(36), primary_key=True),
        sa.Column("request_digest", sa.String(64), nullable=False),
        sa.Column("response_snapshot", JSONB(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("demo_guardian_confirmation_receipts")
    op.drop_index(
        "ix_demo_guardian_confirmations_case_id", table_name="demo_guardian_confirmations"
    )
    op.drop_table("demo_guardian_confirmations")
    op.drop_index("ix_demo_case_guardians_case_id", table_name="demo_case_guardians")
    op.drop_table("demo_case_guardians")
    op.drop_table("demo_guardian_sessions")
    op.drop_constraint(
        "positive_guardian_revision", "demo_succession_cases", type_="check"
    )
    op.drop_column("demo_succession_cases", "guardian_quorum_reached_at")
    op.drop_column("demo_succession_cases", "guardian_snapshot_digest")
    op.drop_column("demo_succession_cases", "guardian_revision")
