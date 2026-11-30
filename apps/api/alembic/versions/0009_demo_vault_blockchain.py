"""Add multi-asset portfolio vault and verifiable Merkle hash-chain testnet tables."""

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

from alembic import op

revision = "0009_demo_vault_blockchain"
down_revision = "0008_demo_settlement_binding"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "demo_portfolio_assets",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "plan_id",
            sa.Uuid(),
            sa.ForeignKey("demo_plan_sessions.plan_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("asset_class", sa.String(32), nullable=False),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("custodian", sa.String(160), nullable=False),
        sa.Column("jurisdiction", sa.String(24), nullable=False),
        sa.Column("succession_regime", sa.String(32), nullable=False),
        sa.Column("estimated_value_cents", sa.BigInteger(), nullable=False),
        sa.Column("currency_code", sa.String(12), nullable=False, server_default="BRL"),
        sa.Column("metadata_json", JSONB(), nullable=False),
        sa.Column("allocations_json", JSONB(), nullable=False),
        sa.Column("leaf_hash", sa.String(66), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_demo_portfolio_assets_plan_id", "demo_portfolio_assets", ["plan_id"])

    op.create_table(
        "demo_chain_blocks",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "plan_id",
            sa.Uuid(),
            sa.ForeignKey("demo_plan_sessions.plan_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("block_number", sa.Integer(), nullable=False),
        sa.Column("tx_hash", sa.String(66), nullable=False),
        sa.Column("block_hash", sa.String(66), nullable=False),
        sa.Column("prev_hash", sa.String(66), nullable=False),
        sa.Column("merkle_root", sa.String(66), nullable=False),
        sa.Column("legal_corpus_root", sa.String(66), nullable=False),
        sa.Column("contract_address", sa.String(42), nullable=False),
        sa.Column("contract_method", sa.String(64), nullable=False),
        sa.Column("event_type", sa.String(48), nullable=False),
        sa.Column("status", sa.String(24), nullable=False),
        sa.Column("gas_used", sa.Integer(), nullable=False),
        sa.Column("payload_summary", JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_demo_chain_blocks_plan_block",
        "demo_chain_blocks",
        ["plan_id", "block_number"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("ix_demo_chain_blocks_plan_block", table_name="demo_chain_blocks")
    op.drop_table("demo_chain_blocks")
    op.drop_index("ix_demo_portfolio_assets_plan_id", table_name="demo_portfolio_assets")
    op.drop_table("demo_portfolio_assets")
