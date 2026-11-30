import json
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal

from pydantic import BaseModel

from app.plans import digest

CaseStatus = Literal[
    "REPORTED",
    "VERIFYING",
    "REVIEWING",
    "CHALLENGE_WINDOW",
    "AUTHORIZED",
    "DISPUTED",
    "SUSPENDED",
    "REJECTED",
]
DecisionOutcome = Literal["PENDING", "BLOCKED", "AUTHORIZED"]
JurisdictionCode = Literal["A", "B"]


class MinorPolicyRule(BaseModel):
    representative_required: bool
    additional_review_required: bool
    direct_receipt_allowed: bool


class SettlementPolicyRule(BaseModel):
    portability_allowed: bool
    redemption_allowed: bool
    lockup_days: int
    early_redemption_penalty_bps: int


class PolicyDefinition(BaseModel):
    schema_version: int = 1
    policy_id: str
    version: str
    fictional: Literal[True] = True
    display_name: str
    summary: str
    required_evidence: list[str]
    guardian_eligible_count: int
    guardian_threshold: int
    distinct_persons: Literal[True] = True
    analyst_review_required: bool
    challenge_period_seconds: int
    minor: MinorPolicyRule
    settlement: SettlementPolicyRule
    digest: str = ""


class DecisionReason(BaseModel):
    code: str
    rule_path: str
    message: str
    blocking: bool


class JurisdictionMatrixEntry(BaseModel):
    structure_jurisdiction: str
    beneficiary_jurisdiction: str
    resolved_policy_id: str | None
    resolved_policy_version: str | None
    note: str


