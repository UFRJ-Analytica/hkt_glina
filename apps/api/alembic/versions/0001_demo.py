import json

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

from alembic import op

revision = "0001_demo"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "demo_plan_templates",
        sa.Column("name", sa.String(32), primary_key=True),
        sa.Column("snapshot", JSONB(), nullable=False),
    )
    op.create_table(
        "demo_plan_sessions",
        sa.Column("token_digest", sa.String(64), primary_key=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("snapshot", JSONB(), nullable=False),
        sa.CheckConstraint("revision > 0", name="positive_demo_revision"),
    )
    op.create_table(
        "demo_activation_receipts",
        sa.Column(
            "token_digest",
            sa.String(64),
            sa.ForeignKey("demo_plan_sessions.token_digest", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("key", sa.String(36), primary_key=True),
        sa.Column("request_digest", sa.String(64), nullable=False),
        sa.Column("snapshot", JSONB(), nullable=False),
    )
    snapshot = {
        "holder_name": "Augusto Almeida",
        "position": {
            "label": "Cotas Continuum",
            "custodian_location": "Exterior (fictício)",
            "units": 1000,
        },
        "beneficiaries": [{"id": "marina", "name": "Marina"}, {"id": "pedro", "name": "Pedro"}],
        "versions": [
            {
                "number": number,
                "status": status,
                "allocations": [
                    {"beneficiary_id": "marina", "bps": marina},
                    {"beneficiary_id": "pedro", "bps": 10000 - marina},
                ],
            }
            for number, status, marina in [(2, "ACTIVE", 6000), (1, "SUPERSEDED", 5000)]
        ],
        "revision": 2,
    }
    # Literal from this migration only; works in online and --sql modes.
    literal = json.dumps(snapshot, ensure_ascii=False).replace("'", "''")
    op.execute(f"INSERT INTO demo_plan_templates (name, snapshot) VALUES ('augusto', '{literal}')")


def downgrade() -> None:
    op.drop_table("demo_activation_receipts")
    op.drop_table("demo_plan_sessions")
    op.drop_table("demo_plan_templates")
