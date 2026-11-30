from datetime import UTC, datetime, timedelta
from secrets import token_urlsafe
from typing import Annotated, Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai_explainer import DecisionExplanationView, explain_case_decision
from app.db import (
    DemoAuditEvent,
    DemoCaseContestation,
    DemoCaseDecision,
    DemoCaseEvidence,
    DemoCaseGuardian,
    DemoCustomPolicy,
    DemoGuardianConfirmation,
    DemoSession,
    DemoSuccessionCase,
)
from app.evidence import (
    AuditEventView,
    attach_synthetic_evidences,
    load_analyst_session,
)
from app.extraction import REQUIRED_DOCUMENT_TYPES
from app.guardians import (
    QuorumSnapshotInput,
    compute_guardian_snapshot_digest,
    evaluate_guardian_quorum,
)
from app.plans import PlanError, digest, session_plan
from app.policies import (
    JURISDICTION_MATRIX,
    POLICY_A_V1,
    POLICY_B_V1,
    CaseStatus,
    DecisionOutcome,
    DecisionReason,
    JurisdictionMatrixEntry,
    PolicyDefinition,
    PolicyEvaluationFacts,
    evaluate_policy_decision,
    parse_case_status,
)
from app.schemas import Allocation, Beneficiary, Plan, Position, Version


class PolicyCatalogView(BaseModel):
    fictional_disclaimer: str
    policies: list[PolicyDefinition]
    jurisdiction_matrix: list[JurisdictionMatrixEntry]


class ApproveMinorRepresentationCommand(BaseModel):
    model_config = ConfigDict(extra="forbid")
    representative_name: Annotated[str, Field(min_length=3, max_length=120)]
    direct_receipt_requested: bool = False
    note: Annotated[str | None, Field(max_length=500)] = None


class AnalystFinalReviewCommand(BaseModel):
    model_config = ConfigDict(extra="forbid")
    note: Annotated[str, Field(min_length=5, max_length=600)]


