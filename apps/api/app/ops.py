from datetime import UTC, datetime, timedelta
from secrets import token_urlsafe
from typing import Literal
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import DemoOpsSession, DemoSuccessionCase, DemoTelemetryEvent
from app.llm import load_llm_config
from app.plans import PlanError, digest
from app.policies import CaseStatus, parse_case_status

OPS_COOKIE = "continuum_ops"
OPS_SESSION_SECONDS = 3600


class OpsProfileView(BaseModel):
    actor_id: str
    actor_name: str
    scope_notice: str


class DependencyHealthView(BaseModel):
    component: str
    status: Literal["ACTIVE", "FIXTURE_MODE", "NOT_CONFIGURED"]
    detail: str


class OpsExceptionItemView(BaseModel):
    id: str
    category: Literal["TECHNICAL_FALLBACK", "BUSINESS_PENDING"]
    organization_id: str
    case_ref: str
    family_code: str
    policy_id: str
    last_state: str
    owner: str
    summary: str
    next_action: str
    correlation_id: str | None
    occurred_at: datetime


class OpsTelemetryRowView(BaseModel):
    id: UUID
    organization_id: str
    case_ref: str
    stage: str
    provider: str
    prompt_version: str
    outcome: str
    failure_type: str | None
    fallback_used: bool
    duration_ms: int
    correlation_id: str
    created_at: datetime


class OpsAggregatesView(BaseModel):
    window_label: str
    total_cases: int
    cases_by_status: dict[str, int]
    total_extraction_runs: int
    fallback_runs: int


class OpsOverviewView(BaseModel):
    selected_organization_id: str | None
    organizations: list[str]
    privacy_boundary: str
    dependencies: list[DependencyHealthView]
    aggregates: OpsAggregatesView
    exceptions: list[OpsExceptionItemView]
    recent_telemetry: list[OpsTelemetryRowView]


class OpsCorrelatedEventView(BaseModel):
    correlation_id: str
    organization_id: str
    case_ref: str
    case_status: CaseStatus
    family_code: str
    policy_id: str
    stage: str
    provider: str
    prompt_version: str
    outcome: str
    failure_type: str | None
    fallback_used: bool
    duration_ms: int
    owner: str
    next_action: str
    occurred_at: datetime
    privacy_boundary: str


def now() -> datetime:
    return datetime.now(UTC)


def start_ops_session(db: Session) -> tuple[str, DemoOpsSession]:
    token = token_urlsafe(32)
    session = DemoOpsSession(
        token_digest=digest(token),
        actor_id="ops:renata",
        actor_name="Renata Lima · Operação Continuum",
        expires_at=now() + timedelta(seconds=OPS_SESSION_SECONDS),
    )
    db.add(session)
    return token, session


def load_ops_session(db: Session, raw_token: str | None) -> DemoOpsSession:
    if raw_token is not None and len(raw_token) == 43 and raw_token.isascii():
        session = db.scalar(
            select(DemoOpsSession).where(
                DemoOpsSession.token_digest == digest(raw_token),
                DemoOpsSession.expires_at > now(),
            )
        )
        if session is not None:
            return session
    raise PlanError(401, "OPS_SESSION_REQUIRED", "Inicie uma sessão de operação Continuum.")


def clear_ops_session(db: Session, raw_token: str | None) -> None:
    if raw_token is not None and len(raw_token) == 43 and raw_token.isascii():
        session = db.get(DemoOpsSession, digest(raw_token))
        if session is not None:
            db.delete(session)


def ops_profile_view(session: DemoOpsSession) -> OpsProfileView:
    return OpsProfileView(
        actor_id=session.actor_id,
        actor_name=session.actor_name,
        scope_notice=(
            "Console interno sanitizado: sem acesso a documentos da família, nomes pessoais, "
            "prompts ou aprovação de casos."
        ),
    )


