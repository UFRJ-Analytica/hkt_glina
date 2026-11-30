"""Declarative versioned policy registry — add new jurisdictions (e.g. Country C) without code changes."""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime, timedelta
from secrets import token_urlsafe
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import (
    DemoAuditEvent,
    DemoCaseDecision,
    DemoCaseGuardian,
    DemoCustomPolicy,
    DemoGuardianConfirmation,
    DemoSession,
    DemoSuccessionCase,
)
from app.evidence import attach_synthetic_evidences
from app.guardians import (
    DEFAULT_FAMILY_A_GUARDIANS,
    compute_guardian_snapshot_digest,
)
from app.plans import PlanError, digest
from app.policies import (
    POLICY_A_V1,
    POLICY_B_V1,
    CaseStatus,
    DecisionOutcome,
    DecisionReason,
    MinorPolicyRule,
    PolicyDefinition,
    PolicyEvaluationFacts,
    SettlementPolicyRule,
    evaluate_policy_decision,
)
from app.schemas import Allocation, Beneficiary, Plan, Position, Version

DEFAULT_ORG_ID = "org_continuum_br"
_CODE_RE = re.compile(r"^[A-Z0-9_-]{1,16}$")
_POLICY_ID_RE = re.compile(r"^[A-Z0-9_-]{3,48}$")
_SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")


class CreateCustomPolicyCommand(BaseModel):
    model_config = ConfigDict(extra="forbid")

    jurisdiction_code: str = Field(min_length=1, max_length=16)
    policy_id: str = Field(min_length=3, max_length=48)
    version: str = Field(default="1.0.0", max_length=32)
    display_name: str = Field(min_length=4, max_length=120)
    summary: str = Field(min_length=10, max_length=500)
    guardian_eligible_count: int = Field(default=3, ge=2, le=5)
    guardian_threshold: int = Field(default=2, ge=1, le=5)
    analyst_review_required: bool = True
    challenge_period_seconds: int = Field(default=90, ge=0, le=86400)
    minor_representative_required: bool = True
    minor_additional_review_required: bool = True
    portability_allowed: bool = True
    redemption_allowed: bool = True
    lockup_days: int = Field(default=120, ge=0, le=3650)
    early_redemption_penalty_bps: int = Field(default=300, ge=0, le=2500)

    @field_validator("jurisdiction_code")
    @classmethod
    def _validate_jurisdiction(cls, value: str) -> str:
        clean = value.strip().upper()
        if not _CODE_RE.match(clean):
            raise ValueError("Código de jurisdição deve usar letras maiúsculas, números ou hífen.")
        if clean in {"A", "B"}:
            raise ValueError("Jurisdições A e B são imutáveis; informe uma nova jurisdição (ex.: C, D, EU-SIM).")
        return clean

    @field_validator("policy_id")
    @classmethod
    def _validate_policy_id(cls, value: str) -> str:
        clean = value.strip().upper()
        if not _POLICY_ID_RE.match(clean):
            raise ValueError("policy_id inválido (ex.: C-SUCCESSION).")
        return clean

    @field_validator("version")
    @classmethod
    def _validate_version(cls, value: str) -> str:
        clean = value.strip()
        if not _SEMVER_RE.match(clean):
            raise ValueError("Versão deve seguir SemVer (ex.: 1.0.0).")
        return clean


class CustomPolicyRecordView(BaseModel):
    id: UUID | None
    source: str
    jurisdiction_code: str
    policy: PolicyDefinition
    created_by: str
    created_at: datetime | None


class CustomPolicyCatalogView(BaseModel):
    builtin_policies: list[CustomPolicyRecordView]
    custom_policies: list[CustomPolicyRecordView]
    suggested_country_c_template: CreateCustomPolicyCommand


class SimulatePolicyCommand(BaseModel):
    model_config = ConfigDict(extra="forbid")

    policy_id: str = Field(min_length=3, max_length=64)
    version: str = Field(default="1.0.0", max_length=32)
    evidences_accepted: int = Field(default=3, ge=0, le=5)
    distinct_guardians_confirmed: int = Field(default=2, ge=0, le=5)
    analyst_review_approved: bool = False
    has_minor: bool = False
    minor_representative_approved: bool = False
    open_contestations: int = Field(default=0, ge=0, le=5)
    plan_revoked: bool = False
    challenge_window_elapsed: bool = True


