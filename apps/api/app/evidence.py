from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from secrets import token_urlsafe
from typing import Annotated, Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import (
    DemoAnalystSession,
    DemoAuditEvent,
    DemoCaseEvidence,
    DemoEvidenceReviewReceipt,
    DemoSession,
    DemoSuccessionCase,
    DemoTelemetryEvent,
)
from app.extraction import (
    PROMPT_VERSION,
    REQUIRED_DOCUMENT_TYPES,
    CaseFacts,
    ConfirmedField,
    DocumentType,
    ExtractionPayload,
    FailureSimulation,
    build_synthetic_dossier,
    required_field_names,
    run_extraction,
)
from app.plans import PlanError, digest, session_plan
from app.policies import CaseStatus, parse_case_status
from app.schemas import Plan, Position

ANALYST_COOKIE = "continuum_analyst"
ANALYST_SESSION_SECONDS = 3600

AnalystProfileId = Literal[
    "analyst_clara", "analyst_helena", "intake_bruno", "analyst_other_org"
]
ExtractionStatus = Literal["UPLOADED", "EXTRACTED", "MANUAL_FALLBACK"]
OriginVerificationStatus = Literal["NOT_CONSULTED", "SOURCE_VERIFIED", "SOURCE_REJECTED"]
ReviewStatus = Literal["PENDING", "ACCEPTED", "NEEDS_COMPLEMENT", "REJECTED"]
ReviewDecision = Literal["ACCEPTED", "NEEDS_COMPLEMENT", "REJECTED"]


@dataclass(frozen=True)
class SyntheticActor:
    actor_id: str
    actor_name: str
    actor_role: Literal["ANALYST", "INTAKE"]
    organization_id: str


SYNTHETIC_ACTORS: dict[AnalystProfileId, SyntheticActor] = {
    "analyst_clara": SyntheticActor(
        actor_id="analyst:clara",
        actor_name="Clara Mendes · Analista documental",
        actor_role="ANALYST",
        organization_id="org_continuum_br",
    ),
    "analyst_helena": SyntheticActor(
        actor_id="analyst:helena",
        actor_name="Helena Prado · Analista sênior",
        actor_role="ANALYST",
        organization_id="org_continuum_br",
    ),
    "intake_bruno": SyntheticActor(
        actor_id="intake:bruno",
        actor_name="Bruno Ferreira · Triagem institucional",
        actor_role="INTAKE",
        organization_id="org_continuum_br",
    ),
    "analyst_other_org": SyntheticActor(
        actor_id="analyst:daniel",
        actor_name="Daniel Costa · Analista instituição B",
        actor_role="ANALYST",
        organization_id="org_other_demo",
    ),
}


class AnalystSessionStart(BaseModel):
    model_config = ConfigDict(extra="forbid")
    profile: AnalystProfileId = "analyst_clara"


class AnalystProfileView(BaseModel):
    actor_id: str
    actor_name: str
    actor_role: Literal["ANALYST", "INTAKE"]
    organization_id: str


class ExtractEvidenceCommand(BaseModel):
    model_config = ConfigDict(extra="forbid")
    simulate_failure: FailureSimulation | None = None


class SubmitEvidenceCommand(BaseModel):
    model_config = ConfigDict(extra="forbid")
    document_type: Literal["COMPLEMENTARY_PROOF"] = "COMPLEMENTARY_PROOF"
    language: Literal["pt-BR", "en"] = "pt-BR"
    title: Annotated[str, Field(min_length=3, max_length=160)]
    raw_content: Annotated[str, Field(min_length=10, max_length=8000)]