def _dependencies_snapshot() -> list[DependencyHealthView]:
    llm = load_llm_config()
    if llm.provider == "anthropic" and llm.api_key:
        ai_dep = DependencyHealthView(
            component="IA documental e explicação (Anthropic Claude)",
            status="ACTIVE",
            detail=(
                f"Provedor Anthropic configurado (modelo {llm.model}) com validação rígida de "
                "schema/source_span e fallback manual automático."
            ),
        )
    else:
        ai_dep = DependencyHealthView(
            component="IA documental e explicação",
            status="FIXTURE_MODE",
            detail=(
                "Modo fixture determinística (ANTHROPIC_API_KEY ausente); configure a chave no "
                "ambiente para ativar Anthropic Claude com fallback manual."
            ),
        )
    return [
        DependencyHealthView(
            component="PostgreSQL (persistência e livro-razão demo)",
            status="ACTIVE",
            detail="Conexão ativa e transacional para estados, auditoria e simulação.",
        ),
        ai_dep,
        DependencyHealthView(
            component="Verificação notarial externa (e-Notariado / CNB-CF)",
            status="NOT_CONFIGURED",
            detail="Não configurada nesta demo; origem marcada como NOT_CONSULTED.",
        ),
        DependencyHealthView(
            component="Blockchain / liquidação on-chain",
            status="NOT_CONFIGURED",
            detail="Não configurada nesta entrega; sem transações on-chain nem hashes fictícios.",
        ),
    ]


def classify_business_pending(case: DemoSuccessionCase) -> tuple[str, str] | None:
    """Return (summary, next_action) if the case represents a normal client-side pending state."""
    status = parse_case_status(case.case_status)
    if status == "DISPUTED":
        return (
            "Contestação aberta no caso (bloqueio de negócio ativo).",
            "Pendência da instituição cliente: analista distinto deve resolver a contestação.",
        )
    if status == "SUSPENDED":
        return (
            "Caso suspenso por revogação posterior ao evento.",
            "Pendência da instituição cliente: revisão manual do conflito de revogação.",
        )
    if status == "REVIEWING" and case.policy_id == "B-SUCCESSION":
        return (
            "Caso B aguardando revisão final do analista e/ou aprovação de representante de menor.",
            "Pendência normal de negócio na regra B — não é falha da IA nem da infraestrutura.",
        )
    if status == "VERIFYING":
        return (
            "Conferência documental em andamento na instituição cliente.",
            "Aguardar conferência manual das evidências pelo analista autorizado.",
        )
    return None


