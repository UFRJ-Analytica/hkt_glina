from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    Uuid,
    create_engine,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class DemoTemplate(Base):
    __tablename__ = "demo_plan_templates"

    name: Mapped[str] = mapped_column(String(32), primary_key=True)
    snapshot: Mapped[dict[str, Any]] = mapped_column(JSONB)


class DemoSession(Base):
    __tablename__ = "demo_plan_sessions"

    token_digest: Mapped[str] = mapped_column(String(64), primary_key=True)
    plan_id: Mapped[UUID] = mapped_column(Uuid, unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revision: Mapped[int] = mapped_column(Integer)
    snapshot: Mapped[dict[str, Any]] = mapped_column(JSONB)


class ActivationReceipt(Base):
    __tablename__ = "demo_activation_receipts"

    token_digest: Mapped[str] = mapped_column(
        ForeignKey("demo_plan_sessions.token_digest", ondelete="CASCADE"), primary_key=True
    )
    key: Mapped[str] = mapped_column(String(36), primary_key=True)
    request_digest: Mapped[str] = mapped_column(String(64))
    snapshot: Mapped[dict[str, Any]] = mapped_column(JSONB)


class DemoSuccessionCase(Base):
    __tablename__ = "demo_succession_cases"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    plan_id: Mapped[UUID] = mapped_column(
        ForeignKey("demo_plan_sessions.plan_id", ondelete="CASCADE"), unique=True
    )
    organization_id: Mapped[str] = mapped_column(String(64), default="org_continuum_br")
    case_status: Mapped[str] = mapped_column(String(32), default="REPORTED")
    evidences_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    guardian_revision: Mapped[int] = mapped_column(Integer, default=1)
    guardian_snapshot_digest: Mapped[str] = mapped_column(String(64), default="")
    guardian_quorum_reached_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    family_code: Mapped[str] = mapped_column(String(16), default="A")
    structure_jurisdiction: Mapped[str] = mapped_column(String(16), default="A")
    beneficiary_jurisdiction: Mapped[str] = mapped_column(String(16), default="A")
    policy_id: Mapped[str] = mapped_column(String(64), default="A-SUCCESSION")
    policy_version: Mapped[str] = mapped_column(String(32), default="1.0.0")
    has_minor: Mapped[bool] = mapped_column(Boolean, default=False)
    minor_beneficiary_name: Mapped[str | None] = mapped_column(String(120))
    minor_representative_name: Mapped[str | None] = mapped_column(String(120))
    minor_representative_approved_by: Mapped[str | None] = mapped_column(String(64))
    minor_representative_approved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    analyst_review_approved_by: Mapped[str | None] = mapped_column(String(64))
    analyst_review_approved_name: Mapped[str | None] = mapped_column(String(120))
    analyst_review_approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    analyst_review_note: Mapped[str | None] = mapped_column(Text)
    challenge_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    challenge_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_by: Mapped[str | None] = mapped_column(String(64))
    revocation_reason: Mapped[str | None] = mapped_column(Text)
    plan_version: Mapped[int] = mapped_column(Integer)
    plan_revision: Mapped[int] = mapped_column(Integer)
    beneficiary_id: Mapped[str] = mapped_column(String(64))
    report_key: Mapped[UUID] = mapped_column(Uuid)
    reported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    invitation_digest: Mapped[str] = mapped_column(String(64), unique=True)
    invitation_expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    redeemed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    beneficiary_session_digest: Mapped[str | None] = mapped_column(String(64), unique=True)
    beneficiary_session_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class DemoAnalystSession(Base):
    __tablename__ = "demo_analyst_sessions"

    token_digest: Mapped[str] = mapped_column(String(64), primary_key=True)
    actor_id: Mapped[str] = mapped_column(String(64))
    actor_name: Mapped[str] = mapped_column(String(120))
    actor_role: Mapped[str] = mapped_column(String(32))
    organization_id: Mapped[str] = mapped_column(String(64))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class DemoCaseEvidence(Base):
    __tablename__ = "demo_case_evidences"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    case_id: Mapped[UUID] = mapped_column(
        ForeignKey("demo_succession_cases.id", ondelete="CASCADE")
    )
    organization_id: Mapped[str] = mapped_column(String(64))
    document_type: Mapped[str] = mapped_column(String(32))
    language: Mapped[str] = mapped_column(String(16))
    title: Mapped[str] = mapped_column(String(160))
    source_label: Mapped[str] = mapped_column(String(160))
    raw_content: Mapped[str] = mapped_column(Text)
    content_digest: Mapped[str] = mapped_column(String(64))
    submitted_by: Mapped[str] = mapped_column(String(64))
    submitted_by_name: Mapped[str] = mapped_column(String(120))
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    extraction_status: Mapped[str] = mapped_column(String(32))
    extraction_payload: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    origin_verification_status: Mapped[str] = mapped_column(String(32))
    review_status: Mapped[str] = mapped_column(String(32))
    confirmed_fields: Mapped[list[dict[str, Any]] | None] = mapped_column(JSONB)
    review_note: Mapped[str | None] = mapped_column(Text)
    reviewed_by: Mapped[str | None] = mapped_column(String(64))
    reviewed_by_name: Mapped[str | None] = mapped_column(String(120))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revision: Mapped[int] = mapped_column(Integer)


class DemoEvidenceReviewReceipt(Base):
    __tablename__ = "demo_evidence_review_receipts"

    evidence_id: Mapped[UUID] = mapped_column(
        ForeignKey("demo_case_evidences.id", ondelete="CASCADE"), primary_key=True
    )
    actor_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    key: Mapped[str] = mapped_column(String(36), primary_key=True)
    request_digest: Mapped[str] = mapped_column(String(64))
    response_snapshot: Mapped[dict[str, Any]] = mapped_column(JSONB)


class DemoTelemetryEvent(Base):
    __tablename__ = "demo_telemetry_events"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    organization_id: Mapped[str] = mapped_column(String(64))
    case_id: Mapped[UUID] = mapped_column(
        ForeignKey("demo_succession_cases.id", ondelete="CASCADE")
    )
    evidence_id: Mapped[UUID] = mapped_column(
        ForeignKey("demo_case_evidences.id", ondelete="CASCADE")
    )
    stage: Mapped[str] = mapped_column(String(32))
    provider: Mapped[str] = mapped_column(String(32))
    prompt_version: Mapped[str] = mapped_column(String(32))
    outcome: Mapped[str] = mapped_column(String(32))
    failure_type: Mapped[str | None] = mapped_column(String(64))
    fallback_used: Mapped[bool] = mapped_column(Boolean)
    duration_ms: Mapped[int] = mapped_column(Integer)
    correlation_id: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class DemoAuditEvent(Base):
    __tablename__ = "demo_audit_events"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    organization_id: Mapped[str] = mapped_column(String(64))
    case_id: Mapped[UUID] = mapped_column(
        ForeignKey("demo_succession_cases.id", ondelete="CASCADE")
    )
    actor_id: Mapped[str] = mapped_column(String(64))
    actor_role: Mapped[str] = mapped_column(String(32))
    action: Mapped[str] = mapped_column(String(64))
    previous_state: Mapped[str] = mapped_column(String(64))
    new_state: Mapped[str] = mapped_column(String(64))
    policy_version: Mapped[str] = mapped_column(String(32))
    correlation_id: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class DemoGuardianSession(Base):
    __tablename__ = "demo_guardian_sessions"

    token_digest: Mapped[str] = mapped_column(String(64), primary_key=True)
    person_id: Mapped[str] = mapped_column(String(64))
    display_name: Mapped[str] = mapped_column(String(120))
    credential_label: Mapped[str] = mapped_column(String(120))
    organization_id: Mapped[str] = mapped_column(String(64))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class DemoCaseGuardian(Base):
    __tablename__ = "demo_case_guardians"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    case_id: Mapped[UUID] = mapped_column(
        ForeignKey("demo_succession_cases.id", ondelete="CASCADE")
    )
    organization_id: Mapped[str] = mapped_column(String(64))
    person_id: Mapped[str] = mapped_column(String(64))
    display_name: Mapped[str] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(32))
    assigned_revision: Mapped[int] = mapped_column(Integer)
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class DemoGuardianConfirmation(Base):
    __tablename__ = "demo_guardian_confirmations"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    case_id: Mapped[UUID] = mapped_column(
        ForeignKey("demo_succession_cases.id", ondelete="CASCADE")
    )
    organization_id: Mapped[str] = mapped_column(String(64))
    person_id: Mapped[str] = mapped_column(String(64))
    display_name: Mapped[str] = mapped_column(String(120))
    credential_label: Mapped[str] = mapped_column(String(120))
    plan_version: Mapped[int] = mapped_column(Integer)
    guardian_revision: Mapped[int] = mapped_column(Integer)
    snapshot_digest: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(32))
    note: Mapped[str | None] = mapped_column(Text)
    confirmed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class DemoGuardianConfirmationReceipt(Base):
    __tablename__ = "demo_guardian_confirmation_receipts"

    case_id: Mapped[UUID] = mapped_column(
        ForeignKey("demo_succession_cases.id", ondelete="CASCADE"), primary_key=True
    )
    person_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    key: Mapped[str] = mapped_column(String(36), primary_key=True)
    request_digest: Mapped[str] = mapped_column(String(64))
    response_snapshot: Mapped[dict[str, Any]] = mapped_column(JSONB)


