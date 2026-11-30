import json
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from secrets import token_urlsafe
from typing import Annotated, Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import (
    DemoAuditEvent,
    DemoCaseContestation,
    DemoCaseGuardian,
    DemoGuardianConfirmation,
    DemoGuardianConfirmationReceipt,
    DemoGuardianSession,
    DemoSession,
    DemoSettlementOrder,
    DemoSuccessionCase,
)
from app.evidence import case_policy_tag, load_analyst_session
from app.plans import PlanError, digest, session_plan
from app.policies import CaseStatus, parse_case_status

GUARDIAN_COOKIE = "continuum_guardian"
GUARDIAN_SESSION_SECONDS = 3600
QUORUM_THRESHOLD = 2
ELIGIBLE_GUARDIANS_COUNT = 3

GuardianProfileId = Literal[
    "guardian_a1",
    "guardian_a1_alt",
    "guardian_a2",
    "guardian_a3",
    "guardian_a4_replacement",
    "guardian_outsider",
    "guardian_other_org",
]


@dataclass(frozen=True)
class SyntheticGuardianProfile:
    person_id: str
    display_name: str
    credential_label: str
    organization_id: str


DEFAULT_FAMILY_A_GUARDIANS: tuple[tuple[str, str], ...] = (
    ("person:a1", "Beatriz Nogueira · Guardiã A1"),
    ("person:a2", "Eduardo Ramos · Guardião A2"),
    ("person:a3", "Patrícia Lopes · Guardiã A3"),
)

SYNTHETIC_GUARDIANS: dict[GuardianProfileId, SyntheticGuardianProfile] = {
    "guardian_a1": SyntheticGuardianProfile(
        person_id="person:a1",
        display_name="Beatriz Nogueira · Guardiã A1",
        credential_label="Credencial principal · Dispositivo A1",
        organization_id="org_continuum_br",
    ),
    "guardian_a1_alt": SyntheticGuardianProfile(
        person_id="person:a1",
        display_name="Beatriz Nogueira · Guardiã A1",
        credential_label="Segunda credencial / outro dispositivo (mesma pessoa A1)",
        organization_id="org_continuum_br",
    ),
    "guardian_a2": SyntheticGuardianProfile(
        person_id="person:a2",
        display_name="Eduardo Ramos · Guardião A2",
        credential_label="Credencial principal · Dispositivo A2",
        organization_id="org_continuum_br",
    ),
    "guardian_a3": SyntheticGuardianProfile(
        person_id="person:a3",
        display_name="Patrícia Lopes · Guardiã A3",
        credential_label="Credencial principal · Dispositivo A3",
        organization_id="org_continuum_br",
    ),
    "guardian_a4_replacement": SyntheticGuardianProfile(
        person_id="person:a4",
        display_name="Renato Azevedo · Guardião substituto A4",
        credential_label="Credencial principal · Substituto A4",
        organization_id="org_continuum_br",
    ),
    "guardian_outsider": SyntheticGuardianProfile(
        person_id="person:outsider",
        display_name="Marcos Silva · Pessoa não atribuída",
        credential_label="Conta externa ao plano",
        organization_id="org_continuum_br",
    ),
    "guardian_other_org": SyntheticGuardianProfile(
        person_id="person:other_org",
        display_name="Camila Torres · Guardiã outra instituição",
        credential_label="Credencial instituição B",
        organization_id="org_other_demo",
    ),
}


class GuardianSessionStart(BaseModel):
    model_config = ConfigDict(extra="forbid")
    profile: GuardianProfileId = "guardian_a1"


class GuardianProfileView(BaseModel):
    person_id: str
    display_name: str
    credential_label: str
    organization_id: str