def read_ops_overview(
    db: Session, ops_token: str | None, *, organization_id: str | None = None
) -> OpsOverviewView:
    load_ops_session(db, ops_token)
    all_cases = list(
        db.scalars(select(DemoSuccessionCase).order_by(DemoSuccessionCase.reported_at.desc()))
    )
    all_telemetry = list(
        db.scalars(
            select(DemoTelemetryEvent)
            .order_by(DemoTelemetryEvent.created_at.desc())
            .limit(100)
        )
    )

    organizations = sorted(
        {item.organization_id for item in all_cases}
        | {item.organization_id for item in all_telemetry}
        | {"org_continuum_br"}
    )

    filtered_cases = (
        [item for item in all_cases if item.organization_id == organization_id]
        if organization_id
        else all_cases
    )
    filtered_telemetry = (
        [item for item in all_telemetry if item.organization_id == organization_id]
        if organization_id
        else all_telemetry
    )
    cases_by_id = {item.id: item for item in all_cases}

    exceptions: list[OpsExceptionItemView] = []
    for event in filtered_telemetry:
        if not event.fallback_used:
            continue
        linked = cases_by_id.get(event.case_id)
        exceptions.append(
            OpsExceptionItemView(
                id=str(event.id),
                category="TECHNICAL_FALLBACK",
                organization_id=event.organization_id,
                case_ref=str(event.case_id)[:8],
                family_code=linked.family_code if linked else "?",
                policy_id=linked.policy_id if linked else "UNKNOWN",
                last_state=f"{event.stage}:{event.outcome}",
                owner="Equipe Continuum · Plataforma",
                summary=(
                    f"Fallback manual acionado em {event.stage} "
                    f"(falha: {event.failure_type or 'UNSPECIFIED'}, provedor: {event.provider})."
                ),
                next_action=(
                    "Inspecionar indisponibilidade/schema do extrator; a revisão manual da "
                    "instituição permanece disponível sem bloquear o analista."
                ),
                correlation_id=event.correlation_id,
                occurred_at=event.created_at,
            )
        )

    for case in filtered_cases:
        classified = classify_business_pending(case)
        if classified is None:
            continue
        summary, next_action = classified
        exceptions.append(
            OpsExceptionItemView(
                id=f"biz-{case.id}",
                category="BUSINESS_PENDING",
                organization_id=case.organization_id,
                case_ref=str(case.id)[:8],
                family_code=case.family_code,
                policy_id=case.policy_id,
                last_state=case.case_status,
                owner="Instituição cliente (analista)",
                summary=summary,
                next_action=next_action,
                correlation_id=None,
                occurred_at=case.reported_at,
            )
        )

    exceptions.sort(key=lambda item: item.occurred_at, reverse=True)

    counts: dict[str, int] = {}
    for case in filtered_cases:
        counts[case.case_status] = counts.get(case.case_status, 0) + 1

    return OpsOverviewView(
        selected_organization_id=organization_id,
        organizations=organizations,
        privacy_boundary=(
            "Zero documento bruto, zero prompt e zero dado pessoal da família são expostos na "
            "operação interna. Organizações atuam apenas como filtro operacional."
        ),
        dependencies=_dependencies_snapshot(),
        aggregates=OpsAggregatesView(
            window_label="Sessão atual do ambiente de demonstração (denominador real persistido)",
            total_cases=len(filtered_cases),
            cases_by_status=counts,
            total_extraction_runs=len(filtered_telemetry),
            fallback_runs=sum(1 for item in filtered_telemetry if item.fallback_used),
        ),
        exceptions=exceptions,
        recent_telemetry=[
            OpsTelemetryRowView(
                id=item.id,
                organization_id=item.organization_id,
                case_ref=str(item.case_id)[:8],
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
            for item in filtered_telemetry[:25]
        ],
    )


def read_correlated_event(
    db: Session, ops_token: str | None, correlation_id: str
) -> OpsCorrelatedEventView:
    load_ops_session(db, ops_token)
    event = db.scalar(
        select(DemoTelemetryEvent).where(DemoTelemetryEvent.correlation_id == correlation_id)
    )
    if event is None:
        raise PlanError(404, "TELEMETRY_EVENT_NOT_FOUND", "Evento correlacionado não encontrado.")
    case = db.get(DemoSuccessionCase, event.case_id)
    if case is None:
        raise PlanError(404, "CASE_NOT_FOUND", "Caso associado não encontrado.")

    return OpsCorrelatedEventView(
        correlation_id=event.correlation_id,
        organization_id=event.organization_id,
        case_ref=str(case.id)[:8],
        case_status=parse_case_status(case.case_status),
        family_code=case.family_code,
        policy_id=case.policy_id,
        stage=event.stage,
        provider=event.provider,
        prompt_version=event.prompt_version,
        outcome=event.outcome,
        failure_type=event.failure_type,
        fallback_used=event.fallback_used,
        duration_ms=event.duration_ms,
        owner=(
            "Equipe Continuum · Plataforma"
            if event.fallback_used
            else "Execução normal · Sem ação técnica"
        ),
        next_action=(
            "Acompanhar estabilidade do extrator; a instituição segue com revisão manual sem "
            "acesso da equipe Continuum aos documentos."
            if event.fallback_used
            else "Nenhuma exceção técnica registrada nesta execução."
        ),
        occurred_at=event.created_at,
        privacy_boundary=(
            "Evento sanitizado: apenas metadados operacionais. Conteúdo documental, nomes e "
            "valores extraídos são omitidos por construção."
        ),
    )
