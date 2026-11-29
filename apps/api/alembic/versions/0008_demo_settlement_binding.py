"""Link simulated settlement to its reviewed quote and persisted authorization."""

import sqlalchemy as sa

from alembic import op

revision = "0008_demo_settlement_binding"
down_revision = "0007_demo_ops_settlement"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "demo_case_decisions",
        sa.Column("settlement_quote_key", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
    )
    # Legacy receipts predate the binding; never fabricate a historical decision or quote.
    op.add_column("demo_settlement_orders", sa.Column("decision_id", sa.Uuid()))
    op.add_column("demo_settlement_orders", sa.Column("quote_digest", sa.String(64)))
    op.add_column("demo_settlement_orders", sa.Column("quote_expires_at", sa.DateTime(timezone=True)))
    op.create_foreign_key(
        "fk_settlement_order_decision", "demo_settlement_orders", "demo_case_decisions",
        ["decision_id"], ["id"],
    )
    op.create_check_constraint(
        "settlement_binding_complete", "demo_settlement_orders",
        "(decision_id IS NULL AND quote_digest IS NULL AND quote_expires_at IS NULL) OR "
        "(decision_id IS NOT NULL AND quote_digest IS NOT NULL AND quote_expires_at IS NOT NULL)",
    )


def downgrade() -> None:
    op.drop_constraint("settlement_binding_complete", "demo_settlement_orders", type_="check")
    op.drop_constraint("fk_settlement_order_decision", "demo_settlement_orders", type_="foreignkey")
    op.drop_column("demo_settlement_orders", "quote_expires_at")
    op.drop_column("demo_settlement_orders", "quote_digest")
    op.drop_column("demo_settlement_orders", "decision_id")
    op.drop_column("demo_case_decisions", "settlement_quote_key")
