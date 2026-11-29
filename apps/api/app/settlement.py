from datetime import UTC, datetime
from typing import Annotated, Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import (
    DemoAuditEvent,
    DemoLedgerEntry,
    DemoSession,
    DemoSettlementOrder,
    DemoSuccessionCase,
)
from app.decisions import _build_facts
from app.extraction import allocate_units
from app.plans import PlanError, digest, session_plan
from app.policies import (
    CaseStatus,
    DecisionReason,
    PolicyDefinition,
    evaluate_policy_decision,
    parse_case_status,
    resolve_jurisdiction_policy,
)

SettlementKind = Literal["PORTABILITY", "REDEMPTION"]
NAV_PER_UNIT = 10
DEMO_HOLDING_DAYS = 45
DEMO_CURRENCY = "DEMO-USD"
INITIAL_CASH_POOL_BALANCE = 100_000


class SettlementOptionQuote(BaseModel):
    kind: SettlementKind
    units: int
    nav_per_unit: int
    holding_days: int
    lockup_days: int
    lockup_applies: bool
    gross_amount: int
    penalty_bps: int
    penalty_amount: int
    net_amount: int
    currency: str
    summary: str


class LedgerEntryView(BaseModel):
    id: UUID
    account_code: str
    asset_code: str
    delta: int
    balance_after: int
    created_at: datetime


class SettlementReceiptView(BaseModel):
    order_id: UUID
    case_id: UUID
    plan_version: int
    policy_id: str
    policy_version: str
    kind: SettlementKind
    destination_label: str
    units: int
    nav_per_unit: int
    holding_days: int
    lockup_days: int
    gross_amount: int
    penalty_bps: int
    penalty_amount: int
    net_amount: int
    currency: str
    settlement_mode: Literal["SIMULATED_LEDGER"] = "SIMULATED_LEDGER"
    on_chain: Literal[False] = False
    receipt_label: str
    settled_at: datetime
    ledger_entries: list[LedgerEntryView]


class BeneficiarySettlementOverview(BaseModel):
    case_id: UUID
    plan_version: int
    case_status: CaseStatus
    policy_id: str
    policy_version: str
    beneficiary_name: str
    position_label: str
    custodian_location: str
    allocated_bps: int
    allocated_units: int
    stage: Literal["PREVIEW_NOT_AUTHORIZED", "AUTHORIZED_READY", "SETTLED_SIMULATED"]
    execution_allowed: bool
    blocking_reasons: list[DecisionReason]
    challenge_remaining_seconds: int
    quotes: list[SettlementOptionQuote]
    receipt: SettlementReceiptView | None