class DemoCaseContestation(Base):
    __tablename__ = "demo_case_contestations"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    case_id: Mapped[UUID] = mapped_column(
        ForeignKey("demo_succession_cases.id", ondelete="CASCADE")
    )
    organization_id: Mapped[str] = mapped_column(String(64))
    reason_code: Mapped[str] = mapped_column(String(64))
    description: Mapped[str] = mapped_column(Text)
    opened_by: Mapped[str] = mapped_column(String(64))
    opened_by_name: Mapped[str] = mapped_column(String(120))
    opened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(32))
    resolved_by: Mapped[str | None] = mapped_column(String(64))
    resolved_by_name: Mapped[str | None] = mapped_column(String(120))
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resolution_note: Mapped[str | None] = mapped_column(Text)


class DemoCaseDecision(Base):
    __tablename__ = "demo_case_decisions"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    case_id: Mapped[UUID] = mapped_column(
        ForeignKey("demo_succession_cases.id", ondelete="CASCADE")
    )
    organization_id: Mapped[str] = mapped_column(String(64))
    snapshot_digest: Mapped[str] = mapped_column(String(64))
    policy_id: Mapped[str] = mapped_column(String(64))
    policy_version: Mapped[str] = mapped_column(String(32))
    policy_digest: Mapped[str] = mapped_column(String(64))
    outcome: Mapped[str] = mapped_column(String(32))
    execution_allowed: Mapped[bool] = mapped_column(Boolean)
    reasons: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    challenge_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    evaluated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    settlement_quote_key: Mapped[UUID] = mapped_column(Uuid, server_default=text("gen_random_uuid()"))