class EvidenceReviewCommand(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_revision: Annotated[int, Field(strict=True, ge=1, le=2147483647)]
    decision: ReviewDecision
    confirmed_fields: Annotated[list[ConfirmedField], Field(max_length=25)] = Field(
        default_factory=list
    )
    review_note: Annotated[str | None, Field(max_length=800)] = None


class TelemetryEventView(BaseModel):
    id: UUID
    stage: str
    provider: str
    prompt_version: str
    outcome: str
    failure_type: str | None
    fallback_used: bool
    duration_ms: int
    correlation_id: str
    created_at: datetime


class AuditEventView(BaseModel):
    id: UUID
    actor_id: str
    actor_role: str
    action: str
    previous_state: str
    new_state: str
    policy_version: str
    correlation_id: str
    created_at: datetime


class EvidenceView(BaseModel):
    id: UUID
    case_id: UUID
    document_type: DocumentType
    language: str
    title: str
    source_label: str
    raw_content: str
    content_digest: str
    submitted_by: str
    submitted_by_name: str
    submitted_at: datetime
    extraction_status: ExtractionStatus
    extraction_payload: ExtractionPayload | None
    origin_verification_status: OriginVerificationStatus
    review_status: ReviewStatus
    confirmed_fields: list[ConfirmedField] | None
    review_note: str | None
    reviewed_by: str | None
    reviewed_by_name: str | None
    reviewed_at: datetime | None
    revision: int
    can_current_actor_review: bool
    recent_telemetry: list[TelemetryEventView]


class CaseSummaryView(BaseModel):
    case_id: UUID
    organization_id: str
    family_code: str
    policy_id: str
    policy_version: str
    holder_name: str
    plan_version: int
    case_status: CaseStatus
    invitation_status: Literal["PENDING", "REDEEMED", "EXPIRED"]
    reported_at: datetime
    evidences_verified_at: datetime | None
    required_evidences: int
    accepted_evidences: int


class AnalystCaseDetailView(CaseSummaryView):
    position: Position
    evidences: list[EvidenceView]
    audit_events: list[AuditEventView]


class EvidenceReviewResultView(BaseModel):
    evidence: EvidenceView
    case_status: CaseStatus
    required_evidences: int
    accepted_evidences: int
    evidences_verified_at: datetime | None


def now() -> datetime:
    return datetime.now(UTC)


def case_policy_tag(case: DemoSuccessionCase) -> str:
    return f"{case.policy_id}@{case.policy_version}"


def attach_synthetic_evidences(
    db: Session, case: DemoSuccessionCase, plan: Plan, timestamp: datetime
) -> list[DemoCaseEvidence]:
    created: list[DemoCaseEvidence] = []
    for doc in build_synthetic_dossier(plan, beneficiary_id=case.beneficiary_id):
        row = DemoCaseEvidence(
            id=uuid4(),
            case_id=case.id,
            organization_id=case.organization_id,
            document_type=doc.document_type,
            language=doc.language,
            title=doc.title,
            source_label=doc.source_label,
            raw_content=doc.raw_content,
            content_digest=digest(doc.raw_content),
            submitted_by=doc.submitted_by,
            submitted_by_name=doc.submitted_by_name,
            submitted_at=timestamp,
            extraction_status="UPLOADED",
            extraction_payload=None,
            origin_verification_status="NOT_CONSULTED",
            review_status="PENDING",
            confirmed_fields=None,
            review_note=None,
            reviewed_by=None,
            reviewed_by_name=None,
            reviewed_at=None,
            revision=1,
        )
        db.add(row)
        created.append(row)
    return created


def start_analyst_session(
    db: Session, profile: AnalystProfileId
) -> tuple[str, DemoAnalystSession]:
    actor = SYNTHETIC_ACTORS[profile]
    token = token_urlsafe(32)
    session = DemoAnalystSession(
        token_digest=digest(token),
        actor_id=actor.actor_id,
        actor_name=actor.actor_name,
        actor_role=actor.actor_role,
        organization_id=actor.organization_id,
        expires_at=now() + timedelta(seconds=ANALYST_SESSION_SECONDS),
    )
    db.add(session)
    return token, session


def load_analyst_session(db: Session, raw_token: str | None) -> DemoAnalystSession:
    if raw_token is not None and len(raw_token) == 43 and raw_token.isascii():
        session = db.scalar(
            select(DemoAnalystSession).where(
                DemoAnalystSession.token_digest == digest(raw_token),
                DemoAnalystSession.expires_at > now(),
            )
        )
        if session is not None:
            return session
    raise PlanError(401, "ANALYST_SESSION_REQUIRED", "Inicie uma sessão institucional de demo.")


def clear_analyst_session(db: Session, raw_token: str | None) -> None:
    if raw_token is not None and len(raw_token) == 43 and raw_token.isascii():
        session = db.get(DemoAnalystSession, digest(raw_token))
        if session is not None:
            db.delete(session)


def analyst_profile_view(session: DemoAnalystSession) -> AnalystProfileView:
    return AnalystProfileView(
        actor_id=session.actor_id,
        actor_name=session.actor_name,
        actor_role="ANALYST" if session.actor_role == "ANALYST" else "INTAKE",
        organization_id=session.organization_id,
    )


def _invitation_status(case: DemoSuccessionCase) -> Literal["PENDING", "REDEEMED", "EXPIRED"]:
    if case.redeemed_at is not None:
        return "REDEEMED"
    if case.invitation_expires_at <= now():
        return "EXPIRED"
    return "PENDING"


def _case_status_literal(value: str) -> CaseStatus:
    return parse_case_status(value)


def _accepted_required_count(evidences: list[DemoCaseEvidence]) -> int:
    accepted_types = {
        item.document_type
        for item in evidences
        if item.document_type in REQUIRED_DOCUMENT_TYPES and item.review_status == "ACCEPTED"
    }
    return len(accepted_types)


def _evidence_view(
    db: Session, evidence: DemoCaseEvidence, actor: DemoAnalystSession
) -> EvidenceView:
    telemetry_rows = list(
        db.scalars(
            select(DemoTelemetryEvent)
            .where(DemoTelemetryEvent.evidence_id == evidence.id)
            .order_by(DemoTelemetryEvent.created_at.desc())
            .limit(10)
        )
    )
    payload = (
        ExtractionPayload.model_validate(evidence.extraction_payload)
        if evidence.extraction_payload is not None
        else None
    )
    confirmed = (
        [ConfirmedField.model_validate(item) for item in evidence.confirmed_fields]
        if evidence.confirmed_fields is not None
        else None
    )
    return EvidenceView(
        id=evidence.id,
        case_id=evidence.case_id,
        document_type=evidence.document_type,
        language=evidence.language,
        title=evidence.title,
        source_label=evidence.source_label,
        raw_content=evidence.raw_content,
        content_digest=evidence.content_digest,
        submitted_by=evidence.submitted_by,
        submitted_by_name=evidence.submitted_by_name,
        submitted_at=evidence.submitted_at,
        extraction_status=evidence.extraction_status,
        extraction_payload=payload,
        origin_verification_status=evidence.origin_verification_status,
        review_status=evidence.review_status,
        confirmed_fields=confirmed,
        review_note=evidence.review_note,
        reviewed_by=evidence.reviewed_by,
        reviewed_by_name=evidence.reviewed_by_name,
        reviewed_at=evidence.reviewed_at,
        revision=evidence.revision,
        can_current_actor_review=(
            actor.actor_role == "ANALYST" and actor.actor_id != evidence.submitted_by
        ),
        recent_telemetry=[
            TelemetryEventView(
                id=item.id,
                stage=item.stage,
                provider=item.provider,
                prompt_version=item.prompt_version,
                outcome=item.outcome,
                failure_type=item.failure_type,
                fallback_used=item.fallback_used,
                duration_ms=item.duration_ms,
                correlation_id=item.correlation_id,
                created_at=item.created_at,
            )
            for item in telemetry_rows
        ],
    )


def _case_plan(db: Session, case: DemoSuccessionCase) -> Plan:
    holder = db.scalar(select(DemoSession).where(DemoSession.plan_id == case.plan_id))
    if holder is None:
        raise PlanError(404, "CASE_NOT_FOUND", "Caso não encontrado.")
    return session_plan(holder)


def _case_facts(plan: Plan, case: DemoSuccessionCase) -> CaseFacts:
    beneficiary = next(
        (person for person in plan.beneficiaries if person.id == case.beneficiary_id), None
    )
    return CaseFacts(
        holder_name=plan.holder_name,
        beneficiary_id=case.beneficiary_id,
        beneficiary_name=beneficiary.name if beneficiary is not None else case.beneficiary_id,
        position_label=plan.position.label,
        custodian_location=plan.position.custodian_location,
        position_units=plan.position.units,
    )


def list_analyst_cases(db: Session, analyst_token: str | None) -> list[CaseSummaryView]:
    actor = load_analyst_session(db, analyst_token)
    cases = list(
        db.scalars(
            select(DemoSuccessionCase)
            .where(DemoSuccessionCase.organization_id == actor.organization_id)
            .order_by(DemoSuccessionCase.reported_at.desc())
            .limit(25)
        )
    )
    summaries: list[CaseSummaryView] = []
    for case in cases:
        holder = db.scalar(select(DemoSession).where(DemoSession.plan_id == case.plan_id))
        if holder is None:
            continue
        plan = session_plan(holder)
        evidences = list(
            db.scalars(select(DemoCaseEvidence).where(DemoCaseEvidence.case_id == case.id))
        )
        summaries.append(
            CaseSummaryView(
                case_id=case.id,
                organization_id=case.organization_id,
                family_code=case.family_code,
                policy_id=case.policy_id,
                policy_version=case.policy_version,
                holder_name=plan.holder_name,
                plan_version=case.plan_version,
                case_status=_case_status_literal(case.case_status),
                invitation_status=_invitation_status(case),
                reported_at=case.reported_at,
                evidences_verified_at=case.evidences_verified_at,
                required_evidences=len(REQUIRED_DOCUMENT_TYPES),
                accepted_evidences=_accepted_required_count(evidences),
            )
        )
    return summaries


def read_analyst_case(
    db: Session, analyst_token: str | None, case_id: UUID
) -> AnalystCaseDetailView:
    actor = load_analyst_session(db, analyst_token)
    case = db.scalar(
        select(DemoSuccessionCase).where(
            DemoSuccessionCase.id == case_id,
            DemoSuccessionCase.organization_id == actor.organization_id,
        )
    )
    if case is None:
        raise PlanError(404, "CASE_NOT_FOUND", "Caso não encontrado nesta organização.")

    plan = _case_plan(db, case)
    evidences = list(
        db.scalars(
            select(DemoCaseEvidence)
            .where(DemoCaseEvidence.case_id == case.id)
            .order_by(DemoCaseEvidence.submitted_at.asc(), DemoCaseEvidence.id.asc())
        )
    )
    audits = list(
        db.scalars(
            select(DemoAuditEvent)
            .where(DemoAuditEvent.case_id == case.id)
            .order_by(DemoAuditEvent.created_at.desc())
            .limit(30)
        )
    )
    return AnalystCaseDetailView(
        case_id=case.id,
        organization_id=case.organization_id,
        family_code=case.family_code,
        policy_id=case.policy_id,
        policy_version=case.policy_version,
        holder_name=plan.holder_name,
        plan_version=case.plan_version,
        case_status=_case_status_literal(case.case_status),
        invitation_status=_invitation_status(case),
        reported_at=case.reported_at,
        evidences_verified_at=case.evidences_verified_at,
        required_evidences=len(REQUIRED_DOCUMENT_TYPES),
        accepted_evidences=_accepted_required_count(evidences),
        position=plan.position,
        evidences=[_evidence_view(db, item, actor) for item in evidences],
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


def submit_complementary_evidence(
    db: Session,
    analyst_token: str | None,
    case_id: UUID,
    command: SubmitEvidenceCommand,
) -> EvidenceView:
    actor = load_analyst_session(db, analyst_token)
    case = db.scalar(
        select(DemoSuccessionCase)
        .where(
            DemoSuccessionCase.id == case_id,
            DemoSuccessionCase.organization_id == actor.organization_id,
        )
        .with_for_update()
    )
    if case is None:
        raise PlanError(404, "CASE_NOT_FOUND", "Caso não encontrado nesta organização.")

    timestamp = now()
    evidence = DemoCaseEvidence(
        id=uuid4(),
        case_id=case.id,
        organization_id=case.organization_id,
        document_type=command.document_type,
        language=command.language,
        title=command.title.strip(),
        source_label=f"Complemento sintético enviado por {actor.actor_name}",
        raw_content=command.raw_content,
        content_digest=digest(command.raw_content),
        submitted_by=actor.actor_id,
        submitted_by_name=actor.actor_name,
        submitted_at=timestamp,
        extraction_status="UPLOADED",
        extraction_payload=None,
        origin_verification_status="NOT_CONSULTED",
        review_status="PENDING",
        confirmed_fields=None,
        review_note=None,
        reviewed_by=None,
        reviewed_by_name=None,
        reviewed_at=None,
        revision=1,
    )
    db.add(evidence)
    db.add(
        DemoAuditEvent(
            id=uuid4(),
            organization_id=case.organization_id,
            case_id=case.id,
            actor_id=actor.actor_id,
            actor_role=actor.actor_role,
            action="EVIDENCE_SUBMITTED",
            previous_state="NONE",
            new_state="UPLOADED",
            policy_version=case_policy_tag(case),
            correlation_id=str(uuid4()),
            created_at=timestamp,
        )
    )
    db.flush()
    return _evidence_view(db, evidence, actor)


def extract_case_evidence(
    db: Session,
    analyst_token: str | None,
    evidence_id: UUID,
    command: ExtractEvidenceCommand,
) -> EvidenceView:
    actor = load_analyst_session(db, analyst_token)
    evidence = db.scalar(
        select(DemoCaseEvidence)
        .where(
            DemoCaseEvidence.id == evidence_id,
            DemoCaseEvidence.organization_id == actor.organization_id,
        )
        .with_for_update()
    )
    if evidence is None:
        raise PlanError(404, "EVIDENCE_NOT_FOUND", "Evidência não encontrada nesta organização.")

    case = db.scalar(
        select(DemoSuccessionCase)
        .where(DemoSuccessionCase.id == evidence.case_id)
        .with_for_update()
    )
    if case is None:
        raise PlanError(404, "CASE_NOT_FOUND", "Caso não encontrado.")

    plan = _case_plan(db, case)
    facts = _case_facts(plan, case)
    previous_extraction_status = evidence.extraction_status
    outcome = run_extraction(
        evidence.document_type,  # type: ignore[arg-type]
        evidence.raw_content,
        facts,
        simulate_failure=command.simulate_failure,
    )
    timestamp = now()
    correlation_id = str(uuid4())

    # Extraction NEVER modifies review_status or origin_verification_status.
    evidence.extraction_status = outcome.extraction_status
    evidence.extraction_payload = outcome.payload.model_dump(mode="json")
    if case.case_status == "REPORTED":
        case.case_status = "VERIFYING"

    db.add(
        DemoTelemetryEvent(
            id=uuid4(),
            organization_id=case.organization_id,
            case_id=case.id,
            evidence_id=evidence.id,
            stage="DOCUMENT_EXTRACTION",
            provider=outcome.provider,
            prompt_version=PROMPT_VERSION,
            outcome=outcome.outcome,
            failure_type=outcome.failure_type,
            fallback_used=outcome.fallback_used,
            duration_ms=outcome.duration_ms,
            correlation_id=correlation_id,
            created_at=timestamp,
        )
    )
    db.add(
        DemoAuditEvent(
            id=uuid4(),
            organization_id=case.organization_id,
            case_id=case.id,
            actor_id=actor.actor_id,
            actor_role=actor.actor_role,
            action="EVIDENCE_EXTRACTED"
            if not outcome.fallback_used
            else "EVIDENCE_EXTRACTION_FALLBACK",
            previous_state=previous_extraction_status,
            new_state=outcome.extraction_status,
            policy_version=case_policy_tag(case),
            correlation_id=correlation_id,
            created_at=timestamp,
        )
    )
    db.flush()
    return _evidence_view(db, evidence, actor)


def review_case_evidence(
    db: Session,
    analyst_token: str | None,
    evidence_id: UUID,
    key: UUID,
    command: EvidenceReviewCommand,
) -> EvidenceReviewResultView:
    actor = load_analyst_session(db, analyst_token)
    evidence = db.scalar(
        select(DemoCaseEvidence)
        .where(
            DemoCaseEvidence.id == evidence_id,
            DemoCaseEvidence.organization_id == actor.organization_id,
        )
        .with_for_update()
    )
    if evidence is None:
        raise PlanError(404, "EVIDENCE_NOT_FOUND", "Evidência não encontrada nesta organização.")

    if actor.actor_role != "ANALYST":
        raise PlanError(
            403,
            "ANALYST_ROLE_REQUIRED",
            "Apenas um analista autorizado pode registrar parecer documental.",
        )

    if actor.actor_id == evidence.submitted_by:
        raise PlanError(
            403,
            "SEGREGATION_OF_DUTIES_VIOLATION",
            "Quem enviou a evidência não pode aprová-la ou revisá-la.",
        )

    command_digest = digest(command.model_dump_json())
    receipt = db.get(DemoEvidenceReviewReceipt, (evidence.id, actor.actor_id, str(key)))
    if receipt is not None:
        if receipt.request_digest != command_digest:
            raise PlanError(409, "IDEMPOTENCY_CONFLICT", "Chave já usada com outro parecer.")
        return EvidenceReviewResultView.model_validate(receipt.response_snapshot)

    if command.expected_revision != evidence.revision:
        raise PlanError(
            409,
            "STALE_EVIDENCE_REVISION",
            "A evidência foi alterada. Recarregue antes de registrar o parecer.",
            current_revision=evidence.revision,
        )

    cleaned_note = command.review_note.strip() if command.review_note else None
    if command.decision in ("NEEDS_COMPLEMENT", "REJECTED") and not cleaned_note:
        raise PlanError(
            422,
            "REVIEW_NOTE_REQUIRED",
            "Informe o motivo ao solicitar complemento ou rejeitar a evidência.",
        )

    if command.decision == "ACCEPTED":
        by_name = {field.name: field.value.strip() for field in command.confirmed_fields}
        missing = [
            name
            for name in required_field_names(evidence.document_type)  # type: ignore[arg-type]
            if not by_name.get(name)
        ]
        if missing:
            raise PlanError(
                422,
                "INCOMPLETE_CONFIRMED_FIELDS",
                "Confirme todos os campos obrigatórios antes de aceitar a evidência.",
                missing_fields=", ".join(missing),
            )
        for field in command.confirmed_fields:
            if field.source_span and field.source_span not in evidence.raw_content:
                raise PlanError(
                    422,
                    "INVALID_SOURCE_SPAN",
                    f"Trecho referenciado em '{field.name}' não corresponde ao documento original.",
                )

    case = db.scalar(
        select(DemoSuccessionCase)
        .where(DemoSuccessionCase.id == evidence.case_id)
        .with_for_update()
    )
    if case is None:
        raise PlanError(404, "CASE_NOT_FOUND", "Caso não encontrado.")

    timestamp = now()
    correlation_id = str(uuid4())
    previous_review_status = evidence.review_status
    evidence.review_status = command.decision
    evidence.confirmed_fields = (
        [field.model_dump(mode="json") for field in command.confirmed_fields]
        if command.confirmed_fields
        else None
    )
    evidence.review_note = cleaned_note
    evidence.reviewed_by = actor.actor_id
    evidence.reviewed_by_name = actor.actor_name
    evidence.reviewed_at = timestamp
    evidence.revision += 1

    all_evidences = list(
        db.scalars(select(DemoCaseEvidence).where(DemoCaseEvidence.case_id == case.id))
    )
    accepted_count = _accepted_required_count(all_evidences)
    required_count = len(REQUIRED_DOCUMENT_TYPES)
    if accepted_count == required_count:
        case.case_status = "REVIEWING"
        if case.evidences_verified_at is None:
            case.evidences_verified_at = timestamp
    else:
        case.case_status = "VERIFYING"
        case.evidences_verified_at = None

    db.add(
        DemoAuditEvent(
            id=uuid4(),
            organization_id=case.organization_id,
            case_id=case.id,
            actor_id=actor.actor_id,
            actor_role=actor.actor_role,
            action=f"EVIDENCE_REVIEW_{command.decision}",
            previous_state=previous_review_status,
            new_state=command.decision,
            policy_version=case_policy_tag(case),
            correlation_id=correlation_id,
            created_at=timestamp,
        )
    )
    db.flush()

    result = EvidenceReviewResultView(
        evidence=_evidence_view(db, evidence, actor),
        case_status=_case_status_literal(case.case_status),
        required_evidences=required_count,
        accepted_evidences=accepted_count,
        evidences_verified_at=case.evidences_verified_at,
    )
    db.add(
        DemoEvidenceReviewReceipt(
            evidence_id=evidence.id,
            actor_id=actor.actor_id,
            key=str(key),
            request_digest=command_digest,
            response_snapshot=result.model_dump(mode="json"),
        )
    )
    return result
