"""Add declarative custom policies (Jurisdiction C) and Challenge 09 tokenized FX market tables."""

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

from alembic import op

revision = "0010_demo_hard_level"
down_revision = "0009_demo_vault_blockchain"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "demo_custom_policies",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("organization_id", sa.String(64), nullable=False),
        sa.Column("jurisdiction_code", sa.String(16), nullable=False),
        sa.Column("policy_id", sa.String(64), nullable=False),
        sa.Column("version", sa.String(32), nullable=False),
        sa.Column("definition_json", JSONB(), nullable=False),
        sa.Column("digest", sa.String(64), nullable=False),
        sa.Column("created_by", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ux_demo_custom_policies_org_id_ver",
        "demo_custom_policies",
        ["organization_id", "policy_id", "version"],
        unique=True,
    )

    op.create_table(
        "demo_fx_wallets",
        sa.Column("wallet_address", sa.String(42), primary_key=True),
        sa.Column("owner_label", sa.String(140), nullable=False),
        sa.Column("owner_role", sa.String(32), nullable=False),
        sa.Column("kyc_status", sa.String(24), nullable=False),
        sa.Column("usd_t_balance_cents", sa.BigInteger(), nullable=False),
        sa.Column("brl_t_balance_cents", sa.BigInteger(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "demo_fx_orders",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("source_settlement_order_id", sa.Uuid(), nullable=True),
        sa.Column(
            "maker_wallet",
            sa.String(42),
            sa.ForeignKey("demo_fx_wallets.wallet_address", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "taker_wallet",
            sa.String(42),
            sa.ForeignKey("demo_fx_wallets.wallet_address", ondelete="RESTRICT"),
            nullable=True,
        ),
        sa.Column("sell_currency", sa.String(16), nullable=False),
        sa.Column("buy_currency", sa.String(16), nullable=False),
        sa.Column("sell_amount_cents", sa.BigInteger(), nullable=False),
        sa.Column("rate_bps", sa.Integer(), nullable=False),
        sa.Column("buy_amount_cents", sa.BigInteger(), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("atomic_tx_hash", sa.String(66), nullable=True),
        sa.Column("idempotency_key", sa.String(64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("settled_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        "demo_fx_transfers",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "order_id",
            sa.Uuid(),
            sa.ForeignKey("demo_fx_orders.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "wallet_address",
            sa.String(42),
            sa.ForeignKey("demo_fx_wallets.wallet_address", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("currency", sa.String(16), nullable=False),
        sa.Column("delta_cents", sa.BigInteger(), nullable=False),
        sa.Column("balance_after_cents", sa.BigInteger(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("demo_fx_transfers")
    op.drop_table("demo_fx_orders")
    op.drop_table("demo_fx_wallets")
    op.drop_index("ux_demo_custom_policies_org_id_ver", table_name="demo_custom_policies")
    op.drop_table("demo_custom_policies")
