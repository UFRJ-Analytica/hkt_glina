"""Persist synthetic documentary evidences, analyst sessions, telemetry, and audit."""

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

from alembic import op

revision = "0004_demo_evidence"
down_revision = "0003_demo_succession"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "demo_succession_cases",
        sa.Column(
            "organization_id",
            sa.String(64),
            nullable=False,
            server_default="org_continuum_br",
        ),
    )
    op.add_column(
        "demo_succession_cases",
        sa.Column(
            "case_status",
            sa.String(32),
            nullable=False,
            server_default="REPORTED",
        ),
    )
    op.add_column(
        "demo_succession_cases",
        sa.Column("evidences_verified_at", sa.DateTime(timezone=True)),
    )
    op.create_check_constraint(
        "valid_succession_case_status",
        "demo_succession_cases",
        "case_status IN ('REPORTED', 'VERIFYING', 'REVIEWING')",
    )
    op.alter_column("demo_succession_cases", "organization_id", server_default=None)
    op.alter_column("demo_succession_cases", "case_status", server_default=None)

    op.create_table(
        "demo_analyst_sessions",
        sa.Column("token_digest", sa.String(64), primary_key=True),
        sa.Column("actor_id", sa.String(64), nullable=False),
        sa.Column("actor_name", sa.String(120), nullable=False),
        sa.Column("actor_role", sa.String(32), nullable=False),
        sa.Column("organization_id", sa.String(64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "actor_role IN ('ANALYST', 'INTAKE')",
            name="valid_demo_analyst_role",
        ),
    )

    op.create_table(
        "demo_case_evidences",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "case_id",
            sa.Uuid(),
            sa.ForeignKey("demo_succession_cases.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("organization_id", sa.String(64), nullable=False),
        sa.Column("document_type", sa.String(32), nullable=False),
        sa.Column("language", sa.String(16), nullable=False),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("source_label", sa.String(160), nullable=False),
        sa.Column("raw_content", sa.Text(), nullable=False),
        sa.Column("content_digest", sa.String(64), nullable=False),
        sa.Column("submitted_by", sa.String(64), nullable=False),
        sa.Column("submitted_by_name", sa.String(120), nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("extraction_status", sa.String(32), nullable=False),
        sa.Column("extraction_payload", JSONB()),
        sa.Column("origin_verification_status", sa.String(32), nullable=False),
        sa.Column("review_status", sa.String(32), nullable=False),
        sa.Column("confirmed_fields", JSONB()),
        sa.Column("review_note", sa.Text()),
        sa.Column("reviewed_by", sa.String(64)),
        sa.Column("reviewed_by_name", sa.String(120)),
        sa.Column("reviewed_at", sa.DateTime(timezone=True)),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.CheckConstraint("revision > 0", name="positive_evidence_revision"),
        sa.CheckConstraint(
            "document_type IN ('EVENT_NOTICE', 'RELATIONSHIP', 'CUSTODIAN_STATEMENT', 'COMPLEMENTARY_PROOF')",
            name="valid_evidence_document_type",
        ),
        sa.CheckConstraint(
            "extraction_status IN ('UPLOADED', 'EXTRACTED', 'MANUAL_FALLBACK')",
            name="valid_evidence_extraction_status",
        ),
        sa.CheckConstraint(
            "origin_verification_status IN ('NOT_CONSULTED', 'SOURCE_VERIFIED', 'SOURCE_REJECTED')",
            name="valid_evidence_origin_status",
        ),
        sa.CheckConstraint(
            "review_status IN ('PENDING', 'ACCEPTED', 'NEEDS_COMPLEMENT', 'REJECTED')",
            name="valid_evidence_review_status",
        ),
        sa.CheckConstraint(
            "reviewed_by IS NULL OR reviewed_by <> submitted_by",
            name="distinct_evidence_reviewer",
        ),
    )
    op.create_index("ix_demo_case_evidences_case_id", "demo_case_evidences", ["case_id"])

    op.create_table(
        "demo_evidence_review_receipts",
        sa.Column(
            "evidence_id",
            sa.Uuid(),
            sa.ForeignKey("demo_case_evidences.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("actor_id", sa.String(64), primary_key=True),
        sa.Column("key", sa.String(36), primary_key=True),
        sa.Column("request_digest", sa.String(64), nullable=False),
        sa.Column("response_snapshot", JSONB(), nullable=False),
    )

    op.create_table(
        "demo_telemetry_events",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("organization_id", sa.String(64), nullable=False),
        sa.Column(
            "case_id",
            sa.Uuid(),
            sa.ForeignKey("demo_succession_cases.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "evidence_id",
            sa.Uuid(),
            sa.ForeignKey("demo_case_evidences.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("stage", sa.String(32), nullable=False),
        sa.Column("provider", sa.String(32), nullable=False),
        sa.Column("prompt_version", sa.String(32), nullable=False),
        sa.Column("outcome", sa.String(32), nullable=False),
        sa.Column("failure_type", sa.String(64)),
        sa.Column("fallback_used", sa.Boolean(), nullable=False),
        sa.Column("duration_ms", sa.Integer(), nullable=False),
        sa.Column("correlation_id", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("duration_ms >= 0", name="non_negative_telemetry_duration"),
    )
    op.create_index("ix_demo_telemetry_case_id", "demo_telemetry_events", ["case_id"])

    op.create_table(
        "demo_audit_events",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("organization_id", sa.String(64), nullable=False),
        sa.Column(
            "case_id",
            sa.Uuid(),
            sa.ForeignKey("demo_succession_cases.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("actor_id", sa.String(64), nullable=False),
        sa.Column("actor_role", sa.String(32), nullable=False),
        sa.Column("action", sa.String(64), nullable=False),
        sa.Column("previous_state", sa.String(64), nullable=False),
        sa.Column("new_state", sa.String(64), nullable=False),
        sa.Column("policy_version", sa.String(32), nullable=False),
        sa.Column("correlation_id", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_demo_audit_case_id", "demo_audit_events", ["case_id"])


def downgrade() -> None:
    op.drop_index("ix_demo_audit_case_id", table_name="demo_audit_events")
    op.drop_table("demo_audit_events")
    op.drop_index("ix_demo_telemetry_case_id", table_name="demo_telemetry_events")
    op.drop_table("demo_telemetry_events")
    op.drop_table("demo_evidence_review_receipts")
    op.drop_index("ix_demo_case_evidences_case_id", table_name="demo_case_evidences")
    op.drop_table("demo_case_evidences")
    op.drop_table("demo_analyst_sessions")
    op.drop_constraint(
        "valid_succession_case_status", "demo_succession_cases", type_="check"
    )
    op.drop_column("demo_succession_cases", "evidences_verified_at")
    op.drop_column("demo_succession_cases", "case_status")
    op.drop_column("demo_succession_cases", "organization_id")
