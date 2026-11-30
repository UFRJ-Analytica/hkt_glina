"""Multi-asset succession vault, Brazilian legitima engine, AI legal explainer, and Merkle testnet."""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from pathlib import Path
from typing import Any, Literal, cast
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import (
    DemoCaseContestation,
    DemoCaseEvidence,
    DemoChainBlock,
    DemoGuardianConfirmation,
    DemoPortfolioAsset,
    DemoSession,
    DemoSettlementOrder,
    DemoSuccessionCase,
    DemoVaultHeir,
)
from app.legal_corpus import (
    LegalArticleView,
    compute_merkle_root,
    get_articles_by_codes,
    get_legal_corpus_view,
)
from app.llm import LLMProviderError, call_anthropic_json, load_llm_config
from app.plans import PlanError

AssetClassCode = Literal[
    "OFFSHORE_INVESTMENT",
    "CRYPTO_WEB3",
    "REAL_ESTATE",
    "EQUITY_COMPANY",
    "BR_FINANCIAL",
    "PENSION_INSURANCE",
    "DIGITAL_IP",
]

SuccessionRegimeCode = Literal[
    "INVENTORY_LEGITIMA",
    "OUTSIDE_INVENTORY",
    "PROGRAMMABLE_ONCHAIN",
]

JurisdictionCode = Literal["BR", "US", "OFFSHORE", "GLOBAL"]

GENESIS_PREV_HASH = "0x" + ("0" * 64)
CONTRACT_NAME = "ContinuumSuccessionVault"
NETWORK_NAME = "Continuum Testnet (Verifiable Merkle Hash-Chain · Off-Chain Demo)"


class AssetClassMeta(BaseModel):
    code: AssetClassCode
    label: str
    short_label: str
    description: str
    default_jurisdiction: JurisdictionCode
    default_regime: SuccessionRegimeCode
    metadata_hint: str
    legal_article_codes: list[str]


class HeirProfileView(BaseModel):
    heir_id: str
    name: str
    relationship: str
    is_necessary_heir: bool
    is_minor: bool


class CreateVaultHeirCommand(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=2, max_length=120)
    relationship: str = Field(min_length=2, max_length=120)
    is_necessary_heir: bool = True
    is_minor: bool = False


class AssetAllocationItem(BaseModel):
    heir_id: str = Field(min_length=1, max_length=64)
    bps: int = Field(ge=0, le=10000)


class AssetAllocationView(BaseModel):
    heir_id: str
    heir_name: str
    relationship: str
    is_necessary_heir: bool
    is_minor: bool
    bps: int


class PortfolioAssetView(BaseModel):
    id: UUID
    asset_class: AssetClassCode
    asset_class_label: str
    title: str
    custodian: str
    jurisdiction: JurisdictionCode
    succession_regime: SuccessionRegimeCode
    estimated_value_cents: int
    currency_code: str
    metadata: dict[str, str]
    allocations: list[AssetAllocationView]
    leaf_hash: str
    legal_article_codes: list[str]
    created_at: datetime


class CreateAssetCommand(BaseModel):
    asset_class: AssetClassCode
    title: str = Field(min_length=3, max_length=160)
    custodian: str = Field(min_length=2, max_length=160)
    jurisdiction: JurisdictionCode
    succession_regime: SuccessionRegimeCode | None = None
    estimated_value_brl: float = Field(gt=0, le=1_000_000_000)
    identifier_reference: str = Field(min_length=2, max_length=140)
    notes: str = Field(default="", max_length=240)
    allocations: list[AssetAllocationItem] = Field(min_length=1)

    @field_validator("allocations")
    @classmethod
    def _validate_allocations_sum(cls, items: list[AssetAllocationItem]) -> list[AssetAllocationItem]:
        seen: set[str] = set()
        total = 0
        for item in items:
            if item.heir_id in seen:
                raise ValueError("Herdeiro duplicado na alocação do ativo.")
            seen.add(item.heir_id)
            total += item.bps
        if total != 10000:
            raise ValueError("A soma das alocações do ativo deve ser exatamente 100% (10.000 bps).")
        return items


class HeirDistributionSummary(BaseModel):
    heir_id: str
    heir_name: str
    relationship: str
    is_necessary_heir: bool
    is_minor: bool
    inventory_cents: int
    outside_inventory_cents: int
    total_cents: int
    inventory_share_bps: int


class LegalAlertView(BaseModel):
    severity: Literal["OK", "WARNING", "BLOCKER"]
    code: str
    title: str
    detail: str
    article_codes: list[str]


class LegitimaAnalysisView(BaseModel):
    total_portfolio_cents: int
    inventory_base_cents: int
    outside_inventory_cents: int
    programmable_onchain_cents: int
    necessary_heirs_inventory_cents: int
    third_party_inventory_cents: int
    necessary_heirs_share_bps: int
    minimum_required_bps: int
    legitima_compliant: bool
    deficit_cents: int
    has_minor_heir: bool = False
    estimated_itcmd_rate_bps: int = 0
    estimated_itcmd_cents: int = 0
    itcmd_exempt_cents: int = 0
    itcmd_disclaimer: str = (
        "Estimativa didática progressiva (CF art. 155 / EC 132/2023 · 4% a 8% conforme teto do Senado). "
        "Previdência VGBL e seguro de vida (CC art. 794) são segregados da base estimada. Não constitui cálculo fiscal oficial."
    )
    heir_summaries: list[HeirDistributionSummary]
    alerts: list[LegalAlertView]


class AiLegalOpinionView(BaseModel):
    provider_mode: Literal["DETERMINISTIC_RAG", "ANTHROPIC_CLAUDE_RAG"]
    model_id: str
    headline: str
    summary: str
    recommendations: list[str]
    cited_articles: list[LegalArticleView]
    disclaimer: str


class ChainBlockView(BaseModel):
    id: UUID
    block_number: int
    tx_hash: str
    block_hash: str
    prev_hash: str
    merkle_root: str
    legal_corpus_root: str
    contract_address: str
    contract_method: str
    event_type: str
    status: Literal["CONFIRMED", "REVERTED"]
    gas_used: int
    payload_summary: dict[str, Any]
    created_at: datetime


class ContractStateView(BaseModel):
    network_name: str
    contract_name: str
    contract_address: str
    solidity_version: str
    source_sha256: str
    source_code: str
    plan_merkle_root: str
    legal_corpus_root: str
    registered_asset_count: int
    guardian_threshold: int
    legitima_compliant: bool
    total_blocks: int
    latest_block_hash: str
    privacy_guarantee: str


class LiveCaseSyncView(BaseModel):
    case_id: UUID
    case_status: str
    policy_id: str
    policy_version: str
    evidences_accepted: int
    evidences_required: int
    evidences_sealed: bool
    distinct_guardians_confirmed: int
    disputed: bool
    revoked: bool
    settled: bool


class VaultOverviewView(BaseModel):
    plan_id: UUID
    holder_name: str
    heirs: list[HeirProfileView]
    asset_classes: list[AssetClassMeta]
    assets: list[PortfolioAssetView]
    legitima: LegitimaAnalysisView
    ai_opinion: AiLegalOpinionView
    contract: ContractStateView
    blocks: list[ChainBlockView]
    live_case: LiveCaseSyncView | None = None


class AssetMerkleProofView(BaseModel):
    asset_id: UUID
    title: str
    asset_class: AssetClassCode
    leaf_hash: str
    proof_steps: list[str]
    verified_against_root: bool


class ChainVerificationView(BaseModel):
    chain_valid: bool
    merkle_valid: bool
    verified_blocks: int
    expected_merkle_root: str
    latest_block_merkle_root: str
    legal_corpus_root: str
    block_errors: list[str]
    asset_proofs: list[AssetMerkleProofView]
    checked_at: datetime


class SimulateContractCommand(BaseModel):
    evidence_sealed: bool = True
    guardian_approvals: int = Field(default=2, ge=0, le=3)
    disputed: bool = False
    enforce_legitima: bool = True
    minor_representative_approved: bool = False


class ContractRequireCheckView(BaseModel):
    expression: str
    revert_code: str
    passed: bool
    detail: str


class ContractSimulationView(BaseModel):
    method: str
    status: Literal["CONFIRMED", "REVERTED"]
    revert_reason: str | None
    emitted_event: str | None
    gas_used: int
    tx_hash: str
    block_number: int
    contract_address: str
    merkle_root: str
    checks: list[ContractRequireCheckView]
    block: ChainBlockView


