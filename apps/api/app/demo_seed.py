"""Idempotent showcase seed for public demo (Family A + Family B + real fallback event)."""

import os
from datetime import UTC, datetime, timedelta
from secrets import token_urlsafe
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.db import (
    DemoAuditEvent,
    DemoCaseEvidence,
    DemoCaseGuardian,
    DemoGuardianConfirmation,
    DemoSession,
    DemoSuccessionCase,
    DemoTelemetryEvent,
    DemoTemplate,
    connect,
)
from app.evidence import attach_synthetic_evidences
from app.extraction import PROMPT_VERSION, CaseFacts, run_extraction
from app.guardians import attach_default_guardians, compute_guardian_snapshot_digest
from app.plans import digest, session_plan
from app.policies import POLICY_A_V1, POLICY_B_V1
from app.schemas import Allocation, Beneficiary, Plan, PlanSnapshot, Position, Version

DEMO_ORG_ID = "org_continuum_br"


def ensure_demo_showcase_seeded(engine: Engine) -> dict[str, bool]:
    """Ensure Family A (with real fallback + 1/3 guardian) and Family B exist once."""
    created = {"family_a": False, "family_b": False}
    timestamp = datetime.now(UTC)

    with Session(engine) as db, db.begin():
        has_a = db.scalar(
            select(DemoSuccessionCase.id)
            .where(
                DemoSuccessionCase.organization_id == DEMO_ORG_ID,
                DemoSuccessionCase.family_code == "A",
            )
            .limit(1)
        )
        if has_a is None:
            _seed_family_a(db, timestamp)
            created["family_a"] = True

        has_b = db.scalar(
            select(DemoSuccessionCase.id)
            .where(
                DemoSuccessionCase.organization_id == DEMO_ORG_ID,
                DemoSuccessionCase.family_code == "B",
            )
            .limit(1)
        )
        if has_b is None:
            _seed_family_b(db, timestamp)
            created["family_b"] = True

    return created


