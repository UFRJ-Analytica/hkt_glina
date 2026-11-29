from datetime import UTC, datetime, timedelta
from secrets import token_urlsafe
from typing import Annotated, Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import ActivationReceipt, DemoAuditEvent, DemoSession, DemoSuccessionCase
from app.evidence import attach_synthetic_evidences, case_policy_tag
from app.extraction import REQUIRED_DOCUMENT_TYPES, allocate_units
from app.guardians import attach_default_guardians
from app.plans import ACTIVATED_AT_KEY, PlanError, digest, load_session, session_plan
from app.policies import CaseStatus, parse_case_status

BENEFICIARY_COOKIE = "continuum_beneficiary"
INVITATION_LIFETIME = timedelta(minutes=15)
BENEFICIARY_SESSION_SECONDS = 3600
Token = Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{43}$")]


class ReportEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_plan_id: UUID
    expected_revision: Annotated[int, Field(strict=True, ge=1, le=2147483647)]


class RedeemInvitation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    # Invalid tokens receive the same response as expired and consumed tokens.
    token: str


class CaseView(BaseModel):
    case_id: UUID
    plan_version: int
    status: CaseStatus = "REPORTED"
    invitation_status: Literal["PENDING", "REDEEMED", "EXPIRED"]


class CaseReport(CaseView):
    invitation_token: Token | None


class BeneficiaryIdentityView(BaseModel):
    id: str
    name: str


class BeneficiaryAllocationView(BaseModel):
    bps: int
    units: int
    position_label: str
    custodian_location: str


class BeneficiaryVerificationView(BaseModel):
    accepted_evidences: int
    required_evidences: int
    origin_status: Literal["NOT_CONSULTED", "SOURCE_VERIFIED", "SOURCE_REJECTED"]


class BeneficiaryView(BaseModel):
    status: Literal["IDENTITY_PENDING", "VERIFIED"] = "IDENTITY_PENDING"
    case_id: UUID | None = None
    plan_version: int | None = None
    beneficiary: BeneficiaryIdentityView | None = None
    allocation: BeneficiaryAllocationView | None = None
    verification: BeneficiaryVerificationView | None = None


def now() -> datetime:
    return datetime.now(UTC)


def case_view(case: DemoSuccessionCase) -> CaseView:
    status: Literal["PENDING", "REDEEMED", "EXPIRED"] = "PENDING"
    if case.redeemed_at is not None:
        status = "REDEEMED"
    elif case.invitation_expires_at <= now():
        status = "EXPIRED"
    return CaseView(
        case_id=case.id,
        plan_version=case.plan_version,
        status=parse_case_status(case.case_status),
        invitation_status=status,
    )


def read_case(db: Session, holder_token: str | None) -> CaseView:
    holder = load_session(db, holder_token)
    case = db.scalar(select(DemoSuccessionCase).filter_by(plan_id=holder.plan_id))
    if case is None:
        raise PlanError(404, "CASE_NOT_FOUND", "Nenhum evento sucessório foi comunicado.")
    return case_view(case)


def report_case(
    db: Session, holder_token: str | None, key: UUID, command: ReportEvent
) -> CaseReport:
    holder = load_session(db, holder_token, lock=True)
    if holder.plan_id != command.expected_plan_id:
        raise PlanError(409, "STALE_PLAN", "Revise o plano desta sessão antes de comunicar.")
    case = db.scalar(select(DemoSuccessionCase).filter_by(plan_id=holder.plan_id))
    if case is not None:
        if case.report_key != key:
            raise PlanError(409, "CASE_ALREADY_REPORTED", "Já existe um evento para este plano.")
        if case.plan_revision != command.expected_revision:
            raise PlanError(409, "IDEMPOTENCY_CONFLICT", "Chave já usada com outro comando.")
        return CaseReport(**case_view(case).model_dump(), invitation_token=None)
    if holder.revision != command.expected_revision:
        raise PlanError(
            409,
            "STALE_REVISION",
            "Recarregue o plano antes de comunicar.",
            current_revision=holder.revision,
        )

    plan = session_plan(holder)
    version = next((item for item in plan.versions if item.status == "ACTIVE"), None)
    if version is None or not any(a.beneficiary_id == "pedro" for a in version.allocations):
        raise PlanError(
            409, "PLAN_NOT_ELIGIBLE", "Não há uma versão ativa com o beneficiário demo."
        )

    token = token_urlsafe(32)
    timestamp = now()
    case = DemoSuccessionCase(
        id=uuid4(),
        plan_id=holder.plan_id,
        organization_id="org_continuum_br",
        case_status="REPORTED",
        evidences_verified_at=None,
        guardian_revision=1,
        guardian_snapshot_digest="",
        guardian_quorum_reached_at=None,
        plan_version=version.number,
        plan_revision=holder.revision,
        beneficiary_id="pedro",
        report_key=key,
        reported_at=timestamp,
        invitation_digest=digest(token),
        invitation_expires_at=timestamp + INVITATION_LIFETIME,
    )
    db.add(case)
    db.flush()
    # The case trail requires a case ID; project real activations from this holder's receipts.
    receipts = select(ActivationReceipt).filter_by(token_digest=holder.token_digest)
    for receipt in db.scalars(receipts):
        activated_at = receipt.snapshot.get(ACTIVATED_AT_KEY)
        if activated_at is None:
            continue
        number = receipt.snapshot["versions"][0]["number"]
        db.add(
            DemoAuditEvent(
                id=uuid4(),
                organization_id=case.organization_id,
                case_id=case.id,
                actor_id="holder:demo",
                actor_role="HOLDER",
                action="PLAN_VERSION_ACTIVATED",
                previous_state=f"PLAN_VERSION_{number - 1}_ACTIVE",
                new_state=f"PLAN_VERSION_{number}_ACTIVE",
                policy_version="NOT_APPLICABLE",
                correlation_id=str(uuid4()),
                created_at=datetime.fromisoformat(activated_at),
            )
        )
    db.add(
        DemoAuditEvent(
            id=uuid4(),
            organization_id=case.organization_id,
            case_id=case.id,
            actor_id="holder:demo",
            actor_role="HOLDER",
            action="SUCCESSION_EVENT_REPORTED",
            previous_state="NONE",
            new_state="REPORTED",
            policy_version=case_policy_tag(case),
            correlation_id=str(uuid4()),
            created_at=timestamp,
        )
    )
    attach_synthetic_evidences(db, case, plan, timestamp)
    attach_default_guardians(db, case, timestamp)
    return CaseReport(**case_view(case).model_dump(), invitation_token=token)