DEFAULT_HEIRS: tuple[HeirProfileView, ...] = (
    HeirProfileView(
        heir_id="pedro_almeida",
        name="Pedro Almeida",
        relationship="Filho · Herdeiro necessário",
        is_necessary_heir=True,
        is_minor=False,
    ),
    HeirProfileView(
        heir_id="marina_almeida",
        name="Marina Almeida",
        relationship="Filha · Herdeira necessária",
        is_necessary_heir=True,
        is_minor=False,
    ),
    HeirProfileView(
        heir_id="instituto_horizonte",
        name="Instituto Horizonte (Legado)",
        relationship="Terceiro · Parte disponível",
        is_necessary_heir=False,
        is_minor=False,
    ),
)

ASSET_CLASSES_CATALOG: tuple[AssetClassMeta, ...] = (
    AssetClassMeta(
        code="OFFSHORE_INVESTMENT",
        label="Investimentos no Exterior & Offshore",
        short_label="Exterior / Offshore",
        description="ETFs internacionais, ações nos EUA, bonds, contas offshore e estruturas cross-border.",
        default_jurisdiction="US",
        default_regime="INVENTORY_LEGITIMA",
        metadata_hint="Ex.: Conta Brokerage US #8841-EXT · ETF VOO / Treasury",
        legal_article_codes=["LINDB-10", "CC-1846", "CF-155-ITCMD"],
    ),
    AssetClassMeta(
        code="CRYPTO_WEB3",
        label="Criptoativos & Web3",
        short_label="Cripto / Web3",
        description="BTC, ETH, stablecoins e RWAs tokenizados com prova criptográfica e execução programável após quórum.",
        default_jurisdiction="GLOBAL",
        default_regime="PROGRAMMABLE_ONCHAIN",
        metadata_hint="Ex.: Safe Multisig 0x71C...9A4F · BTC/ETH/USDC",
        legal_article_codes=["L14478-CRYPTO", "CC-1784", "CC-1846"],
    ),
    AssetClassMeta(
        code="REAL_ESTATE",
        label="Imóveis (Brasil e Exterior)",
        short_label="Imóveis",
        description="Apartamentos, casas, terrenos e imóveis comerciais com matrícula RGI e controle de ITCMD.",
        default_jurisdiction="BR",
        default_regime="INVENTORY_LEGITIMA",
        metadata_hint="Ex.: Matrícula RGI 94.210 · 4º Cartório SP (fictícia)",
        legal_article_codes=["CF-155-ITCMD", "CPC-610", "CC-1846"],
    ),
    AssetClassMeta(
        code="EQUITY_COMPANY",
        label="Empresas & Participações Societárias",
        short_label="Empresas / Cotas",
        description="Cotas de LTDA, ações de S.A. fechada e holdings familiares sujeitas ao contrato social.",
        default_jurisdiction="BR",
        default_regime="INVENTORY_LEGITIMA",
        metadata_hint="Ex.: CNPJ 12.345.678/0001-90 (fictício) · 60% Cotas LTDA",
        legal_article_codes=["CC-1028", "CC-1846", "CPC-610"],
    ),
    AssetClassMeta(
        code="BR_FINANCIAL",
        label="Investimentos Financeiros no Brasil",
        short_label="Financeiro BR",
        description="Tesouro Direto, CDB, LCI/LCA, fundos e ações negociadas na B3/CVM.",
        default_jurisdiction="BR",
        default_regime="INVENTORY_LEGITIMA",
        metadata_hint="Ex.: Custódia B3 #4092-BR · Tesouro IPCA+ 2035",
        legal_article_codes=["CC-1784", "CPC-610", "CF-155-ITCMD"],
    ),
    AssetClassMeta(
        code="PENSION_INSURANCE",
        label="Previdência Privada (VGBL/PGBL) & Seguro",
        short_label="Previdência / Seguro",
        description="VGBL e seguro de vida pagos diretamente aos beneficiários fora do inventário e da legítima.",
        default_jurisdiction="BR",
        default_regime="OUTSIDE_INVENTORY",
        metadata_hint="Ex.: Apólice SUSEP Fictícia #VGBL-2026-771",
        legal_article_codes=["CC-794"],
    ),
    AssetClassMeta(
        code="DIGITAL_IP",
        label="Patrimônio Digital & Propriedade Intelectual",
        short_label="Digital & PI",
        description="Domínios, royalties de software, direitos autorais e cofres cifrados de credenciais críticas.",
        default_jurisdiction="GLOBAL",
        default_regime="INVENTORY_LEGITIMA",
        metadata_hint="Ex.: Registro INPI Fictício + Cofre Cifrado #IP-09",
        legal_article_codes=["CC-1784", "L14478-CRYPTO", "CC-1789"],
    ),
)

_ASSET_CLASS_BY_CODE: dict[str, AssetClassMeta] = {
    meta.code: meta for meta in ASSET_CLASSES_CATALOG
}
_HEIR_BY_ID: dict[str, HeirProfileView] = {
    **{heir.heir_id: heir for heir in DEFAULT_HEIRS},
    "sofia_almeida": DEFAULT_HEIRS[1],
}

_SEED_ASSETS: tuple[dict[str, Any], ...] = (
    {
        "asset_class": "OFFSHORE_INVESTMENT",
        "title": "ETF S&P 500 & US Treasury Bonds (Cotas Continuum)",
        "custodian": "Apex Global Custody (EUA · Fictício)",
        "jurisdiction": "US",
        "succession_regime": "INVENTORY_LEGITIMA",
        "estimated_value_cents": 120_000_000,
        "currency_code": "BRL",
        "metadata": {
            "referencia": "Conta US-8841-EXT · 1.000 cotas fictícias",
            "observacao": "Exige conferência documental bilíngue PT-BR/EN (LINDB art. 10).",
        },
        "allocations": [
            {"heir_id": "pedro_almeida", "bps": 6000},
            {"heir_id": "marina_almeida", "bps": 4000},
        ],
    },
    {
        "asset_class": "CRYPTO_WEB3",
        "title": "Carteira Multi-sig BTC, ETH & USDC (Cofre Programável)",
        "custodian": "Continuum Smart Vault · Autocustódia Assistida",
        "jurisdiction": "GLOBAL",
        "succession_regime": "PROGRAMMABLE_ONCHAIN",
        "estimated_value_cents": 65_000_000,
        "currency_code": "BRL",
        "metadata": {
            "referencia": "Safe 0x71C9...9A4F (Testnet fictícia) · 0.65 BTC / 14 ETH / 40k USDC",
            "observacao": "Liberação condicionada ao contrato ContinuumSuccessionVault + quórum 2/3.",
        },
        "allocations": [
            {"heir_id": "pedro_almeida", "bps": 5000},
            {"heir_id": "marina_almeida", "bps": 4000},
            {"heir_id": "instituto_horizonte", "bps": 1000},
        ],
    },
    {
        "asset_class": "REAL_ESTATE",
        "title": "Apartamento Residencial Jardins — São Paulo/SP",
        "custodian": "4º Oficial de Registro de Imóveis (Fictício)",
        "jurisdiction": "BR",
        "succession_regime": "INVENTORY_LEGITIMA",
        "estimated_value_cents": 180_000_000,
        "currency_code": "BRL",
        "metadata": {
            "referencia": "Matrícula RGI 94.210-SP (fictícia) · 168 m²",
            "observacao": "Sujeito a ITCMD estadual e lavratura de escritura/formal de partilha.",
        },
        "allocations": [
            {"heir_id": "pedro_almeida", "bps": 5000},
            {"heir_id": "marina_almeida", "bps": 5000},
        ],
    },
    {
        "asset_class": "EQUITY_COMPANY",
        "title": "60% Cotas — Almeida Engenharia & Tecnologia LTDA",
        "custodian": "Junta Comercial SP · Contrato Social Consolidado",
        "jurisdiction": "BR",
        "succession_regime": "INVENTORY_LEGITIMA",
        "estimated_value_cents": 95_000_000,
        "currency_code": "BRL",
        "metadata": {
            "referencia": "CNPJ 12.345.678/0001-90 (fictício) · Cláusula 14ª sucessória",
            "observacao": "Verificar ingresso dos herdeiros ou apuração de haveres (CC art. 1.028).",
        },
        "allocations": [
            {"heir_id": "pedro_almeida", "bps": 7000},
            {"heir_id": "marina_almeida", "bps": 3000},
        ],
    },
    {
        "asset_class": "BR_FINANCIAL",
        "title": "Tesouro IPCA+ 2035 & CDB Liquidez Diária",
        "custodian": "Corretora Brasil Custódia B3 (Fictícia)",
        "jurisdiction": "BR",
        "succession_regime": "INVENTORY_LEGITIMA",
        "estimated_value_cents": 50_000_000,
        "currency_code": "BRL",
        "metadata": {
            "referencia": "Conta B3 #4092-BR · Renda Fixa Soberana e Bancária",
            "observacao": "Integra a massa inventariável com liquidez para pagamento de ITCMD.",
        },
        "allocations": [
            {"heir_id": "pedro_almeida", "bps": 4000},
            {"heir_id": "marina_almeida", "bps": 4000},
            {"heir_id": "instituto_horizonte", "bps": 2000},
        ],
    },
    {
        "asset_class": "PENSION_INSURANCE",
        "title": "Previdência Privada VGBL Família + Seguro de Vida",
        "custodian": "Seguradora Horizonte SUSEP (Fictícia)",
        "jurisdiction": "BR",
        "succession_regime": "OUTSIDE_INVENTORY",
        "estimated_value_cents": 40_000_000,
        "currency_code": "BRL",
        "metadata": {
            "referencia": "Apólice #VGBL-2026-771 (fictícia)",
            "observacao": "Não entra no inventário nem consome a legítima obrigatória (CC art. 794).",
        },
        "allocations": [
            {"heir_id": "marina_almeida", "bps": 5000},
            {"heir_id": "instituto_horizonte", "bps": 5000},
        ],
    },
    {
        "asset_class": "DIGITAL_IP",
        "title": "Royalties de Software, Domínios & Cofre Digital",
        "custodian": "Continuum Encrypted Vault Off-Chain",
        "jurisdiction": "GLOBAL",
        "succession_regime": "INVENTORY_LEGITIMA",
        "estimated_value_cents": 15_000_000,
        "currency_code": "BRL",
        "metadata": {
            "referencia": "Registro INPI Fictício #BR512026 + 4 domínios .com/.br",
            "observacao": "Chaves de recuperação cifradas off-chain; apenas hash ancorado na Testnet.",
        },
        "allocations": [
            {"heir_id": "pedro_almeida", "bps": 5000},
            {"heir_id": "marina_almeida", "bps": 5000},
        ],
    },
)


