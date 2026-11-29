import json
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.llm import LLMConfig, LLMProviderError, call_anthropic_json, load_llm_config
from app.policies import DecisionOutcome, DecisionReason, PolicyDefinition

EXPLAIN_PROMPT_VERSION = "decision-explain-v1.0"

ALLOWED_BASE_RULE_PATHS: frozenset[str] = frozenset(
    {
        "policy.required_evidence",
        "policy.guardians.threshold",
        "policy.analyst_review_required",
        "policy.challenge_period_seconds",
        "policy.minor.representative_required",
        "policy.minor.direct_receipt_allowed",
        "policy.settlement.lockup_days",
        "policy.settlement.early_redemption_penalty_bps",
        "policy.jurisdiction_matrix",
        "case.contestations",
        "case.revocation",
    }
)


class _LLMExplanationCandidate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    outcome: DecisionOutcome
    summary_pt: Annotated[str, Field(min_length=15, max_length=900)]
    pending_items: Annotated[list[str], Field(max_length=12)]
    next_steps: Annotated[list[str], Field(min_length=1, max_length=12)]
    cited_rule_paths: Annotated[list[str], Field(max_length=12)]


class DecisionExplanationView(BaseModel):
    provider_mode: Literal["LLM", "TEMPLATE_FALLBACK"]
    provider: Literal["ANTHROPIC", "TEMPLATE"]
    model_label: str
    prompt_version: str = EXPLAIN_PROMPT_VERSION
    policy_id: str
    policy_version: str
    outcome: DecisionOutcome
    summary_pt: str
    pending_items: list[str]
    next_steps: list[str]
    cited_rule_paths: list[str]
    fallback_used: bool
    failure_type: str | None
    disclaimer: str


def _template_explanation(
    *,
    policy_id: str,
    policy_version: str,
    outcome: DecisionOutcome,
    reasons: list[DecisionReason],
    next_steps: list[str],
    provider: Literal["ANTHROPIC", "TEMPLATE"],
    failure_type: str | None,
) -> DecisionExplanationView:
    cited = sorted({item.rule_path for item in reasons}) or ["policy.challenge_period_seconds"]
    if outcome == "AUTHORIZED":
        summary = (
            f"A decisão determinística sob a política fictícia {policy_id} v{policy_version} "
            "está AUTORIZADA: todos os pré-requisitos foram atendidos e a janela encerrou sem "
            "contestação ou revogação. Nenhuma movimentação foi executada automaticamente."
        )
    elif outcome == "BLOCKED":
        summary = (
            f"A decisão determinística sob a política fictícia {policy_id} v{policy_version} "
            f"está BLOQUEADA por {len(reasons)} impedimento(s) objetivo(s). "
            "A execução permanece suspensa até resolução humana."
        )
    else:
        summary = (
            f"A decisão determinística sob a política fictícia {policy_id} v{policy_version} "
            f"está PENDENTE ({len(reasons)} requisito(s) em aberto). "
            "Nenhuma regra jurídica de país real foi inferida."
        )

    return DecisionExplanationView(
        provider_mode="TEMPLATE_FALLBACK",
        provider=provider,
        model_label="deterministic-template-v1",
        prompt_version=EXPLAIN_PROMPT_VERSION,
        policy_id=policy_id,
        policy_version=policy_version,
        outcome=outcome,
        summary_pt=summary,
        pending_items=[f"{item.code}: {item.message}" for item in reasons],
        next_steps=list(next_steps),
        cited_rule_paths=cited,
        fallback_used=failure_type is not None,
        failure_type=failure_type,
        disclaimer=(
            "Explicação auxiliar sobre regra fictícia do laboratório; não altera o resultado "
            "determinístico nem constitui parecer jurídico."
        ),
    )


def explain_case_decision(
    *,
    policy: PolicyDefinition | None,
    policy_id: str,
    policy_version: str,
    outcome: DecisionOutcome,
    execution_allowed: bool,
    reasons: list[DecisionReason],
    next_steps: list[str],
    challenge_remaining_seconds: int,
    llm_config: LLMConfig | None = None,
) -> DecisionExplanationView:
    config = llm_config if llm_config is not None else load_llm_config()
    if config.provider != "anthropic":
        return _template_explanation(
            policy_id=policy_id,
            policy_version=policy_version,
            outcome=outcome,
            reasons=reasons,
            next_steps=next_steps,
            provider="TEMPLATE",
            failure_type=None,
        )

    valid_rule_paths = ALLOWED_BASE_RULE_PATHS | {item.rule_path for item in reasons}
    system_prompt = (
        "Você é um assistente explicativo do Continuum (Hacklab Glina 2026). "
        "Explique em português claro a decisão DETERMINÍSTICA fornecida, com base EXCLUSIVA "
        "na política fictícia fornecida. NUNCA altere o campo 'outcome', NUNCA invente leis "
        "de países reais e NUNCA cite caminhos de regra fora da lista permitida. "
        "Responda APENAS com um objeto JSON válido no formato:\n"
        "{\n"
        f'  "outcome": "{outcome}",\n'
        '  "summary_pt": string (resumo claro em português deixando explícito que a regra é fictícia),\n'
        '  "pending_items": [string],\n'
        '  "next_steps": [string],\n'
        '  "cited_rule_paths": [string] (apenas caminhos da lista permitida)\n'
        "}"
    )
    sanitized_context = {
        "policy": policy.model_dump(mode="json") if policy else None,
        "decision": {
            "policy_id": policy_id,
            "policy_version": policy_version,
            "outcome": outcome,
            "execution_allowed": execution_allowed,
            "challenge_remaining_seconds": challenge_remaining_seconds,
            "reasons": [item.model_dump(mode="json") for item in reasons],
            "next_steps": next_steps,
        },
        "allowed_rule_paths": sorted(valid_rule_paths),
    }

    try:
        raw_json = call_anthropic_json(
            system_prompt=system_prompt,
            user_prompt=json.dumps(sanitized_context, ensure_ascii=False),
            config=config,
            max_tokens=900,
        )
        candidate = _LLMExplanationCandidate.model_validate(raw_json)
        if candidate.outcome != outcome:
            raise LLMProviderError(
                "OUTCOME_MISMATCH",
                "Modelo tentou divergir do outcome determinístico.",
            )
        if any(path not in valid_rule_paths for path in candidate.cited_rule_paths):
            raise LLMProviderError(
                "INVALID_RULE_PATH",
                "Modelo citou rule_path inexistente na política.",
            )
        return DecisionExplanationView(
            provider_mode="LLM",
            provider="ANTHROPIC",
            model_label=config.model,
            prompt_version=EXPLAIN_PROMPT_VERSION,
            policy_id=policy_id,
            policy_version=policy_version,
            outcome=outcome,
            summary_pt=candidate.summary_pt,
            pending_items=candidate.pending_items,
            next_steps=candidate.next_steps,
            cited_rule_paths=candidate.cited_rule_paths,
            fallback_used=False,
            failure_type=None,
            disclaimer=(
                "Explicação gerada via Anthropic Claude sobre a decisão determinística de regra "
                "fictícia; a IA não decide direitos nem altera o resultado."
            ),
        )
    except (LLMProviderError, ValidationError) as exc:
        failure_type = (
            exc.failure_type if isinstance(exc, LLMProviderError) else "INVALID_SCHEMA"
        )
        return _template_explanation(
            policy_id=policy_id,
            policy_version=policy_version,
            outcome=outcome,
            reasons=reasons,
            next_steps=next_steps,
            provider="ANTHROPIC",
            failure_type=failure_type,
        )
