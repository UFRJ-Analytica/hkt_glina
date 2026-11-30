"""Add Market 09 ported DEMO-CC units balance and dynamic vault heirs table."""

import sqlalchemy as sa

from alembic import op

revision = "0011_demo_product_upgrades"
down_revision = "0010_demo_hard_level"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "demo_fx_wallets",
        sa.Column(
            "demo_cc_units_balance",
            sa.BigInteger(),
            nullable=False,
            server_default="0",
        ),
    )

    op.create_table(
        "demo_vault_heirs",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "plan_id",
            sa.Uuid(),
            sa.ForeignKey("demo_plan_sessions.plan_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("heir_id", sa.String(64), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("relationship", sa.String(120), nullable=False),
        sa.Column("is_necessary_heir", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("is_minor", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ux_demo_vault_heirs_plan_heir",
        "demo_vault_heirs",
        ["plan_id", "heir_id"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("ux_demo_vault_heirs_plan_heir", table_name="demo_vault_heirs")
    op.drop_table("demo_vault_heirs")
    op.drop_column("demo_fx_wallets", "demo_cc_units_balance")