def _load_contract_source() -> tuple[str, str]:
    here = Path(__file__).resolve()
    candidates = [
        here.parent / "contracts" / "ContinuumSuccessionVault.sol",
        Path("/app/app/contracts/ContinuumSuccessionVault.sol"),
    ]
    if len(here.parents) > 3:
        candidates.append(here.parents[3] / "contracts" / "ContinuumSuccessionVault.sol")
    for path in candidates:
        if path.exists():
            source = path.read_text(encoding="utf-8")
            return source, "0x" + sha256(source.encode()).hexdigest()
    fallback = (
        "// SPDX-License-Identifier: MIT\n"
        "pragma solidity ^0.8.24;\n"
        "contract ContinuumSuccessionVault { /* Referencia de contrato verificavel */ }\n"
    )
    return fallback, "0x" + sha256(fallback.encode()).hexdigest()


def _contract_address_for_plan(plan_id: UUID) -> str:
    digest = sha256(f"continuum:vault:v1:{plan_id}".encode()).hexdigest()
    return "0x" + digest[:40]


def _canonical_json(data: Any) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def compute_asset_leaf_hash(
    *,
    asset_id: UUID,
    asset_class: str,
    jurisdiction: str,
    succession_regime: str,
    estimated_value_cents: int,
    allocations: list[dict[str, Any]],
) -> str:
    """Compute privacy-preserving SHA-256 leaf hash (no names/PII in clear)."""
    normalized_allocs = sorted(
        (
            {
                "heir_hash": sha256(str(item["heir_id"]).encode()).hexdigest()[:16],
                "bps": int(item["bps"]),
            }
            for item in allocations
        ),
        key=lambda x: str(x["heir_hash"]),
    )
    payload = {
        "asset_id": str(asset_id),
        "asset_class": asset_class,
        "jurisdiction": jurisdiction,
        "succession_regime": succession_regime,
        "estimated_value_cents": estimated_value_cents,
        "allocations": normalized_allocs,
    }
    return "0x" + sha256(_canonical_json(payload).encode()).hexdigest()


def compute_merkle_proof(hex_hashes: list[str], target_index: int) -> list[str]:
    """Compute sibling proof hashes compatible with ContinuumSuccessionVault.verifyAssetLeaf."""
    if not hex_hashes or target_index < 0 or target_index >= len(hex_hashes):
        return []
    level = [bytes.fromhex(h.removeprefix("0x")) for h in hex_hashes]
    proof: list[str] = []
    idx = target_index
    while len(level) > 1:
        is_right = idx % 2 == 1
        sibling_idx = idx - 1 if is_right else (idx + 1 if idx + 1 < len(level) else idx)
        proof.append("0x" + level[sibling_idx].hex())
        next_level: list[bytes] = []
        for pos in range(0, len(level), 2):
            left = level[pos]
            right = level[pos + 1] if pos + 1 < len(level) else left
            ordered = left + right if left <= right else right + left
            next_level.append(sha256(ordered).digest())
        level = next_level
        idx //= 2
    return proof


def verify_merkle_proof(leaf_hash: str, proof: list[str], expected_root: str) -> bool:
    computed = bytes.fromhex(leaf_hash.removeprefix("0x"))
    for step in proof:
        sibling = bytes.fromhex(step.removeprefix("0x"))
        ordered = computed + sibling if computed <= sibling else sibling + computed
        computed = sha256(ordered).digest()
    return ("0x" + computed.hex()) == expected_root


def _compute_block_hashes(
    *,
    plan_id: UUID,
    block_number: int,
    prev_hash: str,
    merkle_root: str,
    legal_corpus_root: str,
    contract_address: str,
    contract_method: str,
    event_type: str,
    status: str,
    payload_summary: dict[str, Any],
) -> tuple[str, str]:
    tx_body = _canonical_json(
        {
            "plan_id": str(plan_id),
            "block_number": block_number,
            "contract_address": contract_address,
            "contract_method": contract_method,
            "event_type": event_type,
            "status": status,
            "payload_summary": payload_summary,
        }
    )
    tx_hash = "0x" + sha256(tx_body.encode()).hexdigest()
    block_body = _canonical_json(
        {
            "block_number": block_number,
            "prev_hash": prev_hash,
            "tx_hash": tx_hash,
            "merkle_root": merkle_root,
            "legal_corpus_root": legal_corpus_root,
        }
    )
    block_hash = "0x" + sha256(block_body.encode()).hexdigest()
    return tx_hash, block_hash


def _append_chain_block(
    db: Session,
    *,
    plan_id: UUID,
    merkle_root: str,
    legal_corpus_root: str,
    contract_method: str,
    event_type: str,
    status: Literal["CONFIRMED", "REVERTED"],
    gas_used: int,
    payload_summary: dict[str, Any],
    timestamp: datetime,
) -> DemoChainBlock:
    latest = db.scalar(
        select(DemoChainBlock)
        .where(DemoChainBlock.plan_id == plan_id)
        .order_by(DemoChainBlock.block_number.desc())
        .limit(1)
    )
    block_number = 0 if latest is None else latest.block_number + 1
    prev_hash = GENESIS_PREV_HASH if latest is None else latest.block_hash
    contract_address = _contract_address_for_plan(plan_id)

    tx_hash, block_hash = _compute_block_hashes(
        plan_id=plan_id,
        block_number=block_number,
        prev_hash=prev_hash,
        merkle_root=merkle_root,
        legal_corpus_root=legal_corpus_root,
        contract_address=contract_address,
        contract_method=contract_method,
        event_type=event_type,
        status=status,
        payload_summary=payload_summary,
    )
    block = DemoChainBlock(
        id=uuid4(),
        plan_id=plan_id,
        block_number=block_number,
        tx_hash=tx_hash,
        block_hash=block_hash,
        prev_hash=prev_hash,
        merkle_root=merkle_root,
        legal_corpus_root=legal_corpus_root,
        contract_address=contract_address,
        contract_method=contract_method,
        event_type=event_type,
        status=status,
        gas_used=gas_used,
        payload_summary=payload_summary,
        created_at=timestamp,
    )
    db.add(block)
    return block