def redeem_invitation(db: Session, token: str) -> str:
    unavailable = PlanError(404, "INVITATION_UNAVAILABLE", "Convite indisponível.")
    if len(token) != 43 or not token.isascii():
        raise unavailable
    case = db.scalar(
        select(DemoSuccessionCase).filter_by(invitation_digest=digest(token)).with_for_update()
    )
    timestamp = now()
    if case is None or case.redeemed_at is not None or case.invitation_expires_at <= timestamp:
        raise unavailable
    session_token = token_urlsafe(32)
    case.redeemed_at = timestamp
    case.beneficiary_session_digest = digest(session_token)
    case.beneficiary_session_expires_at = timestamp + timedelta(seconds=BENEFICIARY_SESSION_SECONDS)
    db.add(
        DemoAuditEvent(
            id=uuid4(),
            organization_id=case.organization_id,
            case_id=case.id,
            actor_id=case.beneficiary_id,
            actor_role="BENEFICIARY",
            action="INVITATION_REDEEMED",
            previous_state="PENDING",
            new_state="REDEEMED",
            policy_version=case_policy_tag(case),
            correlation_id=str(uuid4()),
            created_at=timestamp,
        )
    )
    return session_token


def read_beneficiary(db: Session, token: str | None) -> BeneficiaryView:
    if token is not None and len(token) == 43 and token.isascii():
        case = db.scalar(
            select(DemoSuccessionCase).where(
                DemoSuccessionCase.beneficiary_session_digest == digest(token),
                DemoSuccessionCase.beneficiary_session_expires_at > now(),
            )
        )
        if case is not None:
            if case.evidences_verified_at is None:
                return BeneficiaryView(status="IDENTITY_PENDING")
            holder = db.scalar(select(DemoSession).where(DemoSession.plan_id == case.plan_id))
            if holder is None:
                raise PlanError(404, "CASE_NOT_FOUND", "Caso indisponível.")
            plan = session_plan(holder)
            version = next(
                (item for item in plan.versions if item.number == case.plan_version), None
            )
            beneficiary = next(
                (person for person in plan.beneficiaries if person.id == case.beneficiary_id),
                None,
            )
            allocation = (
                next(
                    (
                        item
                        for item in version.allocations
                        if item.beneficiary_id == case.beneficiary_id
                    ),
                    None,
                )
                if version is not None
                else None
            )
            if version is None or beneficiary is None or allocation is None:
                raise PlanError(404, "ALLOCATION_NOT_FOUND", "Alocação indisponível.")
            unit_map = allocate_units(plan.position.units, version.allocations)
            return BeneficiaryView(
                status="VERIFIED",
                case_id=case.id,
                plan_version=case.plan_version,
                beneficiary=BeneficiaryIdentityView(id=beneficiary.id, name=beneficiary.name),
                allocation=BeneficiaryAllocationView(
                    bps=allocation.bps,
                    units=unit_map[beneficiary.id],
                    position_label=plan.position.label,
                    custodian_location=plan.position.custodian_location,
                ),
                verification=BeneficiaryVerificationView(
                    accepted_evidences=len(REQUIRED_DOCUMENT_TYPES),
                    required_evidences=len(REQUIRED_DOCUMENT_TYPES),
                    origin_status="NOT_CONSULTED",
                ),
            )
    raise PlanError(401, "BENEFICIARY_SESSION_REQUIRED", "Abra um convite válido.")