class PolicySimulationComparisonRow(BaseModel):
    policy_id: str
    version: str
    display_name: str
    source: str
    outcome: DecisionOutcome
    execution_allowed: bool
    recommended_case_status: CaseStatus
    reasons: list[DecisionReason]
    next_steps: list[str]
    penalty_bps: int
    lockup_days: int
    challenge_period_seconds: int


class SimulatePolicyComparisonView(BaseModel):
    target_policy_id: str
    evaluated_at: datetime
    comparisons: list[PolicySimulationComparisonRow]


def _seal_policy(policy: PolicyDefinition) -> PolicyDefinition:
    canonical = json.dumps(
        policy.model_dump(mode="json", exclude={"digest"}),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return policy.model_copy(update={"digest": digest(canonical)})


def _suggested_c_template() -> CreateCustomPolicyCommand:
    return CreateCustomPolicyCommand(
        jurisdiction_code="C",
        policy_id="C-SUCCESSION",
        version="1.0.0",
        display_name="Jurisdição fictícia C (Unanimidade 3/3) — v1.0.0",
        summary=(
            "Nova jurisdição C carregada declarativamente sem reprogramar: exige unanimidade de 3/3 "
            "guardiões distintos, revisão final de analista, janela de 90 s e penalidade de 3% (300 bps)."
        ),
        guardian_eligible_count=3,
        guardian_threshold=3,
        analyst_review_required=True,
        challenge_period_seconds=90,
        minor_representative_required=True,
        minor_additional_review_required=True,
        portability_allowed=True,
        redemption_allowed=True,
        lockup_days=120,
        early_redemption_penalty_bps=300,
    )


def list_custom_policies(
    db: Session, *, organization_id: str = DEFAULT_ORG_ID
) -> CustomPolicyCatalogView:
    rows = list(
        db.scalars(
            select(DemoCustomPolicy)
            .where(DemoCustomPolicy.organization_id == organization_id)
            .order_by(DemoCustomPolicy.created_at.desc())
        )
    )
    builtins = [
        CustomPolicyRecordView(
            id=None,
            source="BUILTIN_IMMUTABLE",
            jurisdiction_code="A",
            policy=POLICY_A_V1,
            created_by="system",
            created_at=None,
        ),
        CustomPolicyRecordView(
            id=None,
            source="BUILTIN_IMMUTABLE",
            jurisdiction_code="B",
            policy=POLICY_B_V1,
            created_by="system",
            created_at=None,
        ),
    ]
    customs = [
        CustomPolicyRecordView(
            id=row.id,
            source="DECLARATIVE_DB",
            jurisdiction_code=row.jurisdiction_code,
            policy=PolicyDefinition.model_validate(row.definition_json),
            created_by=row.created_by,
            created_at=row.created_at,
        )
        for row in rows
    ]
    return CustomPolicyCatalogView(
        builtin_policies=builtins,
        custom_policies=customs,
        suggested_country_c_template=_suggested_c_template(),
    )


def register_custom_policy(
    db: Session,
    command: CreateCustomPolicyCommand,
    *,
    organization_id: str = DEFAULT_ORG_ID,
    actor_id: str = "demo_policy_admin",
) -> CustomPolicyRecordView:
    if command.guardian_threshold > command.guardian_eligible_count:
        raise PlanError(
            422,
            "INVALID_THRESHOLD",
            "O quórum de guardiões não pode superar o número de guardiões elegíveis.",
        )

    existing = db.scalar(
        select(DemoCustomPolicy.id).where(
            DemoCustomPolicy.organization_id == organization_id,
            DemoCustomPolicy.policy_id == command.policy_id,
            DemoCustomPolicy.version == command.version,
        )
    )
    if existing is not None:
        raise PlanError(
            409,
            "POLICY_VERSION_IMMUTABLE",
            f"A política {command.policy_id}@{command.version} já existe e é imutável. Publique uma nova versão.",
        )

    required_evidence = ["EVENT_NOTICE", "RELATIONSHIP", "CUSTODIAN_STATEMENT"]
    if command.analyst_review_required:
        required_evidence.append("ANALYST_REVIEW")

    definition = _seal_policy(
        PolicyDefinition(
            policy_id=command.policy_id,
            version=command.version,
            display_name=command.display_name.strip(),
            summary=command.summary.strip(),
            required_evidence=required_evidence,
            guardian_eligible_count=command.guardian_eligible_count,
            guardian_threshold=command.guardian_threshold,
            analyst_review_required=command.analyst_review_required,
            challenge_period_seconds=command.challenge_period_seconds,
            minor=MinorPolicyRule(
                representative_required=command.minor_representative_required,
                additional_review_required=command.minor_additional_review_required,
                direct_receipt_allowed=False,
            ),
            settlement=SettlementPolicyRule(
                portability_allowed=command.portability_allowed,
                redemption_allowed=command.redemption_allowed,
                lockup_days=command.lockup_days,
                early_redemption_penalty_bps=command.early_redemption_penalty_bps,
            ),
        )
    )

    now = datetime.now(UTC)
    row = DemoCustomPolicy(
        id=uuid4(),
        organization_id=organization_id,
        jurisdiction_code=command.jurisdiction_code,
        policy_id=definition.policy_id,
        version=definition.version,
        definition_json=definition.model_dump(mode="json"),
        digest=definition.digest,
        created_by=actor_id,
        created_at=now,
    )
    db.add(row)
    db.flush()

    return CustomPolicyRecordView(
        id=row.id,
        source="DECLARATIVE_DB",
        jurisdiction_code=row.jurisdiction_code,
        policy=definition,
        created_by=row.created_by,
        created_at=row.created_at,
    )


def simulate_policy_comparison(
    db: Session,
    command: SimulatePolicyCommand,
    *,
    organization_id: str = DEFAULT_ORG_ID,
) -> SimulatePolicyComparisonView:
    now = datetime.now(UTC)
    target_row = db.scalar(
        select(DemoCustomPolicy).where(
            DemoCustomPolicy.organization_id == organization_id,
            DemoCustomPolicy.policy_id == command.policy_id.strip().upper(),
            DemoCustomPolicy.version == command.version.strip(),
        )
    )
    candidates: list[tuple[str, str, PolicyDefinition]] = [
        ("A", "BUILTIN_IMMUTABLE", POLICY_A_V1),
        ("B", "BUILTIN_IMMUTABLE", POLICY_B_V1),
    ]
    if target_row is not None:
        candidates.append(
            (
                target_row.jurisdiction_code,
                "DECLARATIVE_DB",
                PolicyDefinition.model_validate(target_row.definition_json),
            )
        )
    elif command.policy_id.strip().upper() not in {POLICY_A_V1.policy_id, POLICY_B_V1.policy_id}:
        raise PlanError(
            404,
            "CUSTOM_POLICY_NOT_FOUND",
            f"Política {command.policy_id}@{command.version} não encontrada. Cadastre-a antes de simular.",
        )

    rows: list[PolicySimulationComparisonRow] = []
    for jur_code, source, policy_def in candidates:
        challenge_until = now if command.challenge_window_elapsed else None
        facts = PolicyEvaluationFacts(
            structure_jurisdiction=jur_code,
            beneficiary_jurisdiction=jur_code,
            evidences_accepted=command.evidences_accepted,
            evidences_required=3,
            distinct_guardians_confirmed=command.distinct_guardians_confirmed,
            analyst_review_approved=command.analyst_review_approved,
            has_minor=command.has_minor,
            minor_representative_approved=command.minor_representative_approved,
            open_contestations=command.open_contestations,
            upheld_contestations=0,
            plan_revoked=command.plan_revoked,
            challenge_started_at=now if command.challenge_window_elapsed else None,
            challenge_until=challenge_until,
        )
        result = evaluate_policy_decision(facts, now, policy_override=policy_def)
        rows.append(
            PolicySimulationComparisonRow(
                policy_id=policy_def.policy_id,
                version=policy_def.version,
                display_name=policy_def.display_name,
                source=source,
                outcome=result.outcome,
                execution_allowed=result.execution_allowed,
                recommended_case_status=result.recommended_case_status,
                reasons=result.reasons,
                next_steps=result.next_steps,
                penalty_bps=policy_def.settlement.early_redemption_penalty_bps,
                lockup_days=policy_def.settlement.lockup_days,
                challenge_period_seconds=policy_def.challenge_period_seconds,
            )
        )

    return SimulatePolicyComparisonView(
        target_policy_id=command.policy_id.strip().upper(),
        evaluated_at=now,
        comparisons=rows,
    )


class OpenCustomPolicyCaseCommand(BaseModel):
    model_config = ConfigDict(extra="forbid")

    policy_id: str = Field(min_length=3, max_length=64)
    version: str = Field(default="1.0.0", max_length=32)


class OpenedCustomCaseView(BaseModel):
    case_id: UUID
    jurisdiction_code: str
    policy_id: str
    policy_version: str
    holder_name: str
    case_status: CaseStatus
    outcome: DecisionOutcome
    reasons: list[DecisionReason]


def open_custom_policy_case(
    db: Session,
    command: OpenCustomPolicyCaseCommand,
    *,
    organization_id: str = DEFAULT_ORG_ID,
) -> OpenedCustomCaseView:
    """Create a real succession case in the Analyst queue using a declarative custom policy (e.g. Country C)."""
    row = db.scalar(
        select(DemoCustomPolicy).where(
            DemoCustomPolicy.organization_id == organization_id,
            DemoCustomPolicy.policy_id == command.policy_id.strip().upper(),
            DemoCustomPolicy.version == command.version.strip(),
        )
    )
    if row is None:
        raise PlanError(
            404,
            "CUSTOM_POLICY_NOT_FOUND",
            f"Política {command.policy_id}@{command.version} não encontrada. Publique a jurisdição antes de abrir um caso real.",
        )

    policy_def = PolicyDefinition.model_validate(row.definition_json)
    timestamp = datetime.now(UTC)
    plan_id = uuid4()
    case_id = uuid4()
    holder_name = f"Ricardo Mendes · Caso País {row.jurisdiction_code}"

    plan = Plan(
        plan_id=plan_id,
        holder_name=holder_name,
        position=Position(
            label=f"Cotas Internacionais ({row.jurisdiction_code})",
            custodian_location=f"Custódia Fictícia {row.jurisdiction_code}",
            units=1000,
        ),
        beneficiaries=[
            Beneficiary(id="ben_lucas_c", name="Lucas Mendes"),
            Beneficiary(id="ben_julia_c", name="Júlia Mendes"),
        ],
        versions=[
            Version(
                number=1,
                status="ACTIVE",
                allocations=[
                    Allocation(beneficiary_id="ben_lucas_c", bps=6000),
                    Allocation(beneficiary_id="ben_julia_c", bps=4000),
                ],
            )
        ],
        revision=1,
    )
    db.add(
        DemoSession(
            token_digest=digest(token_urlsafe(32)),
            plan_id=plan_id,
            expires_at=timestamp + timedelta(days=30),
            revision=1,
            snapshot=plan.model_dump(mode="json", exclude={"plan_id"}),
        )
    )
    db.flush()

    snapshot_digest = compute_guardian_snapshot_digest(
        case_id=case_id,
        plan_version=1,
        guardian_revision=1,
        active_person_ids=[pid for pid, _ in DEFAULT_FAMILY_A_GUARDIANS],
    )
    case = DemoSuccessionCase(
        id=case_id,
        plan_id=plan_id,
        organization_id=organization_id,
        case_status="REVIEWING",
        evidences_verified_at=timestamp,
        guardian_revision=1,
        guardian_snapshot_digest=snapshot_digest,
        guardian_quorum_reached_at=timestamp,
        family_code=row.jurisdiction_code,
        structure_jurisdiction=row.jurisdiction_code,
        beneficiary_jurisdiction=row.jurisdiction_code,
        policy_id=policy_def.policy_id,
        policy_version=policy_def.version,
        has_minor=False,
        plan_version=1,
        plan_revision=1,
        beneficiary_id="ben_lucas_c",
        report_key=uuid4(),
        invitation_digest=digest(token_urlsafe(32)),
        invitation_expires_at=timestamp + timedelta(days=30),
        reported_at=timestamp,
    )
    db.add(case)
    db.flush()

    evidences = attach_synthetic_evidences(db, case, plan, timestamp)
    for ev in evidences:
        ev.extraction_status = "EXTRACTED"
        ev.review_status = "ACCEPTED"
        ev.reviewed_by = "analyst_clara"
        ev.reviewed_by_name = "Clara Nogueira · Conferência inicial"
        ev.reviewed_at = timestamp
        ev.review_note = "Evidência sintética conferida para caso declarativo."
        ev.revision = 2

    for person_id, display_name in DEFAULT_FAMILY_A_GUARDIANS:
        db.add(
            DemoCaseGuardian(
                id=uuid4(),
                case_id=case.id,
                organization_id=organization_id,
                person_id=person_id,
                display_name=display_name,
                status="ACTIVE",
                assigned_revision=1,
                assigned_at=timestamp,
            )
        )
    # Seed 2 distinct guardian confirmations so 3/3 policies demonstrably wait for the 3rd guardian!
    for person_id, display_name in DEFAULT_FAMILY_A_GUARDIANS[:2]:
        db.add(
            DemoGuardianConfirmation(
                id=uuid4(),
                case_id=case.id,
                organization_id=organization_id,
                person_id=person_id,
                display_name=display_name,
                credential_label=f"Credencial demo · {person_id}",
                plan_version=1,
                guardian_revision=1,
                snapshot_digest=snapshot_digest,
                status="ACTIVE",
                note="Confirmação independente registrada no caso declarativo.",
                confirmed_at=timestamp,
            )
        )

    facts = PolicyEvaluationFacts(
        structure_jurisdiction=row.jurisdiction_code,
        beneficiary_jurisdiction=row.jurisdiction_code,
        evidences_accepted=3,
        evidences_required=3,
        distinct_guardians_confirmed=2,
        analyst_review_approved=False,
        has_minor=False,
        minor_representative_approved=False,
        open_contestations=0,
        upheld_contestations=0,
        plan_revoked=False,
        challenge_started_at=None,
        challenge_until=None,
    )
    evaluation = evaluate_policy_decision(facts, timestamp, policy_override=policy_def)
    case.case_status = evaluation.recommended_case_status
    if evaluation.should_start_challenge_window and evaluation.computed_challenge_until:
        case.challenge_started_at = timestamp
        case.challenge_until = evaluation.computed_challenge_until

    db.add(
        DemoCaseDecision(
            id=uuid4(),
            case_id=case.id,
            organization_id=organization_id,
            snapshot_digest=snapshot_digest,
            policy_id=policy_def.policy_id,
            policy_version=policy_def.version,
            policy_digest=policy_def.digest,
            outcome=evaluation.outcome,
            execution_allowed=evaluation.execution_allowed,
            reasons=[r.model_dump(mode="json") for r in evaluation.reasons],
            challenge_until=evaluation.computed_challenge_until,
            evaluated_at=timestamp,
        )
    )
    db.add(
        DemoAuditEvent(
            id=uuid4(),
            organization_id=organization_id,
            case_id=case.id,
            actor_id="declarative_policy_engine",
            actor_role="SYSTEM",
            action="CUSTOM_POLICY_CASE_OPENED",
            previous_state="NONE",
            new_state=case.case_status,
            policy_version=f"{policy_def.policy_id}@{policy_def.version}",
            correlation_id=str(uuid4()),
            created_at=timestamp,
        )
    )
    db.flush()

    return OpenedCustomCaseView(
        case_id=case.id,
        jurisdiction_code=row.jurisdiction_code,
        policy_id=policy_def.policy_id,
        policy_version=policy_def.version,
        holder_name=holder_name,
        case_status=evaluation.recommended_case_status,
        outcome=evaluation.outcome,
        reasons=evaluation.reasons,
    )