def ensure_vault_seeded_for_plan(db: Session, plan_id: UUID) -> list[DemoPortfolioAsset]:
    existing = list(
        db.scalars(
            select(DemoPortfolioAsset)
            .where(DemoPortfolioAsset.plan_id == plan_id)
            .order_by(DemoPortfolioAsset.created_at.asc(), DemoPortfolioAsset.id.asc())
        )
    )
    if existing:
        return existing

    now = datetime.now(UTC)
    corpus_root = get_legal_corpus_view().corpus_merkle_root
    created_assets: list[DemoPortfolioAsset] = []

    for idx, spec in enumerate(_SEED_ASSETS):
        asset_id = uuid4()
        leaf_hash = compute_asset_leaf_hash(
            asset_id=asset_id,
            asset_class=spec["asset_class"],
            jurisdiction=spec["jurisdiction"],
            succession_regime=spec["succession_regime"],
            estimated_value_cents=int(spec["estimated_value_cents"]),
            allocations=spec["allocations"],
        )
        row = DemoPortfolioAsset(
            id=asset_id,
            plan_id=plan_id,
            asset_class=spec["asset_class"],
            title=spec["title"],
            custodian=spec["custodian"],
            jurisdiction=spec["jurisdiction"],
            succession_regime=spec["succession_regime"],
            estimated_value_cents=int(spec["estimated_value_cents"]),
            currency_code=spec["currency_code"],
            metadata_json=dict(spec["metadata"]),
            allocations_json=list(spec["allocations"]),
            leaf_hash=leaf_hash,
            created_at=now,
            updated_at=now,
        )
        db.add(row)
        created_assets.append(row)

    db.flush()
    created_assets.sort(key=lambda a: (a.created_at, a.id))
    merkle_root = compute_merkle_root([item.leaf_hash for item in created_assets])
    legitima = analyze_legitima(created_assets)

    _append_chain_block(
        db,
        plan_id=plan_id,
        merkle_root="0x" + ("0" * 64),
        legal_corpus_root=corpus_root,
        contract_method="constructor(address[3],bytes32)",
        event_type="GENESIS_CONTRACT_DEPLOYED",
        status="CONFIRMED",
        gas_used=412_850,
        payload_summary={
            "contract": CONTRACT_NAME,
            "guardian_threshold": 2,
            "privacy_mode": "HASH_ONLY_ZERO_PII",
        },
        timestamp=now,
    )
    db.flush()
    _append_chain_block(
        db,
        plan_id=plan_id,
        merkle_root=merkle_root,
        legal_corpus_root=corpus_root,
        contract_method="sealPlan(bytes32,bytes32,uint256,bool)",
        event_type="PORTFOLIO_SEALED",
        status="CONFIRMED",
        gas_used=128_420,
        payload_summary={
            "asset_count": len(created_assets),
            "asset_classes": sorted({a.asset_class for a in created_assets}),
            "legitima_compliant": legitima.legitima_compliant,
            "necessary_heirs_share_bps": legitima.necessary_heirs_share_bps,
        },
        timestamp=now,
    )
    db.flush()
    return created_assets