class DemoOpsSession(Base):
    __tablename__ = "demo_ops_sessions"

    token_digest: Mapped[str] = mapped_column(String(64), primary_key=True)
    actor_id: Mapped[str] = mapped_column(String(64))
    actor_name: Mapped[str] = mapped_column(String(120))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class DemoSettlementOrder(Base):
    __tablename__ = "demo_settlement_orders"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    case_id: Mapped[UUID] = mapped_column(
        ForeignKey("demo_succession_cases.id", ondelete="CASCADE")
    )
    organization_id: Mapped[str] = mapped_column(String(64))
    beneficiary_id: Mapped[str] = mapped_column(String(64))
    plan_version: Mapped[int] = mapped_column(Integer)
    policy_id: Mapped[str] = mapped_column(String(64))
    policy_version: Mapped[str] = mapped_column(String(32))
    kind: Mapped[str] = mapped_column(String(32))
    destination_label: Mapped[str] = mapped_column(String(160))
    units: Mapped[int] = mapped_column(Integer)
    nav_per_unit: Mapped[int] = mapped_column(Integer)
    holding_days: Mapped[int] = mapped_column(Integer)
    lockup_days: Mapped[int] = mapped_column(Integer)
    gross_amount: Mapped[int] = mapped_column(Integer)
    penalty_bps: Mapped[int] = mapped_column(Integer)
    penalty_amount: Mapped[int] = mapped_column(Integer)
    net_amount: Mapped[int] = mapped_column(Integer)
    currency: Mapped[str] = mapped_column(String(16))
    settlement_mode: Mapped[str] = mapped_column(String(32))
    decision_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("demo_case_decisions.id", name="fk_settlement_order_decision")
    )
    quote_digest: Mapped[str | None] = mapped_column(String(64))
    quote_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    idempotency_key: Mapped[str] = mapped_column(String(36))
    request_digest: Mapped[str] = mapped_column(String(64))
    receipt_snapshot: Mapped[dict[str, Any]] = mapped_column(JSONB)
    settled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class DemoLedgerEntry(Base):
    __tablename__ = "demo_ledger_entries"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    order_id: Mapped[UUID] = mapped_column(
        ForeignKey("demo_settlement_orders.id", ondelete="CASCADE")
    )
    case_id: Mapped[UUID] = mapped_column(
        ForeignKey("demo_succession_cases.id", ondelete="CASCADE")
    )
    account_code: Mapped[str] = mapped_column(String(120))
    asset_code: Mapped[str] = mapped_column(String(32))
    delta: Mapped[int] = mapped_column(Integer)
    balance_after: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class DemoPortfolioAsset(Base):
    __tablename__ = "demo_portfolio_assets"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    plan_id: Mapped[UUID] = mapped_column(
        ForeignKey("demo_plan_sessions.plan_id", ondelete="CASCADE")
    )
    asset_class: Mapped[str] = mapped_column(String(32))
    title: Mapped[str] = mapped_column(String(160))
    custodian: Mapped[str] = mapped_column(String(160))
    jurisdiction: Mapped[str] = mapped_column(String(24))
    succession_regime: Mapped[str] = mapped_column(String(32))
    estimated_value_cents: Mapped[int] = mapped_column(BigInteger)
    currency_code: Mapped[str] = mapped_column(String(12), default="BRL")
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSONB)
    allocations_json: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    leaf_hash: Mapped[str] = mapped_column(String(66))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class DemoVaultHeir(Base):
    __tablename__ = "demo_vault_heirs"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    plan_id: Mapped[UUID] = mapped_column(
        ForeignKey("demo_plan_sessions.plan_id", ondelete="CASCADE")
    )
    heir_id: Mapped[str] = mapped_column(String(64))
    name: Mapped[str] = mapped_column(String(120))
    relationship: Mapped[str] = mapped_column(String(120))
    is_necessary_heir: Mapped[bool] = mapped_column(Boolean, default=False)
    is_minor: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class DemoChainBlock(Base):
    __tablename__ = "demo_chain_blocks"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    plan_id: Mapped[UUID] = mapped_column(
        ForeignKey("demo_plan_sessions.plan_id", ondelete="CASCADE")
    )
    block_number: Mapped[int] = mapped_column(Integer)
    tx_hash: Mapped[str] = mapped_column(String(66))
    block_hash: Mapped[str] = mapped_column(String(66))
    prev_hash: Mapped[str] = mapped_column(String(66))
    merkle_root: Mapped[str] = mapped_column(String(66))
    legal_corpus_root: Mapped[str] = mapped_column(String(66))
    contract_address: Mapped[str] = mapped_column(String(42))
    contract_method: Mapped[str] = mapped_column(String(64))
    event_type: Mapped[str] = mapped_column(String(48))
    status: Mapped[str] = mapped_column(String(24))
    gas_used: Mapped[int] = mapped_column(Integer)
    payload_summary: Mapped[dict[str, Any]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class DemoCustomPolicy(Base):
    __tablename__ = "demo_custom_policies"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    organization_id: Mapped[str] = mapped_column(String(64))
    jurisdiction_code: Mapped[str] = mapped_column(String(16))
    policy_id: Mapped[str] = mapped_column(String(64))
    version: Mapped[str] = mapped_column(String(32))
    definition_json: Mapped[dict[str, Any]] = mapped_column(JSONB)
    digest: Mapped[str] = mapped_column(String(64))
    created_by: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class DemoFxWallet(Base):
    __tablename__ = "demo_fx_wallets"

    wallet_address: Mapped[str] = mapped_column(String(42), primary_key=True)
    owner_label: Mapped[str] = mapped_column(String(140))
    owner_role: Mapped[str] = mapped_column(String(32))
    kyc_status: Mapped[str] = mapped_column(String(24))
    usd_t_balance_cents: Mapped[int] = mapped_column(BigInteger)
    brl_t_balance_cents: Mapped[int] = mapped_column(BigInteger)
    demo_cc_units_balance: Mapped[int] = mapped_column(
        BigInteger, default=0, server_default=text("0")
    )
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class DemoFxOrder(Base):
    __tablename__ = "demo_fx_orders"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    source_settlement_order_id: Mapped[UUID | None] = mapped_column(Uuid)
    maker_wallet: Mapped[str] = mapped_column(
        ForeignKey("demo_fx_wallets.wallet_address", ondelete="RESTRICT")
    )
    taker_wallet: Mapped[str | None] = mapped_column(
        ForeignKey("demo_fx_wallets.wallet_address", ondelete="RESTRICT")
    )
    sell_currency: Mapped[str] = mapped_column(String(16))
    buy_currency: Mapped[str] = mapped_column(String(16))
    sell_amount_cents: Mapped[int] = mapped_column(BigInteger)
    rate_bps: Mapped[int] = mapped_column(Integer)
    buy_amount_cents: Mapped[int] = mapped_column(BigInteger)
    status: Mapped[str] = mapped_column(String(32))
    atomic_tx_hash: Mapped[str | None] = mapped_column(String(66))
    idempotency_key: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    settled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class DemoFxTransfer(Base):
    __tablename__ = "demo_fx_transfers"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    order_id: Mapped[UUID] = mapped_column(
        ForeignKey("demo_fx_orders.id", ondelete="CASCADE")
    )
    wallet_address: Mapped[str] = mapped_column(
        ForeignKey("demo_fx_wallets.wallet_address", ondelete="RESTRICT")
    )
    currency: Mapped[str] = mapped_column(String(16))
    delta_cents: Mapped[int] = mapped_column(BigInteger)
    balance_after_cents: Mapped[int] = mapped_column(BigInteger)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


def connect(database_url: str) -> Engine:
    url = make_url(database_url)
    if url.drivername == "postgresql":
        url = url.set(drivername="postgresql+pg8000")
    if url.drivername != "postgresql+pg8000":
        raise ValueError("DATABASE_URL must use postgresql:// or postgresql+pg8000://")
    return create_engine(url, pool_pre_ping=True, connect_args={"timeout": 5})