class GuardianConfirmationCommand(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_plan_version: Annotated[int, Field(strict=True, ge=1, le=2147483647)]
    expected_snapshot_digest: Annotated[str, Field(min_length=64, max_length=64)]
    note: Annotated[str | None, Field(max_length=500)] = None


class GuardianDivergenceCommand(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reason_code: Literal[
        "HOLDER_ALIVE_SUSPECTED",
        "DOCUMENT_INCONSISTENCY",
        "BENEFICIARY_DISPUTE",
    ] = "HOLDER_ALIVE_SUSPECTED"
    description: Annotated[str, Field(min_length=5, max_length=500)]


class ReplaceGuardianCommand(BaseModel):
    model_config = ConfigDict(extra="forbid")
    replace_person_id: Annotated[str, Field(min_length=1, max_length=64)]
    replacement_person_id: Annotated[str, Field(min_length=1, max_length=64)] = "person:a4"
    replacement_display_name: Annotated[str, Field(min_length=2, max_length=120)] = (
        "Renato Azevedo · Guardião substituto A4"
    )
    reason: Annotated[str, Field(min_length=5, max_length=400)]


class AssignedGuardianView(BaseModel):
    person_id: str
    display_name: str
    status: Literal["ACTIVE", "REPLACED"]
    assigned_revision: int
    confirmed_current_snapshot: bool


class GuardianConfirmationView(BaseModel):
    id: UUID
    person_id: str
    display_name: str
    credential_label: str
    plan_version: int
    guardian_revision: int
    snapshot_digest: str
    status: Literal["ACTIVE", "SUPERSEDED"]
    counts_toward_quorum: bool
    note: str | None
    confirmed_at: datetime


class GuardianCaseSummaryView(BaseModel):
    case_id: UUID
    organization_id: str
    holder_name: str
    plan_version: int
    case_status: CaseStatus
    guardian_revision: int
    snapshot_digest: str
    quorum_threshold: int = QUORUM_THRESHOLD
    eligible_guardians_count: int = ELIGIBLE_GUARDIANS_COUNT
    active_confirmations_count: int
    quorum_reached: bool
    quorum_reached_at: datetime | None
    authorization_granted: Literal[False] = False
    current_actor_assigned: bool
    current_actor_confirmed: bool


class GuardianCaseDetailView(GuardianCaseSummaryView):
    guardians: list[AssignedGuardianView]
    confirmations: list[GuardianConfirmationView]
    privacy_notice: str
    quorum_notice: str


@dataclass(frozen=True)
class QuorumSnapshotInput:
    person_id: str
    snapshot_digest: str
    status: Literal["ACTIVE", "SUPERSEDED"]


@dataclass(frozen=True)
class QuorumEvaluation:
    distinct_confirmed_persons: frozenset[str]
    active_confirmations_count: int
    quorum_threshold: int
    quorum_reached: bool
    authorization_granted: Literal[False]


def now() -> datetime:
    return datetime.now(UTC)


def compute_guardian_snapshot_digest(
    *,
    case_id: UUID,
    plan_version: int,
    guardian_revision: int,
    active_person_ids: list[str],
) -> str:
    canonical = json.dumps(
        {
            "case_id": str(case_id),
            "plan_version": plan_version,
            "guardian_revision": guardian_revision,
            "active_guardians": sorted(set(active_person_ids)),
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    return digest(canonical)


def evaluate_guardian_quorum(
    *,
    active_guardian_person_ids: set[str],
    confirmations: list[QuorumSnapshotInput],
    current_snapshot_digest: str,
    threshold: int = QUORUM_THRESHOLD,
) -> QuorumEvaluation:
    """Count only distinct active guardians whose confirmation matches the active snapshot."""
    valid_persons = frozenset(
        item.person_id
        for item in confirmations
        if item.status == "ACTIVE"
        and item.snapshot_digest == current_snapshot_digest
        and item.person_id in active_guardian_person_ids
    )
    count = len(valid_persons)
    return QuorumEvaluation(
        distinct_confirmed_persons=valid_persons,
        active_confirmations_count=count,
        quorum_threshold=threshold,
        quorum_reached=count >= threshold,
        authorization_granted=False,
    )


def attach_default_guardians(
    db: Session, case: DemoSuccessionCase, timestamp: datetime
) -> list[DemoCaseGuardian]:
    rows: list[DemoCaseGuardian] = []
    for person_id, display_name in DEFAULT_FAMILY_A_GUARDIANS:
        row = DemoCaseGuardian(
            id=uuid4(),
            case_id=case.id,
            organization_id=case.organization_id,
            person_id=person_id,
            display_name=display_name,
            status="ACTIVE",
            assigned_revision=1,
            assigned_at=timestamp,
        )
        db.add(row)
        rows.append(row)
    case.guardian_revision = 1
    case.guardian_snapshot_digest = compute_guardian_snapshot_digest(
        case_id=case.id,
        plan_version=case.plan_version,
        guardian_revision=1,
        active_person_ids=[row.person_id for row in rows],
    )
    case.guardian_quorum_reached_at = None
    return rows


def start_guardian_session(
    db: Session, profile: GuardianProfileId
) -> tuple[str, DemoGuardianSession]:
    actor = SYNTHETIC_GUARDIANS[profile]
    token = token_urlsafe(32)
    session = DemoGuardianSession(
        token_digest=digest(token),
        person_id=actor.person_id,
        display_name=actor.display_name,
        credential_label=actor.credential_label,
        organization_id=actor.organization_id,
        expires_at=now() + timedelta(seconds=GUARDIAN_SESSION_SECONDS),
    )
    db.add(session)
    return token, session


def load_guardian_session(db: Session, raw_token: str | None) -> DemoGuardianSession:
    if raw_token is not None and len(raw_token) == 43 and raw_token.isascii():
        session = db.scalar(
            select(DemoGuardianSession).where(
                DemoGuardianSession.token_digest == digest(raw_token),
                DemoGuardianSession.expires_at > now(),
            )
        )
        if session is not None:
            return session
    raise PlanError(401, "GUARDIAN_SESSION_REQUIRED", "Inicie uma sessão de guardião de demo.")


def clear_guardian_session(db: Session, raw_token: str | None) -> None:
    if raw_token is not None and len(raw_token) == 43 and raw_token.isascii():
        session = db.get(DemoGuardianSession, digest(raw_token))
        if session is not None:
            db.delete(session)


def guardian_profile_view(session: DemoGuardianSession) -> GuardianProfileView:
    return GuardianProfileView(
        person_id=session.person_id,
        display_name=session.display_name,
        credential_label=session.credential_label,
        organization_id=session.organization_id,
    )


def _case_status_literal(value: str) -> CaseStatus:
    return parse_case_status(value)


def _holder_name(db: Session, case: DemoSuccessionCase) -> str:
    holder = db.scalar(select(DemoSession).where(DemoSession.plan_id == case.plan_id))
    if holder is None:
        return "Titular sintético"
    return session_plan(holder).holder_name


def _build_case_detail(
    db: Session,
    case: DemoSuccessionCase,
    actor_person_id: str,
) -> GuardianCaseDetailView:
    guardians = list(
        db.scalars(
            select(DemoCaseGuardian)
            .where(DemoCaseGuardian.case_id == case.id)
            .order_by(DemoCaseGuardian.assigned_revision.asc(), DemoCaseGuardian.person_id.asc())
        )
    )
    confirmations = list(
        db.scalars(
            select(DemoGuardianConfirmation)
            .where(DemoGuardianConfirmation.case_id == case.id)
            .order_by(DemoGuardianConfirmation.confirmed_at.desc())
        )
    )
    active_person_ids = {item.person_id for item in guardians if item.status == "ACTIVE"}
    evaluation = evaluate_guardian_quorum(
        active_guardian_person_ids=active_person_ids,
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

    quorum_notice = (
        "Quórum de guardiões atingido (2 de 3 pessoas distintas) para o snapshot atual. "
        "Atenção: quórum NÃO é autorização de pagamento nem movimenta cotas."
        if evaluation.quorum_reached
        else (
            f"Contagem atual: {evaluation.active_confirmations_count} de "
            f"{len(active_person_ids)} guardiões distintos "
            f"(mínimo de {QUORUM_THRESHOLD}). Quórum não autoriza operação."
        )
    )

    return GuardianCaseDetailView(
        case_id=case.id,
        organization_id=case.organization_id,
        holder_name=_holder_name(db, case),
        plan_version=case.plan_version,
        case_status=_case_status_literal(case.case_status),
        guardian_revision=case.guardian_revision,
        snapshot_digest=case.guardian_snapshot_digest,
        quorum_threshold=QUORUM_THRESHOLD,
        eligible_guardians_count=len(active_person_ids),
        active_confirmations_count=evaluation.active_confirmations_count,
        quorum_reached=evaluation.quorum_reached,
        quorum_reached_at=case.guardian_quorum_reached_at,
        authorization_granted=False,
        current_actor_assigned=actor_person_id in active_person_ids,
        current_actor_confirmed=actor_person_id in evaluation.distinct_confirmed_persons,
        guardians=[
            AssignedGuardianView(
                person_id=item.person_id,
                display_name=item.display_name,
                status="ACTIVE" if item.status == "ACTIVE" else "REPLACED",
                assigned_revision=item.assigned_revision,
                confirmed_current_snapshot=(
                    item.status == "ACTIVE"
                    and item.person_id in evaluation.distinct_confirmed_persons
                ),
            )
            for item in guardians
        ],
        confirmations=[
            GuardianConfirmationView(
                id=item.id,
                person_id=item.person_id,
                display_name=item.display_name,
                credential_label=item.credential_label,
                plan_version=item.plan_version,
                guardian_revision=item.guardian_revision,
                snapshot_digest=item.snapshot_digest,
                status="ACTIVE" if item.status == "ACTIVE" else "SUPERSEDED",
                counts_toward_quorum=(
                    item.status == "ACTIVE"
                    and item.snapshot_digest == case.guardian_snapshot_digest
                    and item.person_id in active_person_ids
                ),
                note=item.note,
                confirmed_at=item.confirmed_at,
            )
            for item in confirmations
        ],
        privacy_notice=(
            "Por privacidade, detalhes patrimoniais, quantidade de cotas e alocações dos "
            "beneficiários não são exibidos no portal de guardiões."
        ),
        quorum_notice=quorum_notice,
    )


def list_guardian_cases(
    db: Session, guardian_token: str | None
) -> list[GuardianCaseSummaryView]:
    actor = load_guardian_session(db, guardian_token)
    cases = list(
        db.scalars(
            select(DemoSuccessionCase)
            .where(DemoSuccessionCase.organization_id == actor.organization_id)
            .order_by(DemoSuccessionCase.reported_at.desc())
            .limit(25)
        )
    )
    results: list[GuardianCaseSummaryView] = []
    for case in cases:
        detail = _build_case_detail(db, case, actor.person_id)
        results.append(
            GuardianCaseSummaryView.model_validate(
                detail.model_dump(
                    exclude={"guardians", "confirmations", "privacy_notice", "quorum_notice"}
                )
            )
        )
    return results


def read_guardian_case(
    db: Session, guardian_token: str | None, case_id: UUID
) -> GuardianCaseDetailView:
    actor = load_guardian_session(db, guardian_token)
    case = db.scalar(
        select(DemoSuccessionCase).where(
            DemoSuccessionCase.id == case_id,
            DemoSuccessionCase.organization_id == actor.organization_id,
        )
    )
    if case is None:
        raise PlanError(404, "CASE_NOT_FOUND", "Caso não encontrado nesta organização.")
    return _build_case_detail(db, case, actor.person_id)


def submit_guardian_confirmation(
    db: Session,
    guardian_token: str | None,
    case_id: UUID,
    key: UUID,
    command: GuardianConfirmationCommand,
) -> GuardianCaseDetailView:
    actor = load_guardian_session(db, guardian_token)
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

    active_guardians = list(
        db.scalars(
            select(DemoCaseGuardian).where(
                DemoCaseGuardian.case_id == case.id,
                DemoCaseGuardian.status == "ACTIVE",
            )
        )
    )
    active_person_ids = {item.person_id for item in active_guardians}
    if actor.person_id not in active_person_ids:
        raise PlanError(
            403,
            "GUARDIAN_NOT_ASSIGNED",
            "Esta pessoa não é um guardião ativo atribuído a este caso.",
        )

    command_digest = digest(command.model_dump_json())
    receipt = db.get(DemoGuardianConfirmationReceipt, (case.id, actor.person_id, str(key)))
    if receipt is not None:
        if receipt.request_digest != command_digest:
            raise PlanError(
                409, "IDEMPOTENCY_CONFLICT", "Chave já usada com outra confirmação."
            )
        return GuardianCaseDetailView.model_validate(receipt.response_snapshot)

    if command.expected_plan_version != case.plan_version:
        raise PlanError(
            409,
            "STALE_PLAN_VERSION",
            "Confirmação vinculada a uma versão obsoleta do plano; recarregue o caso.",
            current_plan_version=case.plan_version,
        )

    if command.expected_snapshot_digest != case.guardian_snapshot_digest:
        raise PlanError(
            409,
            "STALE_SNAPSHOT",
            "Snapshot obsoleto (guardiões ou versão alterados). Recarregue antes de confirmar.",
            current_guardian_revision=case.guardian_revision,
        )

    existing = db.scalar(
        select(DemoGuardianConfirmation).where(
            DemoGuardianConfirmation.case_id == case.id,
            DemoGuardianConfirmation.person_id == actor.person_id,
            DemoGuardianConfirmation.snapshot_digest == case.guardian_snapshot_digest,
            DemoGuardianConfirmation.status == "ACTIVE",
        )
    )
    if existing is not None:
        raise PlanError(
            409,
            "DUPLICATE_GUARDIAN_CONFIRMATION",
            "Esta mesma pessoa já confirmou o snapshot atual e não conta duas vezes no quórum.",
        )

    prior_confirmations = list(
        db.scalars(
            select(DemoGuardianConfirmation).where(
                DemoGuardianConfirmation.case_id == case.id,
                DemoGuardianConfirmation.snapshot_digest == case.guardian_snapshot_digest,
                DemoGuardianConfirmation.status == "ACTIVE",
            )
        )
    )
    previous_count = len(
        {item.person_id for item in prior_confirmations if item.person_id in active_person_ids}
    )

    timestamp = now()
    correlation_id = str(uuid4())
    cleaned_note = command.note.strip() if command.note and command.note.strip() else None
    db.add(
        DemoGuardianConfirmation(
            id=uuid4(),
            case_id=case.id,
            organization_id=case.organization_id,
            person_id=actor.person_id,
            display_name=actor.display_name,
            credential_label=actor.credential_label,
            plan_version=case.plan_version,
            guardian_revision=case.guardian_revision,
            snapshot_digest=case.guardian_snapshot_digest,
            status="ACTIVE",
            note=cleaned_note,
            confirmed_at=timestamp,
        )
    )
    new_count = previous_count + 1
    db.add(
        DemoAuditEvent(
            id=uuid4(),
            organization_id=case.organization_id,
            case_id=case.id,
            actor_id=actor.person_id,
            actor_role="GUARDIAN",
            action="GUARDIAN_CONFIRMED",
            previous_state=f"QUORUM_{previous_count}_OF_{len(active_person_ids)}",
            new_state=f"QUORUM_{new_count}_OF_{len(active_person_ids)}",
            policy_version=case_policy_tag(case),
            correlation_id=correlation_id,
            created_at=timestamp,
        )
    )

    if new_count >= QUORUM_THRESHOLD and case.guardian_quorum_reached_at is None:
        case.guardian_quorum_reached_at = timestamp
        db.add(
            DemoAuditEvent(
                id=uuid4(),
                organization_id=case.organization_id,
                case_id=case.id,
                actor_id=actor.person_id,
                actor_role="GUARDIAN",
                action="GUARDIAN_QUORUM_REACHED",
                previous_state="QUORUM_PENDING",
                new_state="QUORUM_REACHED_NOT_AUTHORIZED",
                policy_version=case_policy_tag(case),
                correlation_id=correlation_id,
                created_at=timestamp,
            )
        )

    db.flush()
    detail = _build_case_detail(db, case, actor.person_id)
    db.add(
        DemoGuardianConfirmationReceipt(
            case_id=case.id,
            person_id=actor.person_id,
            key=str(key),
            request_digest=command_digest,
            response_snapshot=detail.model_dump(mode="json"),
        )
    )
    return detail


def replace_case_guardian(
    db: Session,
    analyst_token: str | None,
    case_id: UUID,
    command: ReplaceGuardianCommand,
) -> GuardianCaseDetailView:
    actor = load_analyst_session(db, analyst_token)
    if actor.actor_role != "ANALYST":
        raise PlanError(
            403,
            "ANALYST_ROLE_REQUIRED",
            "Apenas um analista autorizado pode registrar substituição de guardião.",
        )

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

    guardians = list(
        db.scalars(
            select(DemoCaseGuardian).where(
                DemoCaseGuardian.case_id == case.id,
                DemoCaseGuardian.status == "ACTIVE",
            )
        )
    )
    target = next(
        (item for item in guardians if item.person_id == command.replace_person_id), None
    )
    if target is None:
        raise PlanError(404, "GUARDIAN_NOT_FOUND", "Guardião ativo não encontrado neste caso.")
    if any(item.person_id == command.replacement_person_id for item in guardians):
        raise PlanError(
            422,
            "DUPLICATE_GUARDIAN",
            "O guardião substituto já está ativo neste caso.",
        )

    timestamp = now()
    previous_revision = case.guardian_revision
    next_revision = previous_revision + 1
    target.status = "REPLACED"

    replacement = DemoCaseGuardian(
        id=uuid4(),
        case_id=case.id,
        organization_id=case.organization_id,
        person_id=command.replacement_person_id,
        display_name=command.replacement_display_name.strip(),
        status="ACTIVE",
        assigned_revision=next_revision,
        assigned_at=timestamp,
    )
    db.add(replacement)

    prior_confirmations = list(
        db.scalars(
            select(DemoGuardianConfirmation).where(
                DemoGuardianConfirmation.case_id == case.id,
                DemoGuardianConfirmation.status == "ACTIVE",
            )
        )
    )
    for confirmation in prior_confirmations:
        confirmation.status = "SUPERSEDED"

    next_active_ids = [
        item.person_id for item in guardians if item.id != target.id
    ] + [replacement.person_id]
    case.guardian_revision = next_revision
    case.guardian_snapshot_digest = compute_guardian_snapshot_digest(
        case_id=case.id,
        plan_version=case.plan_version,
        guardian_revision=next_revision,
        active_person_ids=next_active_ids,
    )
    case.guardian_quorum_reached_at = None

    db.add(
        DemoAuditEvent(
            id=uuid4(),
            organization_id=case.organization_id,
            case_id=case.id,
            actor_id=actor.actor_id,
            actor_role=actor.actor_role,
            action="GUARDIAN_REPLACED",
            previous_state=f"GUARDIAN_REV_{previous_revision}",
            new_state=f"GUARDIAN_REV_{next_revision}",
            policy_version=case_policy_tag(case),
            correlation_id=str(uuid4()),
            created_at=timestamp,
        )
    )
    db.flush()
    return _build_case_detail(db, case, replacement.person_id)


def report_guardian_divergence(
    db: Session,
    guardian_token: str | None,
    case_id: UUID,
    command: GuardianDivergenceCommand,
) -> GuardianCaseDetailView:
    """Allow an active assigned guardian to refuse confirmation and suspend the case (DISPUTED)."""
    actor = load_guardian_session(db, guardian_token)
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

    assigned = db.scalar(
        select(DemoCaseGuardian).where(
            DemoCaseGuardian.case_id == case.id,
            DemoCaseGuardian.person_id == actor.person_id,
            DemoCaseGuardian.status == "ACTIVE",
        )
    )
    if assigned is None:
        raise PlanError(
            403,
            "GUARDIAN_NOT_ASSIGNED",
            "Apenas um guardião ativo atribuído ao caso pode reportar divergência.",
        )

    settled = db.scalar(
        select(DemoSettlementOrder.id).where(DemoSettlementOrder.case_id == case.id).limit(1)
    )
    if settled is not None:
        raise PlanError(
            409,
            "ALREADY_SETTLED",
            "Não é possível abrir divergência após a liquidação simulada concluída.",
        )

    timestamp = now()
    previous_status = case.case_status
    db.add(
        DemoCaseContestation(
            id=uuid4(),
            case_id=case.id,
            organization_id=case.organization_id,
            reason_code=command.reason_code,
            description=command.description.strip(),
            opened_by=actor.person_id,
            opened_by_name=actor.display_name,
            opened_at=timestamp,
            status="OPEN",
            resolved_by=None,
            resolved_by_name=None,
            resolved_at=None,
            resolution_note=None,
        )
    )
    case.case_status = "DISPUTED"
    case.challenge_started_at = None
    case.challenge_until = None
    db.add(
        DemoAuditEvent(
            id=uuid4(),
            organization_id=case.organization_id,
            case_id=case.id,
            actor_id=actor.person_id,
            actor_role="GUARDIAN",
            action="GUARDIAN_DIVERGENCE_REPORTED",
            previous_state=previous_status,
            new_state="DISPUTED",
            policy_version=case_policy_tag(case),
            correlation_id=str(uuid4()),
            created_at=timestamp,
        )
    )
    db.flush()
    return _build_case_detail(db, case, actor.person_id)
