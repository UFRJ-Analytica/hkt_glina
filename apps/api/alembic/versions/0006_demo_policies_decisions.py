"""Persist policy metadata, analyst final review, minor representation, contestations, and revocations."""

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

from alembic import op

revision = "0006_demo_policies_decisions"
down_revision = "0005_demo_guardians"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint(
        "valid_succession_case_status", "demo_succession_cases", type_="check"
    )
    op.create_check_constraint(
        "valid_succession_case_status",
        "demo_succession_cases",
        "case_status IN ('REPORTED', 'VERIFYING', 'REVIEWING', 'CHALLENGE_WINDOW', "
        "'AUTHORIZED', 'DISPUTED', 'SUSPENDED', 'REJECTED')",
    )

    op.add_column(
        "demo_succession_cases",
        sa.Column("family_code", sa.String(16), nullable=False, server_default="A"),
    )
    op.add_column(
        "demo_succession_cases",
        sa.Column(
            "structure_jurisdiction", sa.String(16), nullable=False, server_default="A"
        ),
    )
    op.add_column(
        "demo_succession_cases",
        sa.Column(
            "beneficiary_jurisdiction", sa.String(16), nullable=False, server_default="A"
        ),
    )
    op.add_column(
        "demo_succession_cases",
        sa.Column("policy_id", sa.String(64), nullable=False, server_default="A-SUCCESSION"),
    )
    op.add_column(
        "demo_succession_cases",
        sa.Column("policy_version", sa.String(32), nullable=False, server_default="1.0.0"),
    )
    op.add_column(
        "demo_succession_cases",
        sa.Column("has_minor", sa.Boolean(), nullable=False, server_default=sa.text("false")),
    )
    op.add_column(
        "demo_succession_cases",
        sa.Column("minor_beneficiary_name", sa.String(120)),
    )
    op.add_column(
        "demo_succession_cases",
        sa.Column("minor_representative_name", sa.String(120)),
    )
    op.add_column(
        "demo_succession_cases",
        sa.Column("minor_representative_approved_by", sa.String(64)),
    )
    op.add_column(
        "demo_succession_cases",
        sa.Column("minor_representative_approved_at", sa.DateTime(timezone=True)),
    )
    op.add_column(
        "demo_succession_cases",
        sa.Column("analyst_review_approved_by", sa.String(64)),
    )
    op.add_column(
        "demo_succession_cases",
        sa.Column("analyst_review_approved_name", sa.String(120)),
    )
    op.add_column(
        "demo_succession_cases",
        sa.Column("analyst_review_approved_at", sa.DateTime(timezone=True)),
    )
    op.add_column(
        "demo_succession_cases",
        sa.Column("analyst_review_note", sa.Text()),
    )
    op.add_column(
        "demo_succession_cases",
        sa.Column("challenge_started_at", sa.DateTime(timezone=True)),
    )
    op.add_column(
        "demo_succession_cases",
        sa.Column("challenge_until", sa.DateTime(timezone=True)),
    )
    op.add_column(
        "demo_succession_cases",
        sa.Column("revoked_at", sa.DateTime(timezone=True)),
    )
    op.add_column(
        "demo_succession_cases",
        sa.Column("revoked_by", sa.String(64)),
    )
    op.add_column(
        "demo_succession_cases",
        sa.Column("revocation_reason", sa.Text()),
    )

    for col in (
        "family_code",
        "structure_jurisdiction",
        "beneficiary_jurisdiction",
        "policy_id",
        "policy_version",
        "has_minor",
    ):
        op.alter_column("demo_succession_cases", col, server_default=None)

    op.create_table(
        "demo_case_contestations",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "case_id",
            sa.Uuid(),
            sa.ForeignKey("demo_succession_cases.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("organization_id", sa.String(64), nullable=False),
        sa.Column("reason_code", sa.String(64), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("opened_by", sa.String(64), nullable=False),
        sa.Column("opened_by_name", sa.String(120), nullable=False),
        sa.Column("opened_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("resolved_by", sa.String(64)),
        sa.Column("resolved_by_name", sa.String(120)),
        sa.Column("resolved_at", sa.DateTime(timezone=True)),
        sa.Column("resolution_note", sa.Text()),
        sa.CheckConstraint(
            "status IN ('OPEN', 'DISMISSED', 'UPHELD')",
            name="valid_contestation_status",
        ),
        sa.CheckConstraint(
            "resolved_by IS NULL OR resolved_by <> opened_by",
            name="distinct_contestation_resolver",
        ),
    )
    op.create_index("ix_demo_case_contestations_case_id", "demo_case_contestations", ["case_id"])

    op.create_table(
        "demo_case_decisions",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "case_id",
            sa.Uuid(),
            sa.ForeignKey("demo_succession_cases.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("organization_id", sa.String(64), nullable=False),
        sa.Column("snapshot_digest", sa.String(64), nullable=False),
        sa.Column("policy_id", sa.String(64), nullable=False),
        sa.Column("policy_version", sa.String(32), nullable=False),
        sa.Column("policy_digest", sa.String(64), nullable=False),
        sa.Column("outcome", sa.String(32), nullable=False),
        sa.Column("execution_allowed", sa.Boolean(), nullable=False),
        sa.Column("reasons", JSONB(), nullable=False),
        sa.Column("challenge_until", sa.DateTime(timezone=True)),
        sa.Column("evaluated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "outcome IN ('PENDING', 'BLOCKED', 'AUTHORIZED')",
            name="valid_decision_outcome",
        ),
    )
    op.create_index("ix_demo_case_decisions_case_id", "demo_case_decisions", ["case_id"])


def downgrade() -> None:
    op.drop_index("ix_demo_case_decisions_case_id", table_name="demo_case_decisions")
    op.drop_table("demo_case_decisions")
    op.drop_index("ix_demo_case_contestations_case_id", table_name="demo_case_contestations")
    op.drop_table("demo_case_contestations")

    for col in (
        "revocation_reason",
        "revoked_by",
        "revoked_at",
        "challenge_until",
        "challenge_started_at",
        "analyst_review_note",
        "analyst_review_approved_at",
        "analyst_review_approved_name",
        "analyst_review_approved_by",
        "minor_representative_approved_at",
        "minor_representative_approved_by",
        "minor_representative_name",
        "minor_beneficiary_name",
        "has_minor",
        "policy_version",
        "policy_id",
        "beneficiary_jurisdiction",
        "structure_jurisdiction",
        "family_code",
    ):
        op.drop_column("demo_succession_cases", col)

    op.drop_constraint(
        "valid_succession_case_status", "demo_succession_cases", type_="check"
    )
    op.create_check_constraint(
        "valid_succession_case_status",
        "demo_succession_cases",
        "case_status IN ('REPORTED', 'VERIFYING', 'REVIEWING')",
    )
