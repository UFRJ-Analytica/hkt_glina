"""Persist Continuum internal ops sessions, simulated settlement orders, and demo ledger entries."""

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

from alembic import op

revision = "0007_demo_ops_settlement"
down_revision = "0006_demo_policies_decisions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "demo_ops_sessions",
        sa.Column("token_digest", sa.String(64), primary_key=True),
        sa.Column("actor_id", sa.String(64), nullable=False),
        sa.Column("actor_name", sa.String(120), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "demo_settlement_orders",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "case_id",
            sa.Uuid(),
            sa.ForeignKey("demo_succession_cases.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("organization_id", sa.String(64), nullable=False),
        sa.Column("beneficiary_id", sa.String(64), nullable=False),
        sa.Column("plan_version", sa.Integer(), nullable=False),
        sa.Column("policy_id", sa.String(64), nullable=False),
        sa.Column("policy_version", sa.String(32), nullable=False),
        sa.Column("kind", sa.String(32), nullable=False),
        sa.Column("destination_label", sa.String(160), nullable=False),
        sa.Column("units", sa.Integer(), nullable=False),
        sa.Column("nav_per_unit", sa.Integer(), nullable=False),
        sa.Column("holding_days", sa.Integer(), nullable=False),
        sa.Column("lockup_days", sa.Integer(), nullable=False),
        sa.Column("gross_amount", sa.Integer(), nullable=False),
        sa.Column("penalty_bps", sa.Integer(), nullable=False),
        sa.Column("penalty_amount", sa.Integer(), nullable=False),
        sa.Column("net_amount", sa.Integer(), nullable=False),
        sa.Column("currency", sa.String(16), nullable=False),
        sa.Column("settlement_mode", sa.String(32), nullable=False),
        sa.Column("idempotency_key", sa.String(36), nullable=False),
        sa.Column("request_digest", sa.String(64), nullable=False),
        sa.Column("receipt_snapshot", JSONB(), nullable=False),
        sa.Column("settled_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "case_id", "beneficiary_id", name="unique_settlement_per_case_beneficiary"
        ),
        sa.CheckConstraint(
            "kind IN ('PORTABILITY', 'REDEMPTION')", name="valid_settlement_kind"
        ),
        sa.CheckConstraint(
            "settlement_mode = 'SIMULATED_LEDGER'", name="simulated_settlement_only"
        ),
        sa.CheckConstraint(
            "units > 0 AND nav_per_unit > 0 AND gross_amount >= 0 "
            "AND penalty_bps >= 0 AND penalty_amount >= 0 AND net_amount >= 0",
            name="non_negative_settlement_amounts",
        ),
    )
    op.create_index("ix_demo_settlement_orders_case_id", "demo_settlement_orders", ["case_id"])

    op.create_table(
        "demo_ledger_entries",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "order_id",
            sa.Uuid(),
            sa.ForeignKey("demo_settlement_orders.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "case_id",
            sa.Uuid(),
            sa.ForeignKey("demo_succession_cases.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("account_code", sa.String(120), nullable=False),
        sa.Column("asset_code", sa.String(32), nullable=False),
        sa.Column("delta", sa.Integer(), nullable=False),
        sa.Column("balance_after", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("delta <> 0", name="non_zero_ledger_delta"),
    )
    op.create_index("ix_demo_ledger_entries_order_id", "demo_ledger_entries", ["order_id"])


def downgrade() -> None:
    op.drop_index("ix_demo_ledger_entries_order_id", table_name="demo_ledger_entries")
    op.drop_table("demo_ledger_entries")
    op.drop_index("ix_demo_settlement_orders_case_id", table_name="demo_settlement_orders")
    op.drop_table("demo_settlement_orders")
    op.drop_table("demo_ops_sessions")