class ExecuteSettlementCommand(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: SettlementKind
    destination_label: Annotated[str, Field(min_length=4, max_length=160)]


def now() -> datetime:
    return datetime.now(UTC)


def calculate_settlement_quotes(
    *,
    units: int,
    policy: PolicyDefinition,
    holding_days: int = DEMO_HOLDING_DAYS,
    nav_per_unit: int = NAV_PER_UNIT,
) -> list[SettlementOptionQuote]:
    """Pure reproducible calculation matching CONTINUUM_SPEC §12."""
    if units <= 0:
        raise ValueError("units must be positive")
    gross = units * nav_per_unit
    lockup_days = policy.settlement.lockup_days
    lockup_applies = holding_days < lockup_days
    redemption_penalty_bps = (
        policy.settlement.early_redemption_penalty_bps if lockup_applies else 0
    )
    redemption_penalty = (gross * redemption_penalty_bps) // 10000
    redemption_net = gross - redemption_penalty

    return [
        SettlementOptionQuote(
            kind="PORTABILITY",
            units=units,
            nav_per_unit=nav_per_unit,
            holding_days=holding_days,
            lockup_days=lockup_days,
            lockup_applies=False,
            gross_amount=gross,
            penalty_bps=0,
            penalty_amount=0,
            net_amount=gross,
            currency=DEMO_CURRENCY,
            summary=(
                f"Portabilidade integral de {units} cotas para conta elegível sem conversão "
                "de moeda e sem penalidade antecipada."
            ),
        ),
        SettlementOptionQuote(
            kind="REDEMPTION",
            units=units,
            nav_per_unit=nav_per_unit,
            holding_days=holding_days,
            lockup_days=lockup_days,
            lockup_applies=lockup_applies,
            gross_amount=gross,
            penalty_bps=redemption_penalty_bps,
            penalty_amount=redemption_penalty,
            net_amount=redemption_net,
            currency=DEMO_CURRENCY,
            summary=(
                f"Resgate simulado: {units} cotas × {nav_per_unit} {DEMO_CURRENCY} = "
                f"{gross} {DEMO_CURRENCY} bruto; penalidade fictícia de "
                f"{redemption_penalty_bps / 100:.2f}% ({redemption_penalty} {DEMO_CURRENCY}); "
                f"líquido {redemption_net} {DEMO_CURRENCY}."
                if lockup_applies
                else (
                    f"Resgate simulado após carência ({holding_days} ≥ {lockup_days} dias): "
                    f"penalidade zero; líquido {redemption_net} {DEMO_CURRENCY}."
                )
            ),
        ),
    ]


def _load_beneficiary_case(
    db: Session, beneficiary_token: str | None, *, lock: bool = False
) -> DemoSuccessionCase:
    if beneficiary_token is not None and len(beneficiary_token) == 43 and beneficiary_token.isascii():
        query = select(DemoSuccessionCase).where(
            DemoSuccessionCase.beneficiary_session_digest == digest(beneficiary_token),
            DemoSuccessionCase.beneficiary_session_expires_at > now(),
        )
        case = db.scalar(query.with_for_update() if lock else query)
        if case is not None:
            return case
    raise PlanError(401, "BENEFICIARY_SESSION_REQUIRED", "Abra um convite válido.")


def _beneficiary_allocation(
    db: Session, case: DemoSuccessionCase
) -> tuple[str, str, str, int, int]:
    holder = db.scalar(select(DemoSession).where(DemoSession.plan_id == case.plan_id))
    if holder is None:
        raise PlanError(404, "CASE_NOT_FOUND", "Caso indisponível.")
    plan = session_plan(holder)
    version = next((item for item in plan.versions if item.number == case.plan_version), None)
    beneficiary = next(
        (person for person in plan.beneficiaries if person.id == case.beneficiary_id), None
    )
    allocation = (
        next(
            (item for item in version.allocations if item.beneficiary_id == case.beneficiary_id),
            None,
        )
        if version is not None
        else None
    )
    if version is None or beneficiary is None or allocation is None:
        raise PlanError(404, "ALLOCATION_NOT_FOUND", "Alocação indisponível.")
    unit_map = allocate_units(plan.position.units, version.allocations)
    return (
        beneficiary.name,
        plan.position.label,
        plan.position.custodian_location,
        allocation.bps,
        unit_map[beneficiary.id],
    )


def _receipt_from_order(db: Session, order: DemoSettlementOrder) -> SettlementReceiptView:
    entries = list(
        db.scalars(
            select(DemoLedgerEntry)
            .where(DemoLedgerEntry.order_id == order.id)
            .order_by(DemoLedgerEntry.created_at.asc(), DemoLedgerEntry.account_code.asc())
        )
    )
    return SettlementReceiptView(
        order_id=order.id,
        case_id=order.case_id,
        plan_version=order.plan_version,
        policy_id=order.policy_id,
        policy_version=order.policy_version,
        kind="PORTABILITY" if order.kind == "PORTABILITY" else "REDEMPTION",
        destination_label=order.destination_label,
        units=order.units,
        nav_per_unit=order.nav_per_unit,
        holding_days=order.holding_days,
        lockup_days=order.lockup_days,
        gross_amount=order.gross_amount,
        penalty_bps=order.penalty_bps,
        penalty_amount=order.penalty_amount,
        net_amount=order.net_amount,
        currency=order.currency,
        settlement_mode="SIMULATED_LEDGER",
        on_chain=False,
        receipt_label=(
            "Liquidação simulada · Livro-razão de demonstração "
            "(sem dinheiro real nem transação on-chain)"
        ),
        settled_at=order.settled_at,
        ledger_entries=[
            LedgerEntryView(
                id=entry.id,
                account_code=entry.account_code,
                asset_code=entry.asset_code,
                delta=entry.delta,
                balance_after=entry.balance_after,
                created_at=entry.created_at,
            )
            for entry in entries
        ],
    )


def read_beneficiary_settlement(
    db: Session, beneficiary_token: str | None
) -> BeneficiarySettlementOverview:
    case = _load_beneficiary_case(db, beneficiary_token)
    if case.evidences_verified_at is None:
        raise PlanError(
            409,
            "EVIDENCES_NOT_VERIFIED",
            "Sua identidade e vínculo ainda estão em conferência; a prévia só abre após aceite.",
        )

    policy = resolve_jurisdiction_policy(
        case.structure_jurisdiction, case.beneficiary_jurisdiction
    )
    if policy is None:
        raise PlanError(
            409,
            "UNKNOWN_JURISDICTION_PAIR",
            "Jurisdição não configurada; simulação indisponível sem revisão humana.",
        )

    beneficiary_name, position_label, custodian_location, bps, units = _beneficiary_allocation(
        db, case
    )
    quotes = calculate_settlement_quotes(units=units, policy=policy)
    facts = _build_facts(db, case)
    evaluation = evaluate_policy_decision(facts, now())

    existing_order = db.scalar(
        select(DemoSettlementOrder).where(
            DemoSettlementOrder.case_id == case.id,
            DemoSettlementOrder.beneficiary_id == case.beneficiary_id,
        )
    )
    receipt = _receipt_from_order(db, existing_order) if existing_order is not None else None

    stage: Literal["PREVIEW_NOT_AUTHORIZED", "AUTHORIZED_READY", "SETTLED_SIMULATED"]
    if receipt is not None:
        stage = "SETTLED_SIMULATED"
    elif evaluation.execution_allowed:
        stage = "AUTHORIZED_READY"
    else:
        stage = "PREVIEW_NOT_AUTHORIZED"

    return BeneficiarySettlementOverview(
        case_id=case.id,
        plan_version=case.plan_version,
        case_status=parse_case_status(case.case_status),
        policy_id=policy.policy_id,
        policy_version=policy.version,
        beneficiary_name=beneficiary_name,
        position_label=position_label,
        custodian_location=custodian_location,
        allocated_bps=bps,
        allocated_units=units,
        stage=stage,
        execution_allowed=evaluation.execution_allowed and receipt is None,
        blocking_reasons=evaluation.reasons,
        challenge_remaining_seconds=evaluation.challenge_remaining_seconds,
        quotes=quotes,
        receipt=receipt,
    )


def execute_simulated_settlement(
    db: Session,
    beneficiary_token: str | None,
    key: UUID,
    command: ExecuteSettlementCommand,
) -> SettlementReceiptView:
    case = _load_beneficiary_case(db, beneficiary_token, lock=True)
    if case.evidences_verified_at is None:
        raise PlanError(
            409,
            "EVIDENCES_NOT_VERIFIED",
            "Evidências ainda não verificadas; liquidação bloqueada.",
        )

    command_digest = digest(command.model_dump_json())
    existing_order = db.scalar(
        select(DemoSettlementOrder).where(
            DemoSettlementOrder.case_id == case.id,
            DemoSettlementOrder.beneficiary_id == case.beneficiary_id,
        )
    )
    if existing_order is not None:
        if existing_order.idempotency_key == str(key):
            if existing_order.request_digest != command_digest:
                raise PlanError(
                    409,
                    "IDEMPOTENCY_CONFLICT",
                    "Chave idempotente já usada com outra opção de liquidação.",
                )
            return SettlementReceiptView.model_validate(existing_order.receipt_snapshot)
        raise PlanError(
            409,
            "ALLOCATION_ALREADY_SETTLED",
            "Esta alocação já foi liquidada na simulação; reenvios não movimentam saldo novamente.",
        )

    timestamp = now()
    facts = _build_facts(db, case)
    evaluation = evaluate_policy_decision(facts, timestamp)
    if not evaluation.execution_allowed or evaluation.policy is None:
        reason_codes = ", ".join(item.code for item in evaluation.reasons) or "NOT_AUTHORIZED"
        raise PlanError(
            409,
            "CASE_NOT_AUTHORIZED",
            "Caso não autorizado ou bloqueado; nenhuma movimentação simulada foi executada.",
            reasons=reason_codes,
        )

    policy = evaluation.policy
    _, _, _, _, units = _beneficiary_allocation(db, case)
    quotes = calculate_settlement_quotes(units=units, policy=policy)
    selected = next(item for item in quotes if item.kind == command.kind)

    order_id = uuid4()
    destination = command.destination_label.strip()
    entries: list[DemoLedgerEntry] = []

    if command.kind == "PORTABILITY":
        entries = [
            DemoLedgerEntry(
                id=uuid4(),
                order_id=order_id,
                case_id=case.id,
                account_code="HOLDER_RESERVED_SHARES",
                asset_code="DEMO-CC",
                delta=-selected.units,
                balance_after=0,
                created_at=timestamp,
            ),
            DemoLedgerEntry(
                id=uuid4(),
                order_id=order_id,
                case_id=case.id,
                account_code=f"BENEFICIARY_SHARES:{case.beneficiary_id}",
                asset_code="DEMO-CC",
                delta=selected.units,
                balance_after=selected.units,
                created_at=timestamp,
            ),
        ]
    else:
        entries = [
            DemoLedgerEntry(
                id=uuid4(),
                order_id=order_id,
                case_id=case.id,
                account_code="HOLDER_RESERVED_SHARES",
                asset_code="DEMO-CC",
                delta=-selected.units,
                balance_after=0,
                created_at=timestamp,
            ),
            DemoLedgerEntry(
                id=uuid4(),
                order_id=order_id,
                case_id=case.id,
                account_code="DEMO_CASH_POOL",
                asset_code=DEMO_CURRENCY,
                delta=-selected.gross_amount,
                balance_after=INITIAL_CASH_POOL_BALANCE - selected.gross_amount,
                created_at=timestamp,
            ),
            DemoLedgerEntry(
                id=uuid4(),
                order_id=order_id,
                case_id=case.id,
                account_code=f"BENEFICIARY_CASH:{case.beneficiary_id}",
                asset_code=DEMO_CURRENCY,
                delta=selected.net_amount,
                balance_after=selected.net_amount,
                created_at=timestamp,
            ),
        ]
        if selected.penalty_amount > 0:
            entries.append(
                DemoLedgerEntry(
                    id=uuid4(),
                    order_id=order_id,
                    case_id=case.id,
                    account_code="PENALTY_RESERVE_POOL",
                    asset_code=DEMO_CURRENCY,
                    delta=selected.penalty_amount,
                    balance_after=selected.penalty_amount,
                    created_at=timestamp,
                )
            )

    receipt = SettlementReceiptView(
        order_id=order_id,
        case_id=case.id,
        plan_version=case.plan_version,
        policy_id=policy.policy_id,
        policy_version=policy.version,
        kind=command.kind,
        destination_label=destination,
        units=selected.units,
        nav_per_unit=selected.nav_per_unit,
        holding_days=selected.holding_days,
        lockup_days=selected.lockup_days,
        gross_amount=selected.gross_amount,
        penalty_bps=selected.penalty_bps,
        penalty_amount=selected.penalty_amount,
        net_amount=selected.net_amount,
        currency=selected.currency,
        settlement_mode="SIMULATED_LEDGER",
        on_chain=False,
        receipt_label=(
            "Liquidação simulada · Livro-razão de demonstração "
            "(sem dinheiro real nem transação on-chain)"
        ),
        settled_at=timestamp,
        ledger_entries=[
            LedgerEntryView(
                id=entry.id,
                account_code=entry.account_code,
                asset_code=entry.asset_code,
                delta=entry.delta,
                balance_after=entry.balance_after,
                created_at=entry.created_at,
            )
            for entry in entries
        ],
    )

    order = DemoSettlementOrder(
        id=order_id,
        case_id=case.id,
        organization_id=case.organization_id,
        beneficiary_id=case.beneficiary_id,
        plan_version=case.plan_version,
        policy_id=policy.policy_id,
        policy_version=policy.version,
        kind=command.kind,
        destination_label=destination,
        units=selected.units,
        nav_per_unit=selected.nav_per_unit,
        holding_days=selected.holding_days,
        lockup_days=selected.lockup_days,
        gross_amount=selected.gross_amount,
        penalty_bps=selected.penalty_bps,
        penalty_amount=selected.penalty_amount,
        net_amount=selected.net_amount,
        currency=selected.currency,
        settlement_mode="SIMULATED_LEDGER",
        idempotency_key=str(key),
        request_digest=command_digest,
        receipt_snapshot=receipt.model_dump(mode="json"),
        settled_at=timestamp,
    )
    db.add(order)
    db.flush()
    for entry in entries:
        db.add(entry)

    case.case_status = "AUTHORIZED"
    db.add(
        DemoAuditEvent(
            id=uuid4(),
            organization_id=case.organization_id,
            case_id=case.id,
            actor_id=f"beneficiary:{case.beneficiary_id}",
            actor_role="BENEFICIARY",
            action=f"SIMULATED_SETTLEMENT_{command.kind}",
            previous_state="AUTHORIZED",
            new_state="SETTLED_SIMULATED",
            policy_version=f"{policy.policy_id}@{policy.version}",
            correlation_id=str(uuid4()),
            created_at=timestamp,
        )
    )
    return receipt
