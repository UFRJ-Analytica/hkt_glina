from datetime import UTC, datetime, timedelta
from hashlib import sha256
from secrets import token_urlsafe
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import ActivationReceipt, DemoSession, DemoSuccessionCase, DemoTemplate
from app.schemas import Activation, Plan, PlanSnapshot, Version

SESSION_SECONDS = 3600
# Private receipt metadata; older receipts lack trustworthy activation timestamps.
ACTIVATED_AT_KEY = "_activated_at"


class PlanError(Exception):
    def __init__(self, status: int, code: str, message: str, **details: int | str) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.details = details


def digest(value: str) -> str:
    return sha256(value.encode()).hexdigest()


def find_session(db: Session, raw_token: str | None, *, lock: bool = False) -> DemoSession | None:
    if raw_token is not None and len(raw_token) == 43:
        query = select(DemoSession).where(DemoSession.token_digest == digest(raw_token))
        session = db.scalar(query.with_for_update() if lock else query)
        if session is not None and session.expires_at > datetime.now(UTC):
            return session
    return None


def load_session(db: Session, raw_token: str | None, *, lock: bool = False) -> DemoSession:
    session = find_session(db, raw_token, lock=lock)
    if session is None:
        raise PlanError(401, "DEMO_SESSION_REQUIRED", "Inicie uma sessão de demonstração.")
    return session


def session_plan(session: DemoSession) -> Plan:
    return Plan.model_validate({**session.snapshot, "plan_id": session.plan_id})


def start_session(db: Session, raw_token: str | None) -> tuple[str, DemoSession]:
    if raw_token is not None and (current := find_session(db, raw_token)) is not None:
        return raw_token, current

    return _create_fresh_session(db)


def reset_session(db: Session) -> tuple[str, DemoSession]:
    """Create a brand-new isolated demo session for this browser without affecting other users."""
    return _create_fresh_session(db)


def _create_fresh_session(db: Session) -> tuple[str, DemoSession]:
    template = db.get(DemoTemplate, "augusto")
    if template is None:
        raise PlanError(503, "DEMO_NOT_SEEDED", "Os dados sintéticos não foram inicializados.")
    plan = PlanSnapshot.model_validate(template.snapshot)
    token = token_urlsafe(32)
    session = DemoSession(
        token_digest=digest(token),
        plan_id=uuid4(),
        expires_at=datetime.now(UTC) + timedelta(seconds=SESSION_SECONDS),
        revision=plan.revision,
        snapshot=plan.model_dump(mode="json"),
    )
    db.add(session)
    return token, session


def activate_plan(db: Session, token: str | None, key: str, command: Activation) -> Plan:
    session = load_session(db, token, lock=True)
    if command.expected_plan_id != session.plan_id:
        raise PlanError(409, "STALE_PLAN", "Revise o plano desta sessão antes de ativar.")
    # The authenticated row already scopes the receipt to this plan. Keep legacy digests replayable.
    command_digest = digest(command.model_dump_json(exclude={"expected_plan_id"}))
    receipt = db.get(ActivationReceipt, (session.token_digest, key))
    if receipt is not None:
        if command_digest != receipt.request_digest:
            raise PlanError(409, "IDEMPOTENCY_CONFLICT", "Chave já usada com outro comando.")
        return Plan.model_validate({**receipt.snapshot, "plan_id": session.plan_id})
    if db.scalar(select(DemoSuccessionCase.id).filter_by(plan_id=session.plan_id)) is not None:
        raise PlanError(409, "PLAN_FROZEN", "O plano está vinculado a um caso sucessório.")
    if command.expected_revision != session.revision:
        raise PlanError(
            409,
            "STALE_REVISION",
            "Recarregue o plano antes de ativar.",
            current_revision=session.revision,
        )

    plan = session_plan(session)
    if command.beneficiaries is not None:
        next_beneficiaries = [
            b.model_copy(update={"name": b.name.strip()}) for b in command.beneficiaries
        ]
        eligible = {beneficiary.id for beneficiary in next_beneficiaries}
    else:
        next_beneficiaries = plan.beneficiaries
        eligible = {beneficiary.id for beneficiary in plan.beneficiaries}

    submitted = {item.beneficiary_id for item in command.allocations}
    if submitted - eligible:
        raise PlanError(422, "UNKNOWN_BENEFICIARY", "Beneficiário desconhecido neste plano.")
    if eligible - submitted:
        raise PlanError(422, "INCOMPLETE_ALLOCATIONS", "Informe a alocação de cada beneficiário.")

    plan.beneficiaries = next_beneficiaries
    plan.revision += 1
    plan.versions[0].status = "SUPERSEDED"
    plan.versions.insert(
        0,
        Version(
            number=plan.versions[0].number + 1,
            status="ACTIVE",
            allocations=command.allocations,
        ),
    )
    snapshot = plan.model_dump(mode="json", exclude={"plan_id"})
    session.revision = plan.revision
    session.snapshot = snapshot
    db.add(
        ActivationReceipt(
            token_digest=session.token_digest,
            key=key,
            request_digest=command_digest,
            snapshot={**snapshot, ACTIVATED_AT_KEY: datetime.now(UTC).isoformat()},
        )
    )
    return plan