def _seed_family_a(db: Session, timestamp: datetime) -> None:
    template = db.get(DemoTemplate, "augusto")
    if template is not None:
        snapshot = PlanSnapshot.model_validate(template.snapshot)
        plan_payload = snapshot.model_dump(mode="json")
        revision = snapshot.revision
    else:
        fallback = PlanSnapshot(
            holder_name="Augusto Almeida",
            position=Position(
                label="Cotas Continuum",
                custodian_location="Exterior (fictício)",
                units=1000,
            ),
            beneficiaries=[
                Beneficiary(id="marina", name="Marina"),
                Beneficiary(id="pedro", name="Pedro"),
            ],
            versions=[
                Version(
                    number=2,
                    status="ACTIVE",
                    allocations=[
                        Allocation(beneficiary_id="marina", bps=6000),
                        Allocation(beneficiary_id="pedro", bps=4000),
                    ],
                ),
                Version(
                    number=1,
                    status="SUPERSEDED",
                    allocations=[
                        Allocation(beneficiary_id="marina", bps=5000),
                        Allocation(beneficiary_id="pedro", bps=5000),
                    ],
                ),
            ],
            revision=2,
        )
        plan_payload = fallback.model_dump(mode="json")
        revision = fallback.revision

    plan_id = uuid4()
    holder = DemoSession(
        token_digest=digest(token_urlsafe(32)),
        plan_id=plan_id,
        expires_at=timestamp + timedelta(days=30),
        revision=revision,
        snapshot=plan_payload,
    )
    db.add(holder)
    db.flush()

    plan = session_plan(holder)
    case = DemoSuccessionCase(
        id=uuid4(),
        plan_id=plan_id,
        organization_id=DEMO_ORG_ID,
        case_status="VERIFYING",
        evidences_verified_at=None,
        guardian_revision=1,
        guardian_snapshot_digest="",
        guardian_quorum_reached_at=None,
        family_code="A",
        structure_jurisdiction="A",
        beneficiary_jurisdiction="A",
        policy_id=POLICY_A_V1.policy_id,
        policy_version=POLICY_A_V1.version,
        has_minor=False,
        minor_beneficiary_name=None,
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
        plan_version=2,
        plan_revision=revision,
        beneficiary_id="pedro",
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
    attach_default_guardians(db, case, timestamp)

    # Record 1 real extraction fallback on the English custodian statement for /operacao showcase.
    statement = next(
        (ev for ev in evidences if ev.document_type == "CUSTODIAN_STATEMENT"), evidences[-1]
    )
    facts = CaseFacts(
        holder_name=plan.holder_name,
        beneficiary_id="pedro",
        beneficiary_name="Pedro",
        position_label=plan.position.label,
        custodian_location=plan.position.custodian_location,
        position_units=plan.position.units,
    )
    outcome = run_extraction(
        "CUSTODIAN_STATEMENT",
        statement.raw_content,
        facts,
        simulate_failure="PROVIDER_TIMEOUT",
    )
    statement.extraction_status = outcome.extraction_status
    statement.extraction_payload = outcome.payload.model_dump(mode="json")

    corr_id = str(uuid4())
    db.add(
        DemoTelemetryEvent(
            id=uuid4(),
            organization_id=DEMO_ORG_ID,
            case_id=case.id,
            evidence_id=statement.id,
            stage="DOCUMENT_EXTRACTION",
            provider=outcome.provider,
            prompt_version=PROMPT_VERSION,
            outcome=outcome.outcome,
            failure_type=outcome.failure_type,
            fallback_used=outcome.fallback_used,
            duration_ms=outcome.duration_ms,
            correlation_id=corr_id,
            created_at=timestamp,
        )
    )
    db.add(
        DemoAuditEvent(
            id=uuid4(),
            organization_id=DEMO_ORG_ID,
            case_id=case.id,
            actor_id="system:demo_seed",
            actor_role="SYSTEM",
            action="EVIDENCE_EXTRACTION_FALLBACK",
            previous_state="UPLOADED",
            new_state="MANUAL_FALLBACK",
            policy_version=f"{POLICY_A_V1.policy_id}@{POLICY_A_V1.version}",
            correlation_id=corr_id,
            created_at=timestamp,
        )
    )

    # Pre-confirm 1 guardian (A1) so /guardiao shows 1/3 ready to test A1-alt (409) & A2 (2/3).
    db.add(
        DemoGuardianConfirmation(
            id=uuid4(),
            case_id=case.id,
            organization_id=DEMO_ORG_ID,
            person_id="person:a1",
            display_name="Beatriz Nogueira · Guardiã A1",
            credential_label="Credencial principal · Dispositivo A1",
            plan_version=case.plan_version,
            guardian_revision=case.guardian_revision,
            snapshot_digest=case.guardian_snapshot_digest,
            status="ACTIVE",
            note="Confirmação inicial da demonstração (1 de 3).",
            confirmed_at=timestamp,
        )
    )
    db.add(
        DemoAuditEvent(
            id=uuid4(),
            organization_id=DEMO_ORG_ID,
            case_id=case.id,
            actor_id="person:a1",
            actor_role="GUARDIAN",
            action="GUARDIAN_CONFIRMED",
            previous_state="QUORUM_0_OF_3",
            new_state="QUORUM_1_OF_3",
            policy_version=f"{POLICY_A_V1.policy_id}@{POLICY_A_V1.version}",
            correlation_id=str(uuid4()),
            created_at=timestamp,
        )
    )


def _seed_family_b(db: Session, timestamp: datetime) -> None:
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
        organization_id=DEMO_ORG_ID,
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
        reported_at=timestamp - timedelta(minutes=5),
        invitation_digest=digest(token_urlsafe(32)),
        invitation_expires_at=timestamp + timedelta(hours=2),
        redeemed_at=timestamp,
        beneficiary_session_digest=digest(token_urlsafe(32)),
        beneficiary_session_expires_at=timestamp + timedelta(hours=2),
    )
    db.add(case)
    db.flush()

    evidences: list[DemoCaseEvidence] = attach_synthetic_evidences(db, case, plan, timestamp)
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
                organization_id=DEMO_ORG_ID,
                person_id=pid,
                display_name=display_name,
                status="ACTIVE",
                assigned_revision=1,
                assigned_at=timestamp,
            )
        )

    for pid, display_name in guardians_b[:2]:
        db.add(
            DemoGuardianConfirmation(
                id=uuid4(),
                case_id=case.id,
                organization_id=DEMO_ORG_ID,
                person_id=pid,
                display_name=display_name,
                credential_label=f"Credencial sintética {pid}",
                plan_version=1,
                guardian_revision=1,
                snapshot_digest=snapshot_digest,
                status="ACTIVE",
                note="Confirmação inicial do cenário comparativo B.",
                confirmed_at=timestamp,
            )
        )

    db.add(
        DemoAuditEvent(
            id=uuid4(),
            organization_id=DEMO_ORG_ID,
            case_id=case.id,
            actor_id="system:demo_seed",
            actor_role="SYSTEM",
            action="FAMILY_B_SCENARIO_LOADED",
            previous_state="NONE",
            new_state="REVIEWING",
            policy_version=f"{POLICY_B_V1.policy_id}@{POLICY_B_V1.version}",
            correlation_id=str(uuid4()),
            created_at=timestamp,
        )
    )


def main() -> None:
    if os.getenv("DEMO_MODE") != "1":
        raise SystemExit("DEMO_MODE=1 is required to seed synthetic demo data.")
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise SystemExit("DATABASE_URL is required.")
    engine = connect(database_url)
    try:
        result = ensure_demo_showcase_seeded(engine)
        print(f"Continuum demo seed complete: {result}")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
