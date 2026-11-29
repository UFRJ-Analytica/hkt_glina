import pytest

from app import ai_explainer, extraction
from app.ai_explainer import explain_case_decision
from app.extraction import CaseFacts, run_extraction
from app.llm import LLMConfig, LLMProviderError, load_llm_config
from app.policies import POLICY_B_V1, DecisionReason


def _anthropic_config() -> LLMConfig:
    return LLMConfig(
        provider="anthropic",
        api_key="sk-ant-test-placeholder",
        model="claude-haiku-4-5-20251001",
        timeout_seconds=10.0,
    )


def _facts() -> CaseFacts:
    return CaseFacts(
        holder_name="Augusto Almeida",
        beneficiary_id="pedro",
        beneficiary_name="Pedro",
        position_label="Cotas Continuum",
        custodian_location="Exterior (fictício)",
        position_units=1000,
    )


def test_load_llm_config_detects_anthropic_key_and_respects_fixture_override(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    assert load_llm_config().provider == "fixture"

    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-demo-placeholder")
    cfg = load_llm_config()
    assert cfg.provider == "anthropic"
    assert cfg.api_key == "sk-ant-demo-placeholder"

    monkeypatch.setenv("LLM_PROVIDER", "fixture")
    assert load_llm_config().provider == "fixture"


def test_anthropic_extraction_validates_source_span_and_falls_back_on_hallucination_or_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    raw = (
        "Page 1\n"
        "Account holder: Augusto Almeida\n"
        "Custodian location: Exterior (fictício)\n"
        "Issuance jurisdiction: Jurisdiction A (fictional)\n"
        "Instrument: Cotas Continuum (DEMO-CC)\n"
        "Holdings quantity: 1,000 shares\n"
        "Statement date: 11/10/2026\n"
    )

    monkeypatch.setattr(
        extraction,
        "call_anthropic_json",
        lambda **_: {
            "auxiliary_summary_pt": "Resumo auxiliar em PT-BR sobre posição fictícia.",
            "fields": [
                {
                    "name": "account_holder",
                    "label": "Titular da conta",
                    "original_value": "Augusto Almeida",
                    "normalized_value": "Augusto Almeida",
                    "page": 1,
                    "source_span": "Account holder: Augusto Almeida",
                    "needs_confirmation": False,
                    "note": None,
                },
                {
                    "name": "statement_date",
                    "label": "Data do extrato",
                    "original_value": "11/10/2026",
                    "normalized_value": None,
                    "page": 1,
                    "source_span": "Statement date: 11/10/2026",
                    "needs_confirmation": True,
                    "note": "Data ambígua.",
                },
            ],
            "missing_fields": [],
            "inconsistencies": ["Data ambígua 11/10/2026."],
        },
    )
    ok = run_extraction(
        "CUSTODIAN_STATEMENT", raw, _facts(), llm_config=_anthropic_config()
    )
    assert ok.extraction_status == "EXTRACTED"
    assert ok.provider == "ANTHROPIC"
    assert ok.payload.provider_mode == "LLM"
    assert ok.payload.needs_review is True
    assert ok.fallback_used is False

    # Hallucinated source_span must fail closed to MANUAL_FALLBACK.
    monkeypatch.setattr(
        extraction,
        "call_anthropic_json",
        lambda **_: {
            "auxiliary_summary_pt": None,
            "fields": [
                {
                    "name": "account_holder",
                    "label": "Titular",
                    "original_value": "Augusto Almeida",
                    "normalized_value": "Augusto Almeida",
                    "page": 1,
                    "source_span": "Trecho inventado pelo modelo",
                    "needs_confirmation": False,
                    "note": None,
                }
            ],
            "missing_fields": [],
            "inconsistencies": [],
        },
    )
    hallucinated = run_extraction(
        "CUSTODIAN_STATEMENT", raw, _facts(), llm_config=_anthropic_config()
    )
    assert hallucinated.extraction_status == "MANUAL_FALLBACK"
    assert hallucinated.provider == "ANTHROPIC"
    assert hallucinated.failure_type == "SPAN_VERIFICATION_FAILED"
    assert hallucinated.fallback_used is True

    # Timeout/HTTP error falls back safely to MANUAL_FALLBACK.
    def raise_timeout(**_: object) -> dict[str, object]:
        raise LLMProviderError("PROVIDER_TIMEOUT", "timeout")

    monkeypatch.setattr(extraction, "call_anthropic_json", raise_timeout)
    timed_out = run_extraction(
        "CUSTODIAN_STATEMENT", raw, _facts(), llm_config=_anthropic_config()
    )
    assert timed_out.extraction_status == "MANUAL_FALLBACK"
    assert timed_out.provider == "ANTHROPIC"
    assert timed_out.failure_type == "PROVIDER_TIMEOUT"
    assert timed_out.fallback_used is True


def test_anthropic_explanation_cannot_alter_outcome_or_invent_rule_paths(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    reasons = [
        DecisionReason(
            code="ANALYST_APPROVAL_MISSING",
            rule_path="policy.analyst_review_required",
            message="Revisão de analista obrigatória em B.",
            blocking=False,
        )
    ]

    # Valid Claude explanation accepted.
    monkeypatch.setattr(
        ai_explainer,
        "call_anthropic_json",
        lambda **_: {
            "outcome": "PENDING",
            "summary_pt": "Sob a regra fictícia B v1.0.0, o caso permanece pendente de analista.",
            "pending_items": ["Falta revisão final de analista autorizado."],
            "next_steps": ["Registrar revisão final no console institucional."],
            "cited_rule_paths": ["policy.analyst_review_required"],
        },
    )
    ok = explain_case_decision(
        policy=POLICY_B_V1,
        policy_id=POLICY_B_V1.policy_id,
        policy_version=POLICY_B_V1.version,
        outcome="PENDING",
        execution_allowed=False,
        reasons=reasons,
        next_steps=["Registrar revisão final."],
        challenge_remaining_seconds=0,
        llm_config=_anthropic_config(),
    )
    assert ok.provider_mode == "LLM"
    assert ok.provider == "ANTHROPIC"
    assert ok.outcome == "PENDING"
    assert ok.fallback_used is False

    # If Claude tries to flip PENDING -> AUTHORIZED, backend rejects and falls back!
    monkeypatch.setattr(
        ai_explainer,
        "call_anthropic_json",
        lambda **_: {
            "outcome": "AUTHORIZED",
            "summary_pt": "Aprovado automaticamente (tentativa inválida do modelo).",
            "pending_items": [],
            "next_steps": ["Executar."],
            "cited_rule_paths": ["policy.analyst_review_required"],
        },
    )
    flipped = explain_case_decision(
        policy=POLICY_B_V1,
        policy_id=POLICY_B_V1.policy_id,
        policy_version=POLICY_B_V1.version,
        outcome="PENDING",
        execution_allowed=False,
        reasons=reasons,
        next_steps=["Registrar revisão final."],
        challenge_remaining_seconds=0,
        llm_config=_anthropic_config(),
    )
    assert flipped.provider_mode == "TEMPLATE_FALLBACK"
    assert flipped.outcome == "PENDING"
    assert flipped.fallback_used is True
    assert flipped.failure_type == "OUTCOME_MISMATCH"

    # If Claude invents an unknown rule_path, backend rejects and falls back!
    monkeypatch.setattr(
        ai_explainer,
        "call_anthropic_json",
        lambda **_: {
            "outcome": "PENDING",
            "summary_pt": "Resumo citando artigo fictício inexistente na política.",
            "pending_items": ["Pendência"],
            "next_steps": ["Revisar"],
            "cited_rule_paths": ["codigo_civil.art_1829"],
        },
    )
    invented = explain_case_decision(
        policy=POLICY_B_V1,
        policy_id=POLICY_B_V1.policy_id,
        policy_version=POLICY_B_V1.version,
        outcome="PENDING",
        execution_allowed=False,
        reasons=reasons,
        next_steps=["Registrar revisão final."],
        challenge_remaining_seconds=0,
        llm_config=_anthropic_config(),
    )
    assert invented.provider_mode == "TEMPLATE_FALLBACK"
    assert invented.fallback_used is True
    assert invented.failure_type == "INVALID_RULE_PATH"