def _with_digest(policy: PolicyDefinition) -> PolicyDefinition:
    canonical = json.dumps(
        policy.model_dump(mode="json", exclude={"digest"}),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return policy.model_copy(update={"digest": digest(canonical)})


POLICY_A_V1 = _with_digest(
    PolicyDefinition(
        policy_id="A-SUCCESSION",
        version="1.0.0",
        display_name="Jurisdição fictícia A — v1.0.0",
        summary=(
            "Cenário didático A: exige conferência documental, 2 de 3 guardiões distintos e "
            "janela de contestação de 60 s sem disputas. Não exige parecer adicional de analista "
            "para iniciar a janela."
        ),
        required_evidence=["EVENT_NOTICE", "RELATIONSHIP", "CUSTODIAN_STATEMENT"],
        guardian_eligible_count=3,
        guardian_threshold=2,
        analyst_review_required=False,
        challenge_period_seconds=60,
        minor=MinorPolicyRule(
            representative_required=True,
            additional_review_required=False,
            direct_receipt_allowed=False,
        ),
        settlement=SettlementPolicyRule(
            portability_allowed=True,
            redemption_allowed=True,
            lockup_days=90,
            early_redemption_penalty_bps=200,
        ),
    )
)

POLICY_B_V1 = _with_digest(
    PolicyDefinition(
        policy_id="B-SUCCESSION",
        version="1.0.0",
        display_name="Jurisdição fictícia B — v1.0.0",
        summary=(
            "Cenário didático B: exige conferência documental, 2 de 3 guardiões distintos, "
            "revisão final obrigatória de analista, representação aprovada para menor (proibido "
            "recebimento direto) e janela de contestação de 120 s."
        ),
        required_evidence=["EVENT_NOTICE", "RELATIONSHIP", "CUSTODIAN_STATEMENT", "ANALYST_REVIEW"],
        guardian_eligible_count=3,
        guardian_threshold=2,
        analyst_review_required=True,
        challenge_period_seconds=120,
        minor=MinorPolicyRule(
            representative_required=True,
            additional_review_required=True,
            direct_receipt_allowed=False,
        ),
        settlement=SettlementPolicyRule(
            portability_allowed=True,
            redemption_allowed=True,
            lockup_days=180,
            early_redemption_penalty_bps=400,
        ),
    )
)

POLICIES_BY_ID: dict[str, PolicyDefinition] = {
    POLICY_A_V1.policy_id: POLICY_A_V1,
    POLICY_B_V1.policy_id: POLICY_B_V1,
}

JURISDICTION_MATRIX: tuple[JurisdictionMatrixEntry, ...] = (
    JurisdictionMatrixEntry(
        structure_jurisdiction="A",
        beneficiary_jurisdiction="A",
        resolved_policy_id=POLICY_A_V1.policy_id,
        resolved_policy_version=POLICY_A_V1.version,
        note="Combinação A→A aplica regra didática A v1.0.0.",
    ),
    JurisdictionMatrixEntry(
        structure_jurisdiction="A",
        beneficiary_jurisdiction="B",
        resolved_policy_id=POLICY_B_V1.policy_id,
        resolved_policy_version=POLICY_B_V1.version,
        note="Combinação A→B aplica regra didática B v1.0.0 (mais restritiva).",
    ),
    JurisdictionMatrixEntry(
        structure_jurisdiction="B",
        beneficiary_jurisdiction="B",
        resolved_policy_id=POLICY_B_V1.policy_id,
        resolved_policy_version=POLICY_B_V1.version,
        note="Combinação B→B aplica regra didática B v1.0.0.",
    ),
    JurisdictionMatrixEntry(
        structure_jurisdiction="B",
        beneficiary_jurisdiction="A",
        resolved_policy_id=None,
        resolved_policy_version=None,
        note="Combinação B→A não configurada: exige revisão humana e bloqueia execução.",
    ),
)


def resolve_jurisdiction_policy(
    structure_jurisdiction: str, beneficiary_jurisdiction: str
) -> PolicyDefinition | None:
    pair = (structure_jurisdiction.upper(), beneficiary_jurisdiction.upper())
    if pair == ("A", "A"):
        return POLICY_A_V1
    if pair in (("A", "B"), ("B", "B")):
        return POLICY_B_V1
    return None


def parse_case_status(value: str) -> CaseStatus:
    valid: set[str] = {
        "REPORTED",
        "VERIFYING",
        "REVIEWING",
        "CHALLENGE_WINDOW",
        "AUTHORIZED",
        "DISPUTED",
        "SUSPENDED",
        "REJECTED",
    }
    if value in valid:
        return value  # type: ignore[return-value]
    return "REPORTED"


@dataclass(frozen=True)
class PolicyEvaluationFacts:
    structure_jurisdiction: str
    beneficiary_jurisdiction: str
    evidences_accepted: int
    evidences_required: int
    distinct_guardians_confirmed: int
    analyst_review_approved: bool
    has_minor: bool
    minor_representative_approved: bool
    open_contestations: int
    upheld_contestations: int
    plan_revoked: bool
    challenge_started_at: datetime | None
    challenge_until: datetime | None


@dataclass(frozen=True)
class PolicyEvaluationResult:
    policy: PolicyDefinition | None
    outcome: DecisionOutcome
    execution_allowed: bool
    recommended_case_status: CaseStatus
    reasons: list[DecisionReason]
    next_steps: list[str]
    should_start_challenge_window: bool
    computed_challenge_until: datetime | None
    challenge_remaining_seconds: int


def evaluate_policy_decision(
    facts: PolicyEvaluationFacts,
    evaluated_at: datetime,
    *,
    policy_override: PolicyDefinition | None = None,
) -> PolicyEvaluationResult:
    policy = (
        policy_override
        if policy_override is not None
        else resolve_jurisdiction_policy(
            facts.structure_jurisdiction, facts.beneficiary_jurisdiction
        )
    )
    reasons: list[DecisionReason] = []
    next_steps: list[str] = []

    if facts.plan_revoked:
        reasons.append(
            DecisionReason(
                code="PLAN_REVOKED",
                rule_path="case.revocation",
                message=(
                    "Instrução sucessória revogada após abertura do caso; "
                    "qualquer execução pendente está suspensa para revisão humana."
                ),
                blocking=True,
            )
        )
        next_steps.append(
            "Caso suspenso por revogação: revisar conflito manualmente antes de qualquer decisão."
        )

    if facts.upheld_contestations > 0:
        reasons.append(
            DecisionReason(
                code="CONTESTATION_UPHELD",
                rule_path="case.contestations",
                message="Contestação julgada procedente; o caso está bloqueado sem execução.",
                blocking=True,
            )
        )
        next_steps.append("Contestação procedente registrada; nenhuma liquidação será autorizada.")

    if facts.open_contestations > 0:
        reasons.append(
            DecisionReason(
                code="ACTIVE_DISPUTE",
                rule_path="case.contestations",
                message=(
                    f"Há {facts.open_contestations} contestação(ões) aberta(s); "
                    "a execução pendente permanece suspensa até resolução por analista distinto."
                ),
                blocking=True,
            )
        )
        next_steps.append(
            "Resolver a contestação aberta com um analista distinto de quem a registrou."
        )

    if policy is None:
        reasons.append(
            DecisionReason(
                code="UNKNOWN_JURISDICTION_PAIR",
                rule_path="policy.jurisdiction_matrix",
                message=(
                    f"Combinação fictícia {facts.structure_jurisdiction}→"
                    f"{facts.beneficiary_jurisdiction} não possui política publicada; "
                    "revisão humana obrigatória."
                ),
                blocking=True,
            )
        )
        next_steps.append(
            "Encaminhar combinação de jurisdição não configurada para revisão institucional."
        )
        return PolicyEvaluationResult(
            policy=None,
            outcome="BLOCKED",
            execution_allowed=False,
            recommended_case_status="SUSPENDED" if facts.plan_revoked else "DISPUTED",
            reasons=reasons,
            next_steps=next_steps,
            should_start_challenge_window=False,
            computed_challenge_until=None,
            challenge_remaining_seconds=0,
        )

    if facts.evidences_accepted < facts.evidences_required:
        reasons.append(
            DecisionReason(
                code="EVIDENCES_PENDING",
                rule_path="policy.required_evidence",
                message=(
                    f"Conferência documental incompleta ({facts.evidences_accepted} de "
                    f"{facts.evidences_required} evidências obrigatórias aceitas)."
                ),
                blocking=False,
            )
        )
        next_steps.append(
            "Concluir a conferência humana das evidências obrigatórias em português e inglês."
        )

    if facts.distinct_guardians_confirmed < policy.guardian_threshold:
        reasons.append(
            DecisionReason(
                code="INSUFFICIENT_DISTINCT_GUARDIANS",
                rule_path="policy.guardians.threshold",
                message=(
                    f"Confirmações insuficientes: {facts.distinct_guardians_confirmed} de "
                    f"{policy.guardian_eligible_count} guardiões distintos "
                    f"(mínimo exigido: {policy.guardian_threshold})."
                ),
                blocking=False,
            )
        )
        next_steps.append(
            f"Aguardar confirmação de {policy.guardian_threshold} pessoas distintas no portal "
            "de guardiões."
        )

    if facts.has_minor and policy.minor.representative_required and not facts.minor_representative_approved:
        reasons.append(
            DecisionReason(
                code="MINOR_REPRESENTATIVE_MISSING",
                rule_path="policy.minor.representative_required",
                message=(
                    "Beneficiário menor identificado na regra fictícia: recebimento direto é "
                    "proibido e falta aprovação de representante elegível com revisão adicional."
                ),
                blocking=True,
            )
        )
        next_steps.append(
            "Registrar e aprovar representante elegível para o beneficiário menor (recebimento "
            "direto proibido)."
        )

    if policy.analyst_review_required and not facts.analyst_review_approved:
        reasons.append(
            DecisionReason(
                code="ANALYST_APPROVAL_MISSING",
                rule_path="policy.analyst_review_required",
                message=(
                    f"A política fictícia {policy.policy_id} v{policy.version} exige revisão final "
                    "de analista autorizado, mesmo com 2 confirmações distintas de guardiões."
                ),
                blocking=False,
            )
        )
        next_steps.append(
            "Registrar revisão final por analista institucional autorizado para iniciar a janela "
            f"de contestação de {policy.challenge_period_seconds} s."
        )

    if facts.plan_revoked:
        return PolicyEvaluationResult(
            policy=policy,
            outcome="BLOCKED",
            execution_allowed=False,
            recommended_case_status="SUSPENDED",
            reasons=reasons,
            next_steps=next_steps,
            should_start_challenge_window=False,
            computed_challenge_until=None,
            challenge_remaining_seconds=0,
        )

    if facts.upheld_contestations > 0:
        return PolicyEvaluationResult(
            policy=policy,
            outcome="BLOCKED",
            execution_allowed=False,
            recommended_case_status="REJECTED",
            reasons=reasons,
            next_steps=next_steps,
            should_start_challenge_window=False,
            computed_challenge_until=None,
            challenge_remaining_seconds=0,
        )

    if facts.open_contestations > 0:
        return PolicyEvaluationResult(
            policy=policy,
            outcome="BLOCKED",
            execution_allowed=False,
            recommended_case_status="DISPUTED",
            reasons=reasons,
            next_steps=next_steps,
            should_start_challenge_window=False,
            computed_challenge_until=None,
            challenge_remaining_seconds=0,
        )

    if reasons:
        has_blocking = any(item.blocking for item in reasons)
        status: CaseStatus = (
            "VERIFYING"
            if facts.evidences_accepted < facts.evidences_required
            else "REVIEWING"
        )
        return PolicyEvaluationResult(
            policy=policy,
            outcome="BLOCKED" if has_blocking else "PENDING",
            execution_allowed=False,
            recommended_case_status=status,
            reasons=reasons,
            next_steps=next_steps,
            should_start_challenge_window=False,
            computed_challenge_until=None,
            challenge_remaining_seconds=0,
        )

    # All preliminary prerequisites satisfied -> start or evaluate challenge window.
    if facts.challenge_until is None:
        challenge_until = evaluated_at + timedelta(seconds=policy.challenge_period_seconds)
        remaining = policy.challenge_period_seconds
        return PolicyEvaluationResult(
            policy=policy,
            outcome="PENDING",
            execution_allowed=False,
            recommended_case_status="CHALLENGE_WINDOW",
            reasons=[
                DecisionReason(
                    code="CHALLENGE_WINDOW_OPEN",
                    rule_path="policy.challenge_period_seconds",
                    message=(
                        f"Requisitos preliminares atendidos. Janela de contestação de demonstração "
                        f"iniciada ({remaining} s restantes)."
                    ),
                    blocking=False,
                )
            ],
            next_steps=[
                (
                    f"Aguardar o término da janela de contestação ({remaining} s) sem disputas "
                    "para liberar autorização."
                )
            ],
            should_start_challenge_window=True,
            computed_challenge_until=challenge_until,
            challenge_remaining_seconds=remaining,
        )

    remaining_seconds = max(0, int((facts.challenge_until - evaluated_at).total_seconds()))
    if evaluated_at < facts.challenge_until:
        return PolicyEvaluationResult(
            policy=policy,
            outcome="PENDING",
            execution_allowed=False,
            recommended_case_status="CHALLENGE_WINDOW",
            reasons=[
                DecisionReason(
                    code="CHALLENGE_WINDOW_OPEN",
                    rule_path="policy.challenge_period_seconds",
                    message=(
                        f"Janela de contestação em andamento ({remaining_seconds} s restantes); "
                        "execução só pode ser autorizada após o encerramento."
                    ),
                    blocking=False,
                )
            ],
            next_steps=[
                f"Aguardar {remaining_seconds} s ou registrar contestação caso haja divergência."
            ],
            should_start_challenge_window=False,
            computed_challenge_until=facts.challenge_until,
            challenge_remaining_seconds=remaining_seconds,
        )

    return PolicyEvaluationResult(
        policy=policy,
        outcome="AUTHORIZED",
        execution_allowed=True,
        recommended_case_status="AUTHORIZED",
        reasons=[],
        next_steps=[
            (
                "Todas as condições da política fictícia foram satisfeitas e a janela encerrou sem "
                "contestação. O caso está autorizado para a etapa de escolha/liquidação simulada "
                "(nenhuma cota foi movimentada ainda)."
            )
        ],
        should_start_challenge_window=False,
        computed_challenge_until=facts.challenge_until,
        challenge_remaining_seconds=0,
    )