def _slugify_heir_id(name: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
    return cleaned[:42] or "herdeiro"


def ensure_heirs_seeded_for_plan(db: Session, plan_id: UUID) -> list[HeirProfileView]:
    rows = list(
        db.scalars(
            select(DemoVaultHeir)
            .where(DemoVaultHeir.plan_id == plan_id)
            .order_by(DemoVaultHeir.created_at.asc(), DemoVaultHeir.id.asc())
        )
    )
    if not rows:
        base_time = datetime.now(UTC)
        for idx, spec in enumerate(DEFAULT_HEIRS):
            row = DemoVaultHeir(
                id=uuid4(),
                plan_id=plan_id,
                heir_id=spec.heir_id,
                name=spec.name,
                relationship=spec.relationship,
                is_necessary_heir=spec.is_necessary_heir,
                is_minor=spec.is_minor,
                created_at=base_time + timedelta(milliseconds=idx),
            )
            db.add(row)
            rows.append(row)
        db.flush()
    return [
        HeirProfileView(
            heir_id=row.heir_id,
            name=row.name,
            relationship=row.relationship,
            is_necessary_heir=bool(row.is_necessary_heir),
            is_minor=bool(row.is_minor),
        )
        for row in rows
    ]


def _heir_map_from_list(heirs: list[HeirProfileView]) -> dict[str, HeirProfileView]:
    mapping = {heir.heir_id: heir for heir in heirs}
    if "marina_almeida" in mapping and "sofia_almeida" not in mapping:
        mapping["sofia_almeida"] = mapping["marina_almeida"]
    return mapping


def _asset_to_view(
    asset: DemoPortfolioAsset,
    heir_by_id: dict[str, HeirProfileView] | None = None,
) -> PortfolioAssetView:
    meta = _ASSET_CLASS_BY_CODE[asset.asset_class]
    lookup = heir_by_id if heir_by_id is not None else _HEIR_BY_ID
    alloc_views: list[AssetAllocationView] = []
    for item in asset.allocations_json:
        heir_id = str(item["heir_id"])
        heir = lookup.get(
            heir_id,
            HeirProfileView(
                heir_id=heir_id,
                name=heir_id,
                relationship="Beneficiário cadastrado",
                is_necessary_heir=False,
                is_minor=False,
            ),
        )
        alloc_views.append(
            AssetAllocationView(
                heir_id=heir.heir_id,
                heir_name=heir.name,
                relationship=heir.relationship,
                is_necessary_heir=heir.is_necessary_heir,
                is_minor=heir.is_minor,
                bps=int(item["bps"]),
            )
        )
    metadata_str = {str(k): str(v) for k, v in (asset.metadata_json or {}).items()}
    return PortfolioAssetView(
        id=asset.id,
        asset_class=cast(AssetClassCode, asset.asset_class),
        asset_class_label=meta.label,
        title=asset.title,
        custodian=asset.custodian,
        jurisdiction=cast(JurisdictionCode, asset.jurisdiction),
        succession_regime=cast(SuccessionRegimeCode, asset.succession_regime),
        estimated_value_cents=int(asset.estimated_value_cents),
        currency_code=asset.currency_code,
        metadata=metadata_str,
        allocations=alloc_views,
        leaf_hash=asset.leaf_hash,
        legal_article_codes=list(meta.legal_article_codes),
        created_at=asset.created_at,
    )


def _estimate_progressive_itcmd(inventory_base_cents: int) -> tuple[int, int]:
    """Didactic progressive ITCMD estimate (CF art. 155 / EC 132/2023): 4%, 6%, or 8%."""
    if inventory_base_cents <= 0:
        return 0, 0
    if inventory_base_cents <= 100_000_000:  # up to R$ 1M
        rate_bps = 400
    elif inventory_base_cents <= 400_000_000:  # R$ 1M - R$ 4M
        rate_bps = 600
    else:  # above R$ 4M (constitutional ceiling 8%)
        rate_bps = 800
    return rate_bps, (inventory_base_cents * rate_bps) // 10_000


def analyze_legitima(
    assets: list[DemoPortfolioAsset],
    heirs: list[HeirProfileView] | None = None,
) -> LegitimaAnalysisView:
    """Deterministic Brazilian legitima & didactic ITCMD calculator (CC Arts. 1.789, 1.845, 1.846 & 794)."""
    active_heirs = list(heirs) if heirs is not None else list(DEFAULT_HEIRS)
    heir_by_id = _heir_map_from_list(active_heirs)

    total_portfolio_cents = 0
    inventory_base_cents = 0
    outside_inventory_cents = 0
    programmable_onchain_cents = 0
    necessary_heirs_inventory_cents = 0
    third_party_inventory_cents = 0

    heir_inv: dict[str, int] = {heir.heir_id: 0 for heir in active_heirs}
    heir_out: dict[str, int] = {heir.heir_id: 0 for heir in active_heirs}

    present_classes: set[str] = set()
    has_minor_heir = any(heir.is_minor for heir in active_heirs)

    for asset in assets:
        present_classes.add(asset.asset_class)
        cents = int(asset.estimated_value_cents)
        total_portfolio_cents += cents

        in_inventory = asset.succession_regime != "OUTSIDE_INVENTORY"
        if in_inventory:
            inventory_base_cents += cents
        else:
            outside_inventory_cents += cents
        if asset.succession_regime == "PROGRAMMABLE_ONCHAIN":
            programmable_onchain_cents += cents

        for item in asset.allocations_json:
            heir_id = str(item["heir_id"])
            bps = int(item["bps"])
            share_cents = (cents * bps) // 10000
            heir = heir_by_id.get(heir_id)
            is_necessary = heir.is_necessary_heir if heir else False
            if heir and heir.is_minor and bps > 0:
                has_minor_heir = True

            if in_inventory:
                heir_inv[heir_id] = heir_inv.get(heir_id, 0) + share_cents
                if is_necessary:
                    necessary_heirs_inventory_cents += share_cents
                else:
                    third_party_inventory_cents += share_cents
            else:
                heir_out[heir_id] = heir_out.get(heir_id, 0) + share_cents

    minimum_required_bps = 5000
    if inventory_base_cents > 0:
        necessary_share_bps = (necessary_heirs_inventory_cents * 10000) // inventory_base_cents
        required_cents = (inventory_base_cents + 1) // 2
        deficit_cents = max(0, required_cents - necessary_heirs_inventory_cents)
        legitima_compliant = necessary_share_bps >= minimum_required_bps
    else:
        necessary_share_bps = 10000
        deficit_cents = 0
        legitima_compliant = True

    itcmd_rate_bps, itcmd_cents = _estimate_progressive_itcmd(inventory_base_cents)

    heir_summaries: list[HeirDistributionSummary] = []
    for heir in active_heirs:
        inv_c = heir_inv.get(heir.heir_id, 0)
        out_c = heir_out.get(heir.heir_id, 0)
        inv_bps = (inv_c * 10000) // inventory_base_cents if inventory_base_cents > 0 else 0
        heir_summaries.append(
            HeirDistributionSummary(
                heir_id=heir.heir_id,
                heir_name=heir.name,
                relationship=heir.relationship,
                is_necessary_heir=heir.is_necessary_heir,
                is_minor=heir.is_minor,
                inventory_cents=inv_c,
                outside_inventory_cents=out_c,
                total_cents=inv_c + out_c,
                inventory_share_bps=inv_bps,
            )
        )

    alerts: list[LegalAlertView] = []
    if legitima_compliant:
        alerts.append(
            LegalAlertView(
                severity="OK",
                code="LEGITIMA_RESPECTED",
                title="Legítima obrigatória (50%) preservada",
                detail=(
                    f"Os herdeiros necessários recebem {necessary_share_bps / 100:.2f}% da massa inventariável "
                    "(acima do piso legal de 50% dos arts. 1.845 e 1.846 do Código Civil)."
                ),
                article_codes=["CC-1845", "CC-1846", "CC-1789"],
            )
        )
    else:
        alerts.append(
            LegalAlertView(
                severity="BLOCKER",
                code="LEGITIMA_VIOLATED",
                title="Violação da legítima obrigatória (< 50% para herdeiros necessários)",
                detail=(
                    f"Os herdeiros necessários estão recebendo apenas {necessary_share_bps / 100:.2f}% dos bens "
                    f"inventariáveis. Faltam R$ {deficit_cents / 100:,.2f} para atingir 50%. "
                    "O contrato ContinuumSuccessionVault reverterá executeSuccession() até o rebalanceamento."
                ),
                article_codes=["CC-1789", "CC-1845", "CC-1846"],
            )
        )

    if outside_inventory_cents > 0:
        alerts.append(
            LegalAlertView(
                severity="OK",
                code="OUTSIDE_INVENTORY_SEPARATED",
                title="Previdência VGBL / Seguro separados do cálculo da legítima e do ITCMD estimado",
                detail=(
                    f"R$ {outside_inventory_cents / 100:,.2f} em previdência/seguro foram segregados "
                    "da base do inventário nos termos do art. 794 do Código Civil."
                ),
                article_codes=["CC-794"],
            )
        )

    if "OFFSHORE_INVESTMENT" in present_classes:
        alerts.append(
            LegalAlertView(
                severity="WARNING",
                code="CROSS_BORDER_DOCS_REQUIRED",
                title="Ativos no exterior exigem conferência documental PT-BR + EN e análise de ITCMD",
                detail=(
                    "Bens sob custódia internacional exigem dossiê bilíngue, validação de domicílio (LINDB art. 10) "
                    "e enquadramento tributário da Lei 14.754/2023 + CF art. 155."
                ),
                article_codes=["LINDB-10", "CF-155-ITCMD"],
            )
        )

    if "EQUITY_COMPANY" in present_classes:
        alerts.append(
            LegalAlertView(
                severity="WARNING",
                code="CORPORATE_BYLAWS_CHECK",
                title="Cotas societárias dependem de cláusula expressa no contrato social",
                detail=(
                    "Pelo art. 1.028 do Código Civil, cotas de LTDA são liquidadas por apuração de haveres "
                    "caso o contrato social não preveja ingresso direto dos herdeiros."
                ),
                article_codes=["CC-1028", "CPC-610"],
            )
        )

    if "CRYPTO_WEB3" in present_classes:
        alerts.append(
            LegalAlertView(
                severity="OK",
                code="PROGRAMMABLE_CRYPTO_ANCHORED",
                title="Criptoativos ancorados com liberação condicionada ao contrato e quórum 2/3",
                detail=(
                    "Ativos virtuais (Lei 14.478/2022) possuem hash Merkle selado na Testnet e só avançam "
                    "após atestado institucional e confirmação de 2 guardiões distintos."
                ),
                article_codes=["L14478-CRYPTO", "CC-1784"],
            )
        )

    if has_minor_heir:
        alerts.append(
            LegalAlertView(
                severity="WARNING",
                code="MINOR_PROTECTION_REQUIRED",
                title="Herdeiro menor detectado: proteção judicial/cartorária obrigatória",
                detail=(
                    "A liberação direta fica bloqueada sem representante legal validado e conformidade "
                    "com CC arts. 1.690/1.748 e CPC art. 610. O contrato Testnet exigirá aprovação "
                    "de representação legal antes de executar executeSuccession()."
                ),
                article_codes=["CC-1690", "CPC-610"],
            )
        )

    return LegitimaAnalysisView(
        total_portfolio_cents=total_portfolio_cents,
        inventory_base_cents=inventory_base_cents,
        outside_inventory_cents=outside_inventory_cents,
        programmable_onchain_cents=programmable_onchain_cents,
        necessary_heirs_inventory_cents=necessary_heirs_inventory_cents,
        third_party_inventory_cents=third_party_inventory_cents,
        necessary_heirs_share_bps=necessary_share_bps,
        minimum_required_bps=minimum_required_bps,
        legitima_compliant=legitima_compliant,
        deficit_cents=deficit_cents,
        has_minor_heir=has_minor_heir,
        estimated_itcmd_rate_bps=itcmd_rate_bps,
        estimated_itcmd_cents=itcmd_cents,
        itcmd_exempt_cents=outside_inventory_cents,
        heir_summaries=heir_summaries,
        alerts=alerts,
    )


def build_ai_legal_opinion(
    assets: list[DemoPortfolioAsset],
    legitima: LegitimaAnalysisView,
) -> AiLegalOpinionView:
    """Generate grounded legal opinion citing ONLY curated ctresb/leis corpus articles."""
    cited_codes: list[str] = []
    for alert in legitima.alerts:
        for code in alert.article_codes:
            if code not in cited_codes:
                cited_codes.append(code)
    for asset in assets:
        meta = _ASSET_CLASS_BY_CODE.get(asset.asset_class)
        if meta:
            for code in meta.legal_article_codes:
                if code not in cited_codes:
                    cited_codes.append(code)
    cited_articles = get_articles_by_codes(cited_codes[:8])

    if legitima.legitima_compliant:
        headline = (
            f"Portfólio com {len(assets)} ativos em conformidade com a legítima brasileira "
            f"({legitima.necessary_heirs_share_bps / 100:.1f}% para herdeiros necessários)."
        )
        summary = (
            f"O motor determinístico analisou R$ {legitima.total_portfolio_cents / 100:,.2f} distribuídos "
            f"em {len({a.asset_class for a in assets})} classes patrimoniais. "
            f"A parcela sujeita a inventário (R$ {legitima.inventory_base_cents / 100:,.2f}) preserva integralmente "
            "a reserva obrigatória de 50% dos herdeiros necessários (CC arts. 1.845 e 1.846), "
            f"enquanto R$ {legitima.outside_inventory_cents / 100:,.2f} em previdência/seguro seguem livres de inventário "
            "(CC art. 794). Todos os hashes foram selados na Continuum Testnet sem expor dados pessoais."
        )
        recommendations = [
            "Manter o contrato social da empresa alinhado à cláusula sucessória (CC art. 1.028) para evitar apuração forçada de haveres.",
            "Conservar o extrato em inglês e a certidão em português atualizados para destravar o ativo internacional (LINDB art. 10).",
            "Validar na aba Testnet a prova Merkle e a simulação de quórum 2 de 3 guardiões no contrato ContinuumSuccessionVault.",
        ]
    else:
        headline = (
            f"Bloqueio preventivo: legítima violada ({legitima.necessary_heirs_share_bps / 100:.1f}% < 50% obrigatórios)."
        )
        summary = (
            f"O plano atual destina mais de 50% do patrimônio inventariável a terceiros (parte disponível excedida em "
            f"R$ {legitima.deficit_cents / 100:,.2f}), violando os arts. 1.789, 1.845 e 1.846 do Código Civil. "
            "Por segurança jurídica e proteção dos herdeiros necessários, a trava on-chain `legitimaCompliant` foi "
            "marcada como `false` e o contrato reverterá qualquer tentativa de execução (`LEGITIMA_VIOLATED`)."
        )
        recommendations = [
            f"Rebalanceie ao menos R$ {legitima.deficit_cents / 100:,.2f} de ativos inventariáveis para Pedro ou Marina (herdeiros necessários).",
            "Alternativamente, utilize Previdência VGBL ou Seguro de Vida (CC art. 794) para destinações livres a terceiros fora do inventário.",
            "Após o ajuste, verifique novamente a cadeia Merkle e reexecute a simulação do contrato na Continuum Testnet.",
        ]

    # Optional Claude enrichment strictly over sanitized numeric summary + verified article codes (zero PII).
    llm_cfg = load_llm_config()
    if llm_cfg.provider == "anthropic" and llm_cfg.api_key:
        try:
            prompt_payload = {
                "asset_count": len(assets),
                "asset_classes": sorted({a.asset_class for a in assets}),
                "legitima_compliant": legitima.legitima_compliant,
                "necessary_heirs_share_bps": legitima.necessary_heirs_share_bps,
                "deficit_cents": legitima.deficit_cents,
                "outside_inventory_cents": legitima.outside_inventory_cents,
                "allowed_article_codes": [a.code for a in cited_articles],
            }
            system_prompt = (
                "Você é um assistente educacional de planejamento sucessório brasileiro. "
                "Responda APENAS JSON válido com chaves: headline (string), summary (string), "
                "recommendations (array de 3 strings curtas), cited_codes (array usando APENAS códigos de allowed_article_codes). "
                "Nunca invente artigos nem contradiga legitima_compliant."
            )
            data = call_anthropic_json(
                system_prompt=system_prompt,
                user_prompt=_canonical_json(prompt_payload),
                config=llm_cfg,
                max_tokens=450,
            )
            returned_codes = data.get("cited_codes", [])
            allowed_set = {a.code for a in cited_articles}
            if (
                isinstance(data.get("headline"), str)
                and isinstance(data.get("summary"), str)
                and isinstance(data.get("recommendations"), list)
                and all(isinstance(r, str) for r in data["recommendations"])
                and isinstance(returned_codes, list)
                and all(isinstance(c, str) and c in allowed_set for c in returned_codes)
            ):
                return AiLegalOpinionView(
                    provider_mode="ANTHROPIC_CLAUDE_RAG",
                    model_id=llm_cfg.model,
                    headline=data["headline"],
                    summary=data["summary"],
                    recommendations=data["recommendations"][:4],
                    cited_articles=get_articles_by_codes(returned_codes) or cited_articles,
                    disclaimer="Parecer assistido por IA sobre base curada ctresb/leis (Domínio Público). Decisão final sempre determinística e humana.",
                )
        except (LLMProviderError, ValueError, KeyError):
            pass

    return AiLegalOpinionView(
        provider_mode="DETERMINISTIC_RAG",
        model_id="continuum-legal-rag-v1 (ctresb/leis)",
        headline=headline,
        summary=summary,
        recommendations=recommendations,
        cited_articles=cited_articles,
        disclaimer="Motor jurídico determinístico + base curada ctresb/leis (Domínio Público). Uso educacional/demo, sem substituição de advogado ou cartório.",
    )


def _block_to_view(block: DemoChainBlock) -> ChainBlockView:
    return ChainBlockView(
        id=block.id,
        block_number=block.block_number,
        tx_hash=block.tx_hash,
        block_hash=block.block_hash,
        prev_hash=block.prev_hash,
        merkle_root=block.merkle_root,
        legal_corpus_root=block.legal_corpus_root,
        contract_address=block.contract_address,
        contract_method=block.contract_method,
        event_type=block.event_type,
        status=cast(Literal["CONFIRMED", "REVERTED"], block.status),
        gas_used=block.gas_used,
        payload_summary=dict(block.payload_summary or {}),
        created_at=block.created_at,
    )


def _read_live_case_sync(db: Session, plan_id: UUID) -> LiveCaseSyncView | None:
    case = db.scalar(select(DemoSuccessionCase).where(DemoSuccessionCase.plan_id == plan_id).limit(1))
    if case is None:
        return None
    evidences = list(
        db.scalars(select(DemoCaseEvidence).where(DemoCaseEvidence.case_id == case.id))
    )
    accepted_types = {e.document_type for e in evidences if e.review_status == "ACCEPTED"}
    evidences_accepted = len(accepted_types)
    evidences_required = 3
    confirmations = list(
        db.scalars(
            select(DemoGuardianConfirmation).where(
                DemoGuardianConfirmation.case_id == case.id,
                DemoGuardianConfirmation.status == "ACTIVE",
                DemoGuardianConfirmation.guardian_revision == case.guardian_revision,
            )
        )
    )
    distinct_guardians = len({c.person_id for c in confirmations})
    open_disputes = db.scalar(
        select(func.count(DemoCaseContestation.id)).where(
            DemoCaseContestation.case_id == case.id,
            DemoCaseContestation.status.in_(["OPEN", "UPHELD"]),
        )
    )
    settled = (
        db.scalar(
            select(DemoSettlementOrder.id)
            .where(DemoSettlementOrder.case_id == case.id)
            .limit(1)
        )
        is not None
    )
    return LiveCaseSyncView(
        case_id=case.id,
        case_status=case.case_status,
        policy_id=case.policy_id,
        policy_version=case.policy_version,
        evidences_accepted=evidences_accepted,
        evidences_required=evidences_required,
        evidences_sealed=case.evidences_verified_at is not None or evidences_accepted >= evidences_required,
        distinct_guardians_confirmed=distinct_guardians,
        disputed=bool((open_disputes or 0) > 0 or case.case_status == "DISPUTED"),
        revoked=case.revoked_at is not None or case.case_status == "SUSPENDED",
        settled=settled,
    )


def read_vault_overview(db: Session, session_row: DemoSession) -> VaultOverviewView:
    assets = ensure_vault_seeded_for_plan(db, session_row.plan_id)
    heirs = ensure_heirs_seeded_for_plan(db, session_row.plan_id)
    heir_by_id = _heir_map_from_list(heirs)
    blocks = list(
        db.scalars(
            select(DemoChainBlock)
            .where(DemoChainBlock.plan_id == session_row.plan_id)
            .order_by(DemoChainBlock.block_number.desc())
        )
    )
    legitima = analyze_legitima(assets, heirs)
    ai_opinion = build_ai_legal_opinion(assets, legitima)
    merkle_root = compute_merkle_root([a.leaf_hash for a in assets])
    corpus_root = get_legal_corpus_view().corpus_merkle_root
    source_code, source_sha256 = _load_contract_source()
    holder_name = str(session_row.snapshot.get("holder_name", "Augusto Almeida"))

    contract_state = ContractStateView(
        network_name=NETWORK_NAME,
        contract_name=CONTRACT_NAME,
        contract_address=_contract_address_for_plan(session_row.plan_id),
        solidity_version="^0.8.24",
        source_sha256=source_sha256,
        source_code=source_code,
        plan_merkle_root=merkle_root,
        legal_corpus_root=corpus_root,
        registered_asset_count=len(assets),
        guardian_threshold=2,
        legitima_compliant=legitima.legitima_compliant,
        total_blocks=len(blocks),
        latest_block_hash=blocks[0].block_hash if blocks else GENESIS_PREV_HASH,
        privacy_guarantee="LGPD by Design: apenas Merkle Root e hashes SHA-256 ancorados; zero nomes, CPFs ou valores em claro na cadeia.",
    )

    return VaultOverviewView(
        plan_id=session_row.plan_id,
        holder_name=holder_name,
        heirs=heirs,
        asset_classes=list(ASSET_CLASSES_CATALOG),
        assets=[_asset_to_view(a, heir_by_id) for a in assets],
        legitima=legitima,
        ai_opinion=ai_opinion,
        contract=contract_state,
        blocks=[_block_to_view(b) for b in blocks],
        live_case=_read_live_case_sync(db, session_row.plan_id),
    )


def register_vault_heir(
    db: Session,
    session_row: DemoSession,
    command: CreateVaultHeirCommand,
) -> VaultOverviewView:
    ensure_vault_seeded_for_plan(db, session_row.plan_id)
    heirs = ensure_heirs_seeded_for_plan(db, session_row.plan_id)
    if len(heirs) >= 8:
        raise PlanError(409, "MAX_HEIRS_REACHED", "Limite de 8 herdeiros por cofre na demonstração.")

    base_slug = _slugify_heir_id(command.name)
    existing_ids = {h.heir_id for h in heirs}
    heir_id = base_slug
    counter = 2
    while heir_id in existing_ids:
        heir_id = f"{base_slug}_{counter}"
        counter += 1

    db.add(
        DemoVaultHeir(
            id=uuid4(),
            plan_id=session_row.plan_id,
            heir_id=heir_id,
            name=command.name.strip(),
            relationship=command.relationship.strip(),
            is_necessary_heir=command.is_necessary_heir,
            is_minor=command.is_minor,
            created_at=datetime.now(UTC),
        )
    )
    db.flush()
    return read_vault_overview(db, session_row)


def remove_vault_heir(
    db: Session,
    session_row: DemoSession,
    heir_id: str,
) -> VaultOverviewView:
    assets = ensure_vault_seeded_for_plan(db, session_row.plan_id)
    heirs = ensure_heirs_seeded_for_plan(db, session_row.plan_id)
    target = db.scalar(
        select(DemoVaultHeir).where(
            DemoVaultHeir.plan_id == session_row.plan_id,
            DemoVaultHeir.heir_id == heir_id,
        )
    )
    if target is None:
        raise PlanError(404, "HEIR_NOT_FOUND", "Herdeiro não encontrado neste cofre.")
    if len(heirs) <= 1:
        raise PlanError(409, "MIN_ONE_HEIR", "Mantenha ao menos um herdeiro cadastrado no cofre.")
    for asset in assets:
        for item in asset.allocations_json:
            if str(item["heir_id"]) == heir_id and int(item["bps"]) > 0:
                raise PlanError(
                    409,
                    "HEIR_HAS_ALLOCATIONS",
                    "Este herdeiro possui ativos alocados. Remova ou rebalanceie esses ativos antes de excluí-lo.",
                )

    db.delete(target)
    db.flush()
    return read_vault_overview(db, session_row)


def register_vault_asset(
    db: Session,
    session_row: DemoSession,
    command: CreateAssetCommand,
) -> VaultOverviewView:
    ensure_vault_seeded_for_plan(db, session_row.plan_id)
    heirs = ensure_heirs_seeded_for_plan(db, session_row.plan_id)
    heir_by_id = _heir_map_from_list(heirs)

    for alloc in command.allocations:
        if alloc.heir_id not in heir_by_id:
            raise PlanError(422, "UNKNOWN_HEIR", f"Herdeiro '{alloc.heir_id}' não pertence ao plano da demonstração.")

    meta = _ASSET_CLASS_BY_CODE[command.asset_class]
    regime: SuccessionRegimeCode = command.succession_regime or meta.default_regime
    cents = round(command.estimated_value_brl * 100)
    if cents <= 0:
        raise PlanError(422, "INVALID_VALUE", "O valor estimado do ativo deve ser maior que zero.")

    now = datetime.now(UTC)
    asset_id = uuid4()
    alloc_dicts = [{"heir_id": a.heir_id, "bps": a.bps} for a in command.allocations if a.bps > 0]
    leaf_hash = compute_asset_leaf_hash(
        asset_id=asset_id,
        asset_class=command.asset_class,
        jurisdiction=command.jurisdiction,
        succession_regime=regime,
        estimated_value_cents=cents,
        allocations=alloc_dicts,
    )
    metadata = {"referencia": command.identifier_reference.strip()}
    if command.notes.strip():
        metadata["observacao"] = command.notes.strip()

    row = DemoPortfolioAsset(
        id=asset_id,
        plan_id=session_row.plan_id,
        asset_class=command.asset_class,
        title=command.title.strip(),
        custodian=command.custodian.strip(),
        jurisdiction=command.jurisdiction,
        succession_regime=regime,
        estimated_value_cents=cents,
        currency_code="BRL",
        metadata_json=metadata,
        allocations_json=alloc_dicts,
        leaf_hash=leaf_hash,
        created_at=now,
        updated_at=now,
    )
    db.add(row)
    db.flush()

    all_assets = list(
        db.scalars(
            select(DemoPortfolioAsset)
            .where(DemoPortfolioAsset.plan_id == session_row.plan_id)
            .order_by(DemoPortfolioAsset.created_at.asc(), DemoPortfolioAsset.id.asc())
        )
    )
    new_root = compute_merkle_root([a.leaf_hash for a in all_assets])
    corpus_root = get_legal_corpus_view().corpus_merkle_root
    legitima = analyze_legitima(all_assets, heirs)

    _append_chain_block(
        db,
        plan_id=session_row.plan_id,
        merkle_root=new_root,
        legal_corpus_root=corpus_root,
        contract_method="sealPlan(bytes32,bytes32,uint256,bool)",
        event_type="ASSET_REGISTERED",
        status="CONFIRMED",
        gas_used=96_310,
        payload_summary={
            "asset_class": command.asset_class,
            "jurisdiction": command.jurisdiction,
            "succession_regime": regime,
            "leaf_hash_prefix": leaf_hash[:18],
            "asset_count": len(all_assets),
            "legitima_compliant": legitima.legitima_compliant,
            "necessary_heirs_share_bps": legitima.necessary_heirs_share_bps,
        },
        timestamp=now,
    )
    db.flush()
    return read_vault_overview(db, session_row)


def remove_vault_asset(
    db: Session,
    session_row: DemoSession,
    asset_id: UUID,
) -> VaultOverviewView:
    assets = ensure_vault_seeded_for_plan(db, session_row.plan_id)
    target = next((a for a in assets if a.id == asset_id), None)
    if target is None:
        raise PlanError(404, "ASSET_NOT_FOUND", "Ativo não encontrado no cofre da sessão.")
    if len(assets) <= 1:
        raise PlanError(409, "MIN_ONE_ASSET", "Mantenha ao menos um ativo cadastrado no cofre.")

    removed_class = target.asset_class
    db.delete(target)
    db.flush()

    remaining = sorted(
        (a for a in assets if a.id != asset_id),
        key=lambda a: (a.created_at, a.id),
    )
    new_root = compute_merkle_root([a.leaf_hash for a in remaining])
    corpus_root = get_legal_corpus_view().corpus_merkle_root
    heirs = ensure_heirs_seeded_for_plan(db, session_row.plan_id)
    legitima = analyze_legitima(remaining, heirs)
    now = datetime.now(UTC)

    _append_chain_block(
        db,
        plan_id=session_row.plan_id,
        merkle_root=new_root,
        legal_corpus_root=corpus_root,
        contract_method="sealPlan(bytes32,bytes32,uint256,bool)",
        event_type="PORTFOLIO_SEALED",
        status="CONFIRMED",
        gas_used=84_190,
        payload_summary={
            "action": "ASSET_REMOVED",
            "removed_asset_class": removed_class,
            "asset_count": len(remaining),
            "legitima_compliant": legitima.legitima_compliant,
        },
        timestamp=now,
    )
    db.flush()
    return read_vault_overview(db, session_row)


def verify_vault_chain(db: Session, session_row: DemoSession) -> ChainVerificationView:
    assets = ensure_vault_seeded_for_plan(db, session_row.plan_id)
    blocks = list(
        db.scalars(
            select(DemoChainBlock)
            .where(DemoChainBlock.plan_id == session_row.plan_id)
            .order_by(DemoChainBlock.block_number.asc())
        )
    )
    block_errors: list[str] = []
    expected_prev = GENESIS_PREV_HASH

    for expected_num, block in enumerate(blocks):
        if block.block_number != expected_num:
            block_errors.append(f"Sequência quebrada no bloco #{block.block_number}.")
        if block.prev_hash != expected_prev:
            block_errors.append(f"prev_hash divergente no bloco #{block.block_number}.")
        calc_tx, calc_block = _compute_block_hashes(
            plan_id=session_row.plan_id,
            block_number=block.block_number,
            prev_hash=block.prev_hash,
            merkle_root=block.merkle_root,
            legal_corpus_root=block.legal_corpus_root,
            contract_address=block.contract_address,
            contract_method=block.contract_method,
            event_type=block.event_type,
            status=block.status,
            payload_summary=dict(block.payload_summary or {}),
        )
        if calc_tx != block.tx_hash or calc_block != block.block_hash:
            block_errors.append(f"Hash adulterado detectado no bloco #{block.block_number}.")
        expected_prev = block.block_hash

    recomputed_leaves = [
        compute_asset_leaf_hash(
            asset_id=a.id,
            asset_class=a.asset_class,
            jurisdiction=a.jurisdiction,
            succession_regime=a.succession_regime,
            estimated_value_cents=int(a.estimated_value_cents),
            allocations=list(a.allocations_json),
        )
        for a in assets
    ]
    expected_root = compute_merkle_root(recomputed_leaves)
    latest_root = blocks[-1].merkle_root if blocks else GENESIS_PREV_HASH

    proofs: list[AssetMerkleProofView] = []
    all_proofs_valid = expected_root == latest_root
    for idx, asset in enumerate(assets):
        leaf = recomputed_leaves[idx]
        steps = compute_merkle_proof(recomputed_leaves, idx)
        ok = (leaf == asset.leaf_hash) and verify_merkle_proof(leaf, steps, expected_root)
        if not ok:
            all_proofs_valid = False
        proofs.append(
            AssetMerkleProofView(
                asset_id=asset.id,
                title=asset.title,
                asset_class=cast(AssetClassCode, asset.asset_class),
                leaf_hash=leaf,
                proof_steps=steps,
                verified_against_root=ok,
            )
        )

    return ChainVerificationView(
        chain_valid=len(block_errors) == 0 and len(blocks) > 0,
        merkle_valid=all_proofs_valid,
        verified_blocks=len(blocks),
        expected_merkle_root=expected_root,
        latest_block_merkle_root=latest_root,
        legal_corpus_root=get_legal_corpus_view().corpus_merkle_root,
        block_errors=block_errors,
        asset_proofs=proofs,
        checked_at=datetime.now(UTC),
    )


def simulate_vault_contract(
    db: Session,
    session_row: DemoSession,
    command: SimulateContractCommand,
) -> ContractSimulationView:
    """Execute deterministic Solidity require(...) trace on Continuum Testnet and anchor tx receipt."""
    assets = ensure_vault_seeded_for_plan(db, session_row.plan_id)
    heirs = ensure_heirs_seeded_for_plan(db, session_row.plan_id)
    legitima = analyze_legitima(assets, heirs)
    merkle_root = compute_merkle_root([a.leaf_hash for a in assets])
    corpus_root = get_legal_corpus_view().corpus_merkle_root

    # Check if there is also an active dispute in the main succession case (if any)
    case_row = db.scalar(
        select(DemoSuccessionCase).where(DemoSuccessionCase.plan_id == session_row.plan_id).limit(1)
    )
    effective_disputed = command.disputed or (
        case_row is not None and case_row.case_status in {"DISPUTED", "REVOKED"}
    )
    legitima_ok = legitima.legitima_compliant if command.enforce_legitima else True

    checks = [
        ContractRequireCheckView(
            expression="require(!disputed, \"CASE_DISPUTED\")",
            revert_code="CASE_DISPUTED",
            passed=not effective_disputed,
            detail="Nenhuma contestação ou revogação ativa."
            if not effective_disputed
            else "Contrato congelado: contestação ou revogação ativa detectada.",
        ),
        ContractRequireCheckView(
            expression="require(planMerkleRoot != bytes32(0) && registeredAssetCount > 0, \"PLAN_NOT_SEALED\")",
            revert_code="PLAN_NOT_SEALED",
            passed=len(assets) > 0,
            detail=f"{len(assets)} ativos selados na Merkle Root {merkle_root[:14]}….",
        ),
        ContractRequireCheckView(
            expression="require(evidenceSealed, \"EVIDENCE_NOT_SEALED\")",
            revert_code="EVIDENCE_NOT_SEALED",
            passed=command.evidence_sealed,
            detail="Atestado institucional PT-BR/EN selado on-chain."
            if command.evidence_sealed
            else "Falta selar a conferência documental institucional.",
        ),
        ContractRequireCheckView(
            expression="require(legitimaCompliant, \"LEGITIMA_VIOLATED\")",
            revert_code="LEGITIMA_VIOLATED",
            passed=legitima_ok,
            detail=f"Herdeiros necessários com {legitima.necessary_heirs_share_bps / 100:.2f}% (>= 50% CC art. 1.846)."
            if legitima_ok
            else f"Legítima violada: apenas {legitima.necessary_heirs_share_bps / 100:.2f}% destinados aos herdeiros necessários.",
        ),
        ContractRequireCheckView(
            expression="require(guardianApprovalsCount >= GUARDIAN_THRESHOLD, \"QUORUM_NOT_REACHED\")",
            revert_code="QUORUM_NOT_REACHED",
            passed=command.guardian_approvals >= 2,
            detail=f"Quórum de guardiões distintos: {command.guardian_approvals}/3 (mínimo 2)."
            if command.guardian_approvals >= 2
            else f"Quórum insuficiente: {command.guardian_approvals}/3 guardiões confirmados (mínimo 2).",
        ),
    ]
    if legitima.has_minor_heir:
        checks.append(
            ContractRequireCheckView(
                expression="require(!hasMinorHeir || minorRepresentativeApproved, \"MINOR_REPRESENTATIVE_REQUIRED\")",
                revert_code="MINOR_REPRESENTATIVE_REQUIRED",
                passed=command.minor_representative_approved,
                detail="Representante legal de herdeiro menor aprovado (CC art. 1.690 / CPC art. 610)."
                if command.minor_representative_approved
                else "Herdeiro menor cadastrado: liberação bloqueada até aprovação de representante legal.",
            )
        )

    first_failed = next((c for c in checks if not c.passed), None)
    status: Literal["CONFIRMED", "REVERTED"] = "REVERTED" if first_failed else "CONFIRMED"
    revert_reason = first_failed.revert_code if first_failed else None
    emitted_event = (
        f"SuccessionExecuted(merkleRoot={merkle_root[:14]}…, assetCount={len(assets)})"
        if status == "CONFIRMED"
        else None
    )
    gas_used = 164_890 if status == "CONFIRMED" else 48_210
    now = datetime.now(UTC)

    block = _append_chain_block(
        db,
        plan_id=session_row.plan_id,
        merkle_root=merkle_root,
        legal_corpus_root=corpus_root,
        contract_method="executeSuccession()",
        event_type="CONTRACT_SIMULATION_PASSED" if status == "CONFIRMED" else "CONTRACT_SIMULATION_REVERTED",
        status=status,
        gas_used=gas_used,
        payload_summary={
            "evidence_sealed": command.evidence_sealed,
            "guardian_approvals": command.guardian_approvals,
            "disputed": effective_disputed,
            "legitima_compliant": legitima_ok,
            "revert_reason": revert_reason,
            "asset_count": len(assets),
        },
        timestamp=now,
    )
    db.flush()

    return ContractSimulationView(
        method="ContinuumSuccessionVault.executeSuccession()",
        status=status,
        revert_reason=revert_reason,
        emitted_event=emitted_event,
        gas_used=gas_used,
        tx_hash=block.tx_hash,
        block_number=block.block_number,
        contract_address=block.contract_address,
        merkle_root=merkle_root,
        checks=checks,
        block=_block_to_view(block),
    )


def count_total_vault_blocks(db: Session) -> int:
    return int(db.scalar(select(func.count(DemoChainBlock.id))) or 0)