class OpenContestationCommand(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reason_code: Literal[
        "BENEFICIARY_DISPUTE",
        "DOCUMENT_INCONSISTENCY",
        "JURISDICTION_CONFLICT",
        "MINOR_PROTECTION",
    ]
    description: Annotated[str, Field(min_length=5, max_length=600)]


class ResolveContestationCommand(BaseModel):
    model_config = ConfigDict(extra="forbid")
    resolution: Literal["DISMISSED", "UPHELD"]
    resolution_note: Annotated[str, Field(min_length=5, max_length=600)]


class RevokeCaseCommand(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reason: Annotated[str, Field(min_length=5, max_length=600)]


class ContestationView(BaseModel):
    id: UUID
    reason_code: str
    description: str
    opened_by: str
    opened_by_name: str
    opened_at: datetime
    status: Literal["OPEN", "DISMISSED", "UPHELD"]
    resolved_by: str | None
    resolved_by_name: str | None
    resolved_at: datetime | None
    resolution_note: str | None
    can_current_actor_resolve: bool


class DecisionView(BaseModel):
    policy_id: str
    policy_version: str
    policy_digest: str
    fictional: Literal[True] = True
    outcome: DecisionOutcome
    execution_allowed: bool
    reasons: list[DecisionReason]
    next_steps: list[str]
    evaluated_at: datetime
    challenge_until: datetime | None
    challenge_remaining_seconds: int


class MinorProtectionView(BaseModel):
    has_minor: bool
    minor_beneficiary_name: str | None
    direct_receipt_allowed: bool
    representative_required: bool
    representative_name: str | None
    approved_by: str | None
    approved_at: datetime | None


class AnalystFinalReviewView(BaseModel):
    required_by_policy: bool
    approved: bool
    approved_by: str | None
    approved_by_name: str | None
    approved_at: datetime | None
    note: str | None


class CaseGovernanceView(BaseModel):
    case_id: UUID
    organization_id: str
    family_code: str
    holder_name: str
    plan_version: int
    case_status: CaseStatus
    structure_jurisdiction: str
    beneficiary_jurisdiction: str
    policy: PolicyDefinition | None
    evidences_accepted: int
    evidences_required: int
    distinct_guardians_confirmed: int
    guardian_threshold: int
    minor_protection: MinorProtectionView
    analyst_final_review: AnalystFinalReviewView
    revoked: bool
    revoked_by: str | None
    revoked_at: datetime | None
    revocation_reason: str | None
    contestations: list[ContestationView]
    decision: DecisionView
    audit_events: list[AuditEventView]


def now() -> datetime:
    return datetime.now(UTC)


def get_policy_catalog() -> PolicyCatalogView:
    return PolicyCatalogView(
        fictional_disclaimer=(
            "As regras A e B são convenções didáticas fictícias do laboratório e não representam "
            "legislação sucessória real de nenhum país."
        ),
        policies=[POLICY_A_V1, POLICY_B_V1],
        jurisdiction_matrix=list(JURISDICTION_MATRIX),
    )


def _policy_tag(case: DemoSuccessionCase) -> str:
    return f"{case.policy_id}@{case.policy_version}"


def _build_facts(db: Session, case: DemoSuccessionCase) -> PolicyEvaluationFacts:
    evidences = list(
        db.scalars(select(DemoCaseEvidence).where(DemoCaseEvidence.case_id == case.id))
    )
    accepted_types = {
        item.document_type
        for item in evidences
        if item.document_type in REQUIRED_DOCUMENT_TYPES and item.review_status == "ACCEPTED"
    }
    guardians = list(
        db.scalars(
            select(DemoCaseGuardian).where(
                DemoCaseGuardian.case_id == case.id, DemoCaseGuardian.status == "ACTIVE"
            )
        )
    )
    confirmations = list(
        db.scalars(
            select(DemoGuardianConfirmation).where(DemoGuardianConfirmation.case_id == case.id)
        )
    )
    quorum = evaluate_guardian_quorum(
        active_guardian_person_ids={item.person_id for item in guardians},
        confirmations=[
            QuorumSnapshotInput(
                person_id=item.person_id,
                snapshot_digest=item.snapshot_digest,
                status="ACTIVE" if item.status == "ACTIVE" else "SUPERSEDED",
            )
            for item in confirmations
        ],
        current_snapshot_digest=case.guardian_snapshot_digest,
    )
    contestations = list(
        db.scalars(select(DemoCaseContestation).where(DemoCaseContestation.case_id == case.id))
    )
    open_count = sum(1 for item in contestations if item.status == "OPEN")
    upheld_count = sum(1 for item in contestations if item.status == "UPHELD")
    return PolicyEvaluationFacts(
        structure_jurisdiction=case.structure_jurisdiction,
        beneficiary_jurisdiction=case.beneficiary_jurisdiction,
        evidences_accepted=len(accepted_types),
        evidences_required=len(REQUIRED_DOCUMENT_TYPES),
        distinct_guardians_confirmed=quorum.active_confirmations_count,
        analyst_review_approved=case.analyst_review_approved_at is not None,
        has_minor=case.has_minor,
        minor_representative_approved=case.minor_representative_approved_at is not None,
        open_contestations=open_count,
        upheld_contestations=upheld_count,
        plan_revoked=case.revoked_at is not None,
        challenge_started_at=case.challenge_started_at,
        challenge_until=case.challenge_until,
    )


def _holder_name(db: Session, case: DemoSuccessionCase) -> str:
    holder = db.scalar(select(DemoSession).where(DemoSession.plan_id == case.plan_id))
    if holder is None:
        return "Titular sintético"
    return session_plan(holder).holder_name


def _resolve_custom_policy_override(
    db: Session, case: DemoSuccessionCase
) -> PolicyDefinition | None:
    if case.policy_id in {POLICY_A_V1.policy_id, POLICY_B_V1.policy_id}:
        return None
    row = db.scalar(
        select(DemoCustomPolicy).where(
            DemoCustomPolicy.organization_id == case.organization_id,
            DemoCustomPolicy.policy_id == case.policy_id,
            DemoCustomPolicy.version == case.policy_version,
        )
    )
    if row is None:
        return None
    return PolicyDefinition.model_validate(row.definition_json)


def _build_governance_view(
    db: Session,
    case: DemoSuccessionCase,
    actor_id: str,
    actor_role: str,
    *,
    persist_evaluation: bool,
    audit_actor_id: str | None = None,
    audit_actor_role: str | None = None,
) -> CaseGovernanceView:
    timestamp = now()
    facts = _build_facts(db, case)
    custom_override = _resolve_custom_policy_override(db, case)
    evaluation = evaluate_policy_decision(facts, timestamp, policy_override=custom_override)

    if persist_evaluation:
        previous_status = case.case_status
        if evaluation.should_start_challenge_window and evaluation.computed_challenge_until:
            case.challenge_started_at = timestamp
            case.challenge_until = evaluation.computed_challenge_until
        case.case_status = evaluation.recommended_case_status
        policy_id = evaluation.policy.policy_id if evaluation.policy else case.policy_id
        policy_version = (
            evaluation.policy.version if evaluation.policy else case.policy_version
        )
        policy_digest = evaluation.policy.digest if evaluation.policy else "UNCONFIGURED"

        db.add(
            DemoCaseDecision(
                id=uuid4(),
                case_id=case.id,
                organization_id=case.organization_id,
                snapshot_digest=case.guardian_snapshot_digest,
                policy_id=policy_id,
                policy_version=policy_version,
                policy_digest=policy_digest,
                outcome=evaluation.outcome,
                execution_allowed=evaluation.execution_allowed,
                reasons=[item.model_dump(mode="json") for item in evaluation.reasons],
                challenge_until=evaluation.computed_challenge_until,
                evaluated_at=timestamp,
            )
        )
        if previous_status != case.case_status:
            db.add(
                DemoAuditEvent(
                    id=uuid4(),
                    organization_id=case.organization_id,
                    case_id=case.id,
                    actor_id=audit_actor_id or actor_id,
                    actor_role=audit_actor_role or actor_role,
                    action=f"CASE_TRANSITION_{case.case_status}",
                    previous_state=previous_status,
                    new_state=case.case_status,
                    policy_version=_policy_tag(case),
                    correlation_id=str(uuid4()),
                    created_at=timestamp,
                )
            )
        db.flush()

    contestations = list(
        db.scalars(
            select(DemoCaseContestation)
            .where(DemoCaseContestation.case_id == case.id)
            .order_by(DemoCaseContestation.opened_at.desc())
        )
    )
    audits = list(
        db.scalars(
            select(DemoAuditEvent)
            .where(DemoAuditEvent.case_id == case.id)
            .order_by(DemoAuditEvent.created_at.desc())
            .limit(40)
        )
    )

    policy = evaluation.policy
    return CaseGovernanceView(
        case_id=case.id,
        organization_id=case.organization_id,
        family_code=case.family_code,
        holder_name=_holder_name(db, case),
        plan_version=case.plan_version,
        case_status=parse_case_status(case.case_status),
        structure_jurisdiction=case.structure_jurisdiction,
        beneficiary_jurisdiction=case.beneficiary_jurisdiction,
        policy=policy,
        evidences_accepted=facts.evidences_accepted,
        evidences_required=facts.evidences_required,
        distinct_guardians_confirmed=facts.distinct_guardians_confirmed,
        guardian_threshold=policy.guardian_threshold if policy else 2,
        minor_protection=MinorProtectionView(
            has_minor=case.has_minor,
            minor_beneficiary_name=case.minor_beneficiary_name,
            direct_receipt_allowed=policy.minor.direct_receipt_allowed if policy else False,
            representative_required=policy.minor.representative_required if policy else True,
            representative_name=case.minor_representative_name,
            approved_by=case.minor_representative_approved_by,
            approved_at=case.minor_representative_approved_at,
        ),
        analyst_final_review=AnalystFinalReviewView(
            required_by_policy=policy.analyst_review_required if policy else True,
            approved=case.analyst_review_approved_at is not None,
            approved_by=case.analyst_review_approved_by,
            approved_by_name=case.analyst_review_approved_name,
            approved_at=case.analyst_review_approved_at,
            note=case.analyst_review_note,
        ),
        revoked=case.revoked_at is not None,
        revoked_by=case.revoked_by,
        revoked_at=case.revoked_at,
        revocation_reason=case.revocation_reason,
        contestations=[
            ContestationView(
                id=item.id,
                reason_code=item.reason_code,
                description=item.description,
                opened_by=item.opened_by,
                opened_by_name=item.opened_by_name,
                opened_at=item.opened_at,
                status=(
                    "DISMISSED"
                    if item.status == "DISMISSED"
                    else "UPHELD"
                    if item.status == "UPHELD"
                    else "OPEN"
                ),
                resolved_by=item.resolved_by,
                resolved_by_name=item.resolved_by_name,
                resolved_at=item.resolved_at,
                resolution_note=item.resolution_note,
                can_current_actor_resolve=(
                    item.status == "OPEN"
                    and actor_role == "ANALYST"
                    and actor_id != item.opened_by
                ),
            )
            for item in contestations
        ],
        decision=DecisionView(
            policy_id=policy.policy_id if policy else case.policy_id,
            policy_version=policy.version if policy else case.policy_version,
            policy_digest=policy.digest if policy else "UNCONFIGURED",
            outcome=evaluation.outcome,
            execution_allowed=evaluation.execution_allowed,
            reasons=evaluation.reasons,
            next_steps=evaluation.next_steps,
            evaluated_at=timestamp,
            challenge_until=evaluation.computed_challenge_until,
            challenge_remaining_seconds=evaluation.challenge_remaining_seconds,
        ),
        audit_events=[
            AuditEventView(
                id=item.id,
                actor_id=item.actor_id,
                actor_role=item.actor_role,
                action=item.action,
                previous_state=item.previous_state,
                new_state=item.new_state,
                policy_version=item.policy_version,
                correlation_id=item.correlation_id,
                created_at=item.created_at,
            )
            for item in audits
        ],
    )


def _load_org_case(
    db: Session, case_id: UUID, organization_id: str, *, lock: bool = False
) -> DemoSuccessionCase:
    query = select(DemoSuccessionCase).where(
        DemoSuccessionCase.id == case_id,
        DemoSuccessionCase.organization_id == organization_id,
    )
    case = db.scalar(query.with_for_update() if lock else query)
    if case is None:
        raise PlanError(404, "CASE_NOT_FOUND", "Caso não encontrado nesta organização.")
    return case


def seed_family_b_case(db: Session, analyst_token: str | None) -> CaseGovernanceView:
    """Create a comparative Family B case (Helena Duarte) with 2/3 guardians, pending review."""
    actor = load_analyst_session(db, analyst_token)
    existing = db.scalar(
        select(DemoSuccessionCase)
        .where(
            DemoSuccessionCase.organization_id == actor.organization_id,
            DemoSuccessionCase.family_code == "B",
        )
        .order_by(DemoSuccessionCase.reported_at.desc())
        .limit(1)
    )
    if existing is not None:
        return _build_governance_view(
            db, existing, actor.actor_id, actor.actor_role, persist_evaluation=False
        )

    timestamp = now()
    plan_id = uuid4()
    plan = Plan(
        plan_id=plan_id,
        holder_name="Helena Duarte",
        position=Position(
            label="Cotas Continuum Internacional",
            custodian_location="Exterior (fictício) · Estrutura A",
            units=2000,
        ),
        beneficiaries=[
            Beneficiary(id="rafael", name="Rafael"),
            Beneficiary(id="clara", name="Clara (menor)"),
            Beneficiary(id="beatriz", name="Beatriz"),
        ],
        versions=[
            Version(
                number=1,
                status="ACTIVE",
                allocations=[
                    Allocation(beneficiary_id="rafael", bps=5000),
                    Allocation(beneficiary_id="clara", bps=3000),
                    Allocation(beneficiary_id="beatriz", bps=2000),
                ],
            )
        ],
        revision=1,
    )
    holder_session = DemoSession(
        token_digest=digest(token_urlsafe(32)),
        plan_id=plan_id,
        expires_at=timestamp + timedelta(hours=24),
        revision=1,
        snapshot=plan.model_dump(mode="json", exclude={"plan_id"}),
    )
    db.add(holder_session)
    db.flush()

    case_id = uuid4()
    guardians_b = [
        ("person:b1", "Fernanda Costa · Guardiã B1"),
        ("person:b2", "Gustavo Prado · Guardião B2"),
        ("person:b3", "Luciana Melo · Guardiã B3"),
    ]
    snapshot_digest = compute_guardian_snapshot_digest(
        case_id=case_id,
        plan_version=1,
        guardian_revision=1,
        active_person_ids=[pid for pid, _ in guardians_b],
    )
    case = DemoSuccessionCase(
        id=case_id,
        plan_id=plan_id,
        organization_id=actor.organization_id,
        case_status="REVIEWING",
        evidences_verified_at=timestamp,
        guardian_revision=1,
        guardian_snapshot_digest=snapshot_digest,
        guardian_quorum_reached_at=timestamp,
        family_code="B",
        structure_jurisdiction="A",
        beneficiary_jurisdiction="B",
        policy_id=POLICY_B_V1.policy_id,
        policy_version=POLICY_B_V1.version,
        has_minor=True,
        minor_beneficiary_name="Clara (menor · 30%)",
        minor_representative_name=None,
        minor_representative_approved_by=None,
        minor_representative_approved_at=None,
        analyst_review_approved_by=None,
        analyst_review_approved_name=None,
        analyst_review_approved_at=None,
        analyst_review_note=None,
        challenge_started_at=None,
        challenge_until=None,
        revoked_at=None,
        revoked_by=None,
        revocation_reason=None,
        plan_version=1,
        plan_revision=1,
        beneficiary_id="rafael",
        report_key=uuid4(),
        reported_at=timestamp,
        invitation_digest=digest(token_urlsafe(32)),
        invitation_expires_at=timestamp + timedelta(hours=2),
        redeemed_at=timestamp,
        beneficiary_session_digest=digest(token_urlsafe(32)),
        beneficiary_session_expires_at=timestamp + timedelta(hours=2),
    )
    db.add(case)
    db.flush()

    evidences = attach_synthetic_evidences(db, case, plan, timestamp)
    for ev in evidences:
        ev.extraction_status = "EXTRACTED"
        ev.review_status = "ACCEPTED"
        ev.reviewed_by = "analyst:seed_reviewer"
        ev.reviewed_by_name = "Conferência documental inicial (cenário B)"
        ev.reviewed_at = timestamp
        ev.revision = 2

    for pid, display_name in guardians_b:
        db.add(
            DemoCaseGuardian(
                id=uuid4(),
                case_id=case.id,
                organization_id=case.organization_id,
                person_id=pid,
                display_name=display_name,
                status="ACTIVE",
                assigned_revision=1,
                assigned_at=timestamp,
            )
        )

    # Pre-confirm 2 distinct guardians (B1 and B2) so B proves: 2/3 guardians is NOT enough in B!
    for pid, display_name in guardians_b[:2]:
        db.add(
            DemoGuardianConfirmation(
                id=uuid4(),
                case_id=case.id,
                organization_id=case.organization_id,
                person_id=pid,
                display_name=display_name,
                credential_label=f"Credencial sintética {pid}",
                plan_version=1,
                guardian_revision=1,
                snapshot_digest=snapshot_digest,
                status="ACTIVE",
                note="Confirmação sintética inicial do cenário comparativo B.",
                confirmed_at=timestamp,
            )
        )

    db.add(
        DemoAuditEvent(
            id=uuid4(),
            organization_id=case.organization_id,
            case_id=case.id,
            actor_id=actor.actor_id,
            actor_role=actor.actor_role,
            action="FAMILY_B_SCENARIO_LOADED",
            previous_state="NONE",
            new_state="REVIEWING",
            policy_version=_policy_tag(case),
            correlation_id=str(uuid4()),
            created_at=timestamp,
        )
    )
    db.flush()
    return _build_governance_view(
        db, case, actor.actor_id, actor.actor_role, persist_evaluation=True
    )


def read_case_governance(
    db: Session, analyst_token: str | None, case_id: UUID
) -> CaseGovernanceView:
    actor = load_analyst_session(db, analyst_token)
    case = _load_org_case(db, case_id, actor.organization_id)
    return _build_governance_view(
        db, case, actor.actor_id, actor.actor_role, persist_evaluation=False
    )


def evaluate_case_governance(
    db: Session, analyst_token: str | None, case_id: UUID
) -> CaseGovernanceView:
    actor = load_analyst_session(db, analyst_token)
    case = _load_org_case(db, case_id, actor.organization_id, lock=True)
    return _build_governance_view(
        db, case, actor.actor_id, actor.actor_role, persist_evaluation=True
    )


def fast_forward_challenge_window(
    db: Session, analyst_token: str | None, case_id: UUID
) -> CaseGovernanceView:
    """Explicit, audited demo helper to conclude an active challenge window without waiting 60-120s."""
    actor = load_analyst_session(db, analyst_token)
    if actor.actor_role != "ANALYST":
        raise PlanError(
            403,
            "ANALYST_ROLE_REQUIRED",
            "Apenas analista autorizado pode avançar a janela de contestação na simulação.",
        )
    case = _load_org_case(db, case_id, actor.organization_id, lock=True)
    if case.revoked_at is not None:
        raise PlanError(
            409,
            "PLAN_REVOKED",
            "Não é possível avançar a janela de um caso revogado.",
        )
    if case.case_status == "DISPUTED":
        raise PlanError(
            409,
            "CASE_DISPUTED",
            "Não é possível avançar a janela enquanto houver contestação aberta.",
        )
    if case.challenge_until is None:
        raise PlanError(
            409,
            "CHALLENGE_WINDOW_NOT_STARTED",
            "A janela de contestação ainda não foi iniciada para este caso.",
        )

    timestamp = now()
    previous_status = case.case_status
    if case.challenge_until > timestamp:
        case.challenge_until = timestamp - timedelta(seconds=1)

    db.add(
        DemoAuditEvent(
            id=uuid4(),
            organization_id=case.organization_id,
            case_id=case.id,
            actor_id=actor.actor_id,
            actor_role=actor.actor_role,
            action="DEMO_WINDOW_FAST_FORWARD",
            previous_state=previous_status,
            new_state="CHALLENGE_WINDOW_ELAPSED_DEMO",
            policy_version=_policy_tag(case),
            correlation_id=str(uuid4()),
            created_at=timestamp,
        )
    )
    db.flush()
    return _build_governance_view(
        db, case, actor.actor_id, actor.actor_role, persist_evaluation=True
    )


def approve_minor_representation(
    db: Session,
    analyst_token: str | None,
    case_id: UUID,
    command: ApproveMinorRepresentationCommand,
) -> CaseGovernanceView:
    actor = load_analyst_session(db, analyst_token)
    if actor.actor_role != "ANALYST":
        raise PlanError(
            403,
            "ANALYST_ROLE_REQUIRED",
            "Apenas analista autorizado pode aprovar representação de menor.",
        )
    case = _load_org_case(db, case_id, actor.organization_id, lock=True)
    if not case.has_minor:
        raise PlanError(422, "NO_MINOR_IN_CASE", "Este caso não possui beneficiário menor.")
    if command.direct_receipt_requested:
        raise PlanError(
            422,
            "DIRECT_MINOR_RECEIPT_PROHIBITED",
            "A política fictícia proíbe recebimento direto por beneficiário menor; "
            "indique representante legal elegível.",
        )

    timestamp = now()
    previous = "MINOR_REP_PENDING" if case.minor_representative_approved_at is None else "APPROVED"
    case.minor_representative_name = command.representative_name.strip()
    case.minor_representative_approved_by = actor.actor_id
    case.minor_representative_approved_at = timestamp
    db.add(
        DemoAuditEvent(
            id=uuid4(),
            organization_id=case.organization_id,
            case_id=case.id,
            actor_id=actor.actor_id,
            actor_role=actor.actor_role,
            action="MINOR_REPRESENTATION_APPROVED",
            previous_state=previous,
            new_state="MINOR_REP_APPROVED",
            policy_version=_policy_tag(case),
            correlation_id=str(uuid4()),
            created_at=timestamp,
        )
    )
    db.flush()
    return _build_governance_view(
        db, case, actor.actor_id, actor.actor_role, persist_evaluation=True
    )


def approve_analyst_final_review(
    db: Session,
    analyst_token: str | None,
    case_id: UUID,
    command: AnalystFinalReviewCommand,
) -> CaseGovernanceView:
    actor = load_analyst_session(db, analyst_token)
    if actor.actor_role != "ANALYST":
        raise PlanError(
            403,
            "ANALYST_ROLE_REQUIRED",
            "Apenas analista autorizado pode registrar revisão final do caso.",
        )
    case = _load_org_case(db, case_id, actor.organization_id, lock=True)
    if case.revoked_at is not None:
        raise PlanError(409, "PLAN_REVOKED", "Não é possível aprovar revisão de caso revogado.")

    timestamp = now()
    previous = "REVIEW_PENDING" if case.analyst_review_approved_at is None else "REVIEW_APPROVED"
    case.analyst_review_approved_by = actor.actor_id
    case.analyst_review_approved_name = actor.actor_name
    case.analyst_review_approved_at = timestamp
    case.analyst_review_note = command.note.strip()
    db.add(
        DemoAuditEvent(
            id=uuid4(),
            organization_id=case.organization_id,
            case_id=case.id,
            actor_id=actor.actor_id,
            actor_role=actor.actor_role,
            action="ANALYST_FINAL_REVIEW_APPROVED",
            previous_state=previous,
            new_state="REVIEW_APPROVED",
            policy_version=_policy_tag(case),
            correlation_id=str(uuid4()),
            created_at=timestamp,
        )
    )
    db.flush()
    return _build_governance_view(
        db, case, actor.actor_id, actor.actor_role, persist_evaluation=True
    )


def open_case_contestation(
    db: Session,
    analyst_token: str | None,
    case_id: UUID,
    command: OpenContestationCommand,
) -> CaseGovernanceView:
    actor = load_analyst_session(db, analyst_token)
    case = _load_org_case(db, case_id, actor.organization_id, lock=True)
    timestamp = now()
    previous_status = case.case_status

    db.add(
        DemoCaseContestation(
            id=uuid4(),
            case_id=case.id,
            organization_id=case.organization_id,
            reason_code=command.reason_code,
            description=command.description.strip(),
            opened_by=actor.actor_id,
            opened_by_name=actor.actor_name,
            opened_at=timestamp,
            status="OPEN",
            resolved_by=None,
            resolved_by_name=None,
            resolved_at=None,
            resolution_note=None,
        )
    )
    case.case_status = "DISPUTED"
    db.add(
        DemoAuditEvent(
            id=uuid4(),
            organization_id=case.organization_id,
            case_id=case.id,
            actor_id=actor.actor_id,
            actor_role=actor.actor_role,
            action="CONTESTATION_OPENED",
            previous_state=previous_status,
            new_state="DISPUTED",
            policy_version=_policy_tag(case),
            correlation_id=str(uuid4()),
            created_at=timestamp,
        )
    )
    db.flush()
    return _build_governance_view(
        db, case, actor.actor_id, actor.actor_role, persist_evaluation=True
    )


def resolve_case_contestation(
    db: Session,
    analyst_token: str | None,
    contestation_id: UUID,
    command: ResolveContestationCommand,
) -> CaseGovernanceView:
    actor = load_analyst_session(db, analyst_token)
    if actor.actor_role != "ANALYST":
        raise PlanError(
            403,
            "ANALYST_ROLE_REQUIRED",
            "Apenas analista autorizado pode resolver contestação.",
        )
    contestation = db.scalar(
        select(DemoCaseContestation)
        .where(
            DemoCaseContestation.id == contestation_id,
            DemoCaseContestation.organization_id == actor.organization_id,
        )
        .with_for_update()
    )
    if contestation is None:
        raise PlanError(404, "CONTESTATION_NOT_FOUND", "Contestação não encontrada.")
    if contestation.status != "OPEN":
        raise PlanError(409, "CONTESTATION_ALREADY_RESOLVED", "Esta contestação já foi resolvida.")
    if contestation.opened_by == actor.actor_id:
        raise PlanError(
            403,
            "SEGREGATION_OF_DUTIES_VIOLATION",
            "Quem abriu a contestação não pode resolvê-la; entre com outro analista.",
        )

    case = _load_org_case(db, contestation.case_id, actor.organization_id, lock=True)
    timestamp = now()
    contestation.status = command.resolution
    contestation.resolved_by = actor.actor_id
    contestation.resolved_by_name = actor.actor_name
    contestation.resolved_at = timestamp
    contestation.resolution_note = command.resolution_note.strip()

    if command.resolution == "DISMISSED":
        # Restart challenge window cleanly upon re-evaluation after dispute dismissal.
        case.challenge_started_at = None
        case.challenge_until = None

    db.add(
        DemoAuditEvent(
            id=uuid4(),
            organization_id=case.organization_id,
            case_id=case.id,
            actor_id=actor.actor_id,
            actor_role=actor.actor_role,
            action=f"CONTESTATION_RESOLVED_{command.resolution}",
            previous_state="OPEN",
            new_state=command.resolution,
            policy_version=_policy_tag(case),
            correlation_id=str(uuid4()),
            created_at=timestamp,
        )
    )
    db.flush()
    return _build_governance_view(
        db, case, actor.actor_id, actor.actor_role, persist_evaluation=True
    )


def explain_governance_decision(
    db: Session, analyst_token: str | None, case_id: UUID
) -> DecisionExplanationView:
    actor = load_analyst_session(db, analyst_token)
    case = _load_org_case(db, case_id, actor.organization_id)
    governance = _build_governance_view(
        db, case, actor.actor_id, actor.actor_role, persist_evaluation=False
    )
    explanation = explain_case_decision(
        policy=governance.policy,
        policy_id=governance.decision.policy_id,
        policy_version=governance.decision.policy_version,
        outcome=governance.decision.outcome,
        execution_allowed=governance.decision.execution_allowed,
        reasons=governance.decision.reasons,
        next_steps=governance.decision.next_steps,
        challenge_remaining_seconds=governance.decision.challenge_remaining_seconds,
    )
    db.add(
        DemoAuditEvent(
            id=uuid4(),
            organization_id=case.organization_id,
            case_id=case.id,
            actor_id=actor.actor_id,
            actor_role=actor.actor_role,
            action=(
                "DECISION_EXPLAINED_FALLBACK"
                if explanation.fallback_used
                else f"DECISION_EXPLAINED_{explanation.provider}"
            ),
            previous_state=governance.decision.outcome,
            new_state=governance.decision.outcome,
            policy_version=_policy_tag(case),
            correlation_id=str(uuid4()),
            created_at=now(),
        )
    )
    return explanation


def revoke_case_instruction(
    db: Session,
    analyst_token: str | None,
    case_id: UUID,
    command: RevokeCaseCommand,
) -> CaseGovernanceView:
    actor = load_analyst_session(db, analyst_token)
    case = _load_org_case(db, case_id, actor.organization_id, lock=True)
    if case.revoked_at is not None:
        raise PlanError(409, "PLAN_ALREADY_REVOKED", "A revogação deste caso já foi registrada.")

    timestamp = now()
    previous_status = case.case_status
    case.revoked_at = timestamp
    case.revoked_by = actor.actor_id
    case.revocation_reason = command.reason.strip()
    case.challenge_started_at = None
    case.challenge_until = None
    case.case_status = "SUSPENDED"

    db.add(
        DemoAuditEvent(
            id=uuid4(),
            organization_id=case.organization_id,
            case_id=case.id,
            actor_id=actor.actor_id,
            actor_role=actor.actor_role,
            action="PLAN_REVOKED_AFTER_EVENT",
            previous_state=previous_status,
            new_state="SUSPENDED",
            policy_version=_policy_tag(case),
            correlation_id=str(uuid4()),
            created_at=timestamp,
        )
    )
    db.flush()
    return _build_governance_view(
        db, case, actor.actor_id, actor.actor_role, persist_evaluation=True
    )
