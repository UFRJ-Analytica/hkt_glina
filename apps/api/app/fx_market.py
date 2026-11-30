"""Challenge 09 integration: Tokenized FX Market (USD-T <-> BRL-T) with approved-wallet guardrails.

Demonstrates how a Continuum succession redemption output (fictional USD-T) integrates with
an institutional tokenized FX exchange: approved wallets (allowlist/KYC), offer creation,
counterparty proposal, atomic DvP settlement under SELECT FOR UPDATE, and strict blocking of
unapproved wallets or double execution.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from hashlib import sha256
from typing import Literal, TypedDict, cast
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import DemoFxOrder, DemoFxTransfer, DemoFxWallet
from app.plans import PlanError

FxOrderStatus = Literal["OPEN_OFFER", "PROPOSED", "SETTLED", "REJECTED_UNAPPROVED"]
KycStatus = Literal["APPROVED", "PENDING", "BLOCKED"]


class _SeedWallet(TypedDict):
    wallet_address: str
    owner_label: str
    owner_role: str
    kyc_status: str
    usd_t_balance_cents: int
    brl_t_balance_cents: int

PEDRO_WALLET = "0xBEN000000000000000000000000000000000PEDR"
GLINA_MAKER_WALLET = "0xMKR000000000000000000000000000000000GLIN"
ATLANTICO_MAKER_WALLET = "0xMKR000000000000000000000000000000000ATLA"
BLOCKED_WALLET = "0xBAD0000000000000000000000000000000000BLK"

_SEED_WALLETS: tuple[_SeedWallet, ...] = (
    {
        "wallet_address": PEDRO_WALLET,
        "owner_label": "Pedro Almeida · Beneficiário Continuum (Saída Resgate USD-T)",
        "owner_role": "BENEFICIARY",
        "kyc_status": "APPROVED",
        "usd_t_balance_cents": 588_000,  # 5.880,00 USD-T fictícios (saída líquida Caso A)
        "brl_t_balance_cents": 0,
    },
    {
        "wallet_address": GLINA_MAKER_WALLET,
        "owner_label": "Mesa Glina FX Liquidity · Provedor Aprovado",
        "owner_role": "LIQUIDITY_MAKER",
        "kyc_status": "APPROVED",
        "usd_t_balance_cents": 2_500_000,  # 25.000,00 USD-T
        "brl_t_balance_cents": 25_000_000,  # 250.000,00 BRL-T
    },
    {
        "wallet_address": ATLANTICO_MAKER_WALLET,
        "owner_label": "Mesa Atlântico Cambial · Provedor Aprovado",
        "owner_role": "LIQUIDITY_MAKER",
        "kyc_status": "APPROVED",
        "usd_t_balance_cents": 1_500_000,  # 15.000,00 USD-T
        "brl_t_balance_cents": 18_000_000,  # 180.000,00 BRL-T
    },
    {
        "wallet_address": BLOCKED_WALLET,
        "owner_label": "Carteira Externa Sem KYC · Bloqueada (Teste de Segurança)",
        "owner_role": "UNAPPROVED_OUTSIDER",
        "kyc_status": "BLOCKED",
        "usd_t_balance_cents": 100_000,
        "brl_t_balance_cents": 10_000_000,
    },
)


class FxWalletView(BaseModel):
    wallet_address: str
    owner_label: str
    owner_role: str
    kyc_status: KycStatus
    usd_t_balance_cents: int
    brl_t_balance_cents: int
    demo_cc_units_balance: int = 0
    updated_at: datetime


class EconomicPricingScenarioView(BaseModel):
    code: Literal["PORTABILITY", "REDEMPTION_MARKET09", "REDEMPTION_RETAIL_BENCHMARK"]
    label: str
    early_redemption_penalty_bps: int
    penalty_usd_t_cents: int
    fx_spread_bps: int
    effective_rate_brl_per_usd: float
    net_output_label: str
    net_brl_t_equivalent_cents: int
    total_friction_bps: int
    rationale: str


class EconomicComparisonView(BaseModel):
    reference_units: int
    nav_usd_t_per_unit: int
    gross_usd_t_cents: int
    screen_rate_brl_per_usd: float
    market09_rate_brl_per_usd: float
    early_redemption_penalty_bps: int
    savings_market09_vs_retail_brl_cents: int
    scenarios: list[EconomicPricingScenarioView]
    methodology_note: str


class FxTransferView(BaseModel):
    id: UUID
    order_id: UUID
    wallet_address: str
    currency: str
    delta_cents: int
    balance_after_cents: int
    created_at: datetime


class FxOrderView(BaseModel):
    id: UUID
    source_settlement_order_id: UUID | None
    maker_wallet: str
    taker_wallet: str | None
    sell_currency: str
    buy_currency: str
    sell_amount_cents: int
    rate_bps: int
    buy_amount_cents: int
    status: FxOrderStatus
    atomic_tx_hash: str | None
    created_at: datetime
    settled_at: datetime | None
    transfers: list[FxTransferView]


class FxMarketOverviewView(BaseModel):
    integration_name: str
    settlement_mode: Literal["SIMULATED_ATOMIC_DVP"] = "SIMULATED_ATOMIC_DVP"
    disclaimer: str
    wallets: list[FxWalletView]
    orders: list[FxOrderView]
    economic_comparison: EconomicComparisonView | None = None


class CreateFxOfferCommand(BaseModel):
    model_config = ConfigDict(extra="forbid")

    maker_wallet: str = Field(default=PEDRO_WALLET, min_length=10, max_length=42)
    sell_amount_usd_t: float = Field(gt=0, le=500_000)
    rate_brl_per_usd: float = Field(default=5.45, gt=0.1, le=50.0)
    source_settlement_order_id: UUID | None = None


class ProposeFxMatchCommand(BaseModel):
    model_config = ConfigDict(extra="forbid")

    taker_wallet: str = Field(default=GLINA_MAKER_WALLET, min_length=10, max_length=42)
    proposed_rate_brl_per_usd: float = Field(default=5.48, gt=0.1, le=50.0)


def ensure_fx_market_seeded(db: Session) -> list[DemoFxWallet]:
    existing = list(
        db.scalars(select(DemoFxWallet).order_by(DemoFxWallet.wallet_address.asc()))
    )
    if existing:
        return existing
    now = datetime.now(UTC)
    created: list[DemoFxWallet] = []
    for spec in _SEED_WALLETS:
        wallet = DemoFxWallet(
            wallet_address=str(spec["wallet_address"]),
            owner_label=str(spec["owner_label"]),
            owner_role=str(spec["owner_role"]),
            kyc_status=str(spec["kyc_status"]),
            usd_t_balance_cents=spec["usd_t_balance_cents"],
            brl_t_balance_cents=spec["brl_t_balance_cents"],
            updated_at=now,
        )
        db.add(wallet)
        created.append(wallet)
    db.flush()
    return created


def _wallet_to_view(wallet: DemoFxWallet) -> FxWalletView:
    return FxWalletView(
        wallet_address=wallet.wallet_address,
        owner_label=wallet.owner_label,
        owner_role=wallet.owner_role,
        kyc_status=cast(KycStatus, wallet.kyc_status),
        usd_t_balance_cents=int(wallet.usd_t_balance_cents),
        brl_t_balance_cents=int(wallet.brl_t_balance_cents),
        demo_cc_units_balance=int(getattr(wallet, "demo_cc_units_balance", 0) or 0),
        updated_at=wallet.updated_at,
    )


def build_economic_comparison() -> EconomicComparisonView:
    """Open numerical pricing rule comparing Portability vs. Market 09 Redemption vs. Retail FX."""
    units = 600
    nav = 10
    gross_usd_t_cents = units * nav * 100  # 6,000.00 USD-T
    screen_rate = 5.50
    market09_rate = 5.48
    retail_rate = 5.28
    penalty_bps = 200  # 2.00% fictitious early redemption penalty (Policy A)
    penalty_usd_t_cents = (gross_usd_t_cents * penalty_bps) // 10_000  # 120.00 USD-T
    net_usd_t_cents = gross_usd_t_cents - penalty_usd_t_cents  # 5,880.00 USD-T

    portability_brl_eq = round(gross_usd_t_cents * screen_rate)  # 33,000.00 BRL-T notional
    market09_brl = round(net_usd_t_cents * market09_rate)  # 32,222.40 BRL-T
    retail_brl = round(net_usd_t_cents * retail_rate)  # 31,046.40 BRL-T
    market09_spread_bps = round(((screen_rate - market09_rate) / screen_rate) * 10_000)  # 36 bps
    retail_spread_bps = round(((screen_rate - retail_rate) / screen_rate) * 10_000)  # 400 bps

    market09_friction_bps = round(((portability_brl_eq - market09_brl) / portability_brl_eq) * 10_000)
    retail_friction_bps = round(((portability_brl_eq - retail_brl) / portability_brl_eq) * 10_000)

    return EconomicComparisonView(
        reference_units=units,
        nav_usd_t_per_unit=nav,
        gross_usd_t_cents=gross_usd_t_cents,
        screen_rate_brl_per_usd=screen_rate,
        market09_rate_brl_per_usd=market09_rate,
        early_redemption_penalty_bps=penalty_bps,
        savings_market09_vs_retail_brl_cents=market09_brl - retail_brl,
        scenarios=[
            EconomicPricingScenarioView(
                code="PORTABILITY",
                label="Portabilidade integral (Cotas DEMO-CC)",
                early_redemption_penalty_bps=0,
                penalty_usd_t_cents=0,
                fx_spread_bps=0,
                effective_rate_brl_per_usd=screen_rate,
                net_output_label="600 cotas DEMO-CC (sem venda forçada)",
                net_brl_t_equivalent_cents=portability_brl_eq,
                total_friction_bps=0,
                rationale=(
                    "Preserva 100% da posição em moeda forte e zera penalidade de carência + spread cambial. "
                    "Ideal quando o beneficiário não precisa de liquidez imediata em reais."
                ),
            ),
            EconomicPricingScenarioView(
                code="REDEMPTION_MARKET09",
                label="Resgate antecipado + Mercado 09 (DvP)",
                early_redemption_penalty_bps=penalty_bps,
                penalty_usd_t_cents=penalty_usd_t_cents,
                fx_spread_bps=market09_spread_bps,
                effective_rate_brl_per_usd=market09_rate,
                net_output_label="5.880,00 USD-T → 32.222,40 BRL-T",
                net_brl_t_equivalent_cents=market09_brl,
                total_friction_bps=market09_friction_bps,
                rationale=(
                    "Paga 2,00% de penalidade contratual de carência, mas converte USD-T→BRL-T com spread "
                    "institucional de ~0,36% e liquidação atômica DvP entre carteiras KYC."
                ),
            ),
            EconomicPricingScenarioView(
                code="REDEMPTION_RETAIL_BENCHMARK",
                label="Referência didática · Câmbio varejo tradicional",
                early_redemption_penalty_bps=penalty_bps,
                penalty_usd_t_cents=penalty_usd_t_cents,
                fx_spread_bps=retail_spread_bps,
                effective_rate_brl_per_usd=retail_rate,
                net_output_label="5.880,00 USD-T → 31.046,40 BRL-T",
                net_brl_t_equivalent_cents=retail_brl,
                total_friction_bps=retail_friction_bps,
                rationale=(
                    "Referência ilustrativa com spread bancário de 4,00% sobre a taxa de tela (5,50 → 5,28). "
                    "Mostra a economia transparente do Mercado 09 para quem precisa liquidar em reais."
                ),
            ),
        ],
        methodology_note=(
            "Regra econômica aberta (fictícia): Taxa de tela = 5,50 BRL-T/USD-T · "
            "Penalidade de carência (<90 dias, Regra A) = 2,00% · "
            "Spread Mercado 09 = 0,36% (5,48) · Spread varejo ilustrativo = 4,00% (5,28)."
        ),
    )


def _order_to_view(db: Session, order: DemoFxOrder) -> FxOrderView:
    transfers = list(
        db.scalars(
            select(DemoFxTransfer)
            .where(DemoFxTransfer.order_id == order.id)
            .order_by(DemoFxTransfer.created_at.asc(), DemoFxTransfer.id.asc())
        )
    )
    return FxOrderView(
        id=order.id,
        source_settlement_order_id=order.source_settlement_order_id,
        maker_wallet=order.maker_wallet,
        taker_wallet=order.taker_wallet,
        sell_currency=order.sell_currency,
        buy_currency=order.buy_currency,
        sell_amount_cents=int(order.sell_amount_cents),
        rate_bps=order.rate_bps,
        buy_amount_cents=int(order.buy_amount_cents),
        status=cast(FxOrderStatus, order.status),
        atomic_tx_hash=order.atomic_tx_hash,
        created_at=order.created_at,
        settled_at=order.settled_at,
        transfers=[
            FxTransferView(
                id=t.id,
                order_id=t.order_id,
                wallet_address=t.wallet_address,
                currency=t.currency,
                delta_cents=int(t.delta_cents),
                balance_after_cents=int(t.balance_after_cents),
                created_at=t.created_at,
            )
            for t in transfers
        ],
    )


def read_fx_market_overview(db: Session) -> FxMarketOverviewView:
    wallets = ensure_fx_market_seeded(db)
    orders = list(
        db.scalars(select(DemoFxOrder).order_by(DemoFxOrder.created_at.desc()).limit(25))
    )
    return FxMarketOverviewView(
        integration_name="Integração Desafio 06 → Mercado de Câmbio Tokenizado (Desafio 09)",
        disclaimer=(
            "Mercado de câmbio simulado de moedas tokenizadas fictícias (USD-T ↔ BRL-T) entre carteiras "
            "aprovadas (allowlist). Sem movimentação real de moeda ou blockchain pública."
        ),
        wallets=[_wallet_to_view(w) for w in wallets],
        orders=[_order_to_view(db, o) for o in orders],
        economic_comparison=build_economic_comparison(),
    )


def _require_approved_wallet(
    db: Session, wallet_address: str, *, lock: bool = False
) -> DemoFxWallet:
    query = select(DemoFxWallet).where(DemoFxWallet.wallet_address == wallet_address)
    wallet = db.scalar(query.with_for_update() if lock else query)
    if wallet is None:
        raise PlanError(
            404,
            "WALLET_NOT_FOUND",
            f"Carteira '{wallet_address}' não registrada no mercado de câmbio.",
        )
    if wallet.kyc_status != "APPROVED":
        raise PlanError(
            403,
            "WALLET_NOT_APPROVED",
            f"Transferência bloqueada: a carteira '{wallet.owner_label}' possui status KYC {wallet.kyc_status} (não aprovada).",
        )
    return wallet


def create_fx_offer(db: Session, command: CreateFxOfferCommand) -> FxOrderView:
    ensure_fx_market_seeded(db)
    maker = _require_approved_wallet(db, command.maker_wallet, lock=True)

    sell_cents = round(command.sell_amount_usd_t * 100)
    rate_bps = round(command.rate_brl_per_usd * 10_000)
    buy_cents = (sell_cents * rate_bps) // 10_000
    if sell_cents <= 0 or buy_cents <= 0:
        raise PlanError(422, "INVALID_FX_AMOUNT", "Valor de venda ou taxa inválida.")
    if maker.usd_t_balance_cents < sell_cents:
        raise PlanError(
            422,
            "INSUFFICIENT_USD_T_BALANCE",
            f"Saldo insuficiente em USD-T na carteira do ofertante ({maker.usd_t_balance_cents / 100:,.2f} USD-T disponíveis).",
        )

    now = datetime.now(UTC)
    order = DemoFxOrder(
        id=uuid4(),
        source_settlement_order_id=command.source_settlement_order_id,
        maker_wallet=maker.wallet_address,
        taker_wallet=None,
        sell_currency="USD-T",
        buy_currency="BRL-T",
        sell_amount_cents=sell_cents,
        rate_bps=rate_bps,
        buy_amount_cents=buy_cents,
        status="OPEN_OFFER",
        atomic_tx_hash=None,
        idempotency_key=None,
        created_at=now,
        settled_at=None,
    )
    db.add(order)
    db.flush()
    return _order_to_view(db, order)


def propose_fx_match(
    db: Session, order_id: UUID, command: ProposeFxMatchCommand
) -> FxOrderView:
    ensure_fx_market_seeded(db)
    order = db.scalar(
        select(DemoFxOrder).where(DemoFxOrder.id == order_id).with_for_update()
    )
    if order is None:
        raise PlanError(404, "FX_ORDER_NOT_FOUND", "Oferta de câmbio não encontrada.")
    if order.status == "SETTLED":
        raise PlanError(409, "FX_ORDER_ALREADY_SETTLED", "Esta ordem já foi liquidada.")

    taker = _require_approved_wallet(db, command.taker_wallet, lock=True)
    if taker.wallet_address == order.maker_wallet:
        raise PlanError(
            422,
            "SELF_TRADE_PROHIBITED",
            "A contraparte da proposta precisa ser uma carteira aprovada distinta do ofertante.",
        )

    rate_bps = round(command.proposed_rate_brl_per_usd * 10_000)
    buy_cents = (int(order.sell_amount_cents) * rate_bps) // 10_000
    if taker.brl_t_balance_cents < buy_cents:
        raise PlanError(
            422,
            "INSUFFICIENT_BRL_T_LIQUIDITY",
            "A contraparte não possui saldo suficiente em BRL-T para cobrir esta proposta.",
        )

    order.taker_wallet = taker.wallet_address
    order.rate_bps = rate_bps
    order.buy_amount_cents = buy_cents
    order.status = "PROPOSED"
    db.flush()
    return _order_to_view(db, order)


def settle_fx_order(
    db: Session, order_id: UUID, *, idempotency_key: str | None = None
) -> FxOrderView:
    """Atomic Delivery-vs-Payment settlement between two KYC-approved wallets."""
    ensure_fx_market_seeded(db)
    order = db.scalar(
        select(DemoFxOrder).where(DemoFxOrder.id == order_id).with_for_update()
    )
    if order is None:
        raise PlanError(404, "FX_ORDER_NOT_FOUND", "Ordem de câmbio não encontrada.")
    if order.status == "SETTLED":
        if idempotency_key and order.idempotency_key == idempotency_key:
            return _order_to_view(db, order)
        raise PlanError(
            409,
            "FX_ORDER_ALREADY_SETTLED",
            "Liquidação bloqueada: esta ordem de câmbio já foi liquidada atomicamente.",
        )
    if order.status != "PROPOSED" or order.taker_wallet is None:
        raise PlanError(
            409,
            "PROPOSAL_REQUIRED",
            "É necessário registrar uma proposta de contraparte aprovada antes do aceite e liquidação.",
        )

    # Lock both wallets in deterministic address order to prevent deadlocks under concurrency.
    wallet_addrs = sorted([order.maker_wallet, order.taker_wallet])
    locked = {
        addr: _require_approved_wallet(db, addr, lock=True) for addr in wallet_addrs
    }
    maker = locked[order.maker_wallet]
    taker = locked[order.taker_wallet]

    sell_cents = int(order.sell_amount_cents)
    buy_cents = int(order.buy_amount_cents)
    if maker.usd_t_balance_cents < sell_cents:
        raise PlanError(422, "INSUFFICIENT_USD_T_BALANCE", "Saldo insuficiente em USD-T no momento da liquidação.")
    if taker.brl_t_balance_cents < buy_cents:
        raise PlanError(422, "INSUFFICIENT_BRL_T_LIQUIDITY", "Liquidez insuficiente em BRL-T na contraparte.")

    now = datetime.now(UTC)
    maker.usd_t_balance_cents -= sell_cents
    taker.usd_t_balance_cents += sell_cents
    taker.brl_t_balance_cents -= buy_cents
    maker.brl_t_balance_cents += buy_cents
    maker.updated_at = now
    taker.updated_at = now

    tx_payload = json.dumps(
        {
            "order_id": str(order.id),
            "maker": maker.wallet_address,
            "taker": taker.wallet_address,
            "sell_usd_t_cents": sell_cents,
            "buy_brl_t_cents": buy_cents,
            "rate_bps": order.rate_bps,
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    order.atomic_tx_hash = "0x" + sha256(tx_payload.encode()).hexdigest()
    order.status = "SETTLED"
    order.idempotency_key = idempotency_key
    order.settled_at = now

    entries = [
        DemoFxTransfer(
            id=uuid4(),
            order_id=order.id,
            wallet_address=maker.wallet_address,
            currency="USD-T",
            delta_cents=-sell_cents,
            balance_after_cents=maker.usd_t_balance_cents,
            created_at=now,
        ),
        DemoFxTransfer(
            id=uuid4(),
            order_id=order.id,
            wallet_address=taker.wallet_address,
            currency="USD-T",
            delta_cents=sell_cents,
            balance_after_cents=taker.usd_t_balance_cents,
            created_at=now,
        ),
        DemoFxTransfer(
            id=uuid4(),
            order_id=order.id,
            wallet_address=taker.wallet_address,
            currency="BRL-T",
            delta_cents=-buy_cents,
            balance_after_cents=taker.brl_t_balance_cents,
            created_at=now,
        ),
        DemoFxTransfer(
            id=uuid4(),
            order_id=order.id,
            wallet_address=maker.wallet_address,
            currency="BRL-T",
            delta_cents=buy_cents,
            balance_after_cents=maker.brl_t_balance_cents,
            created_at=now,
        ),
    ]
    for entry in entries:
        db.add(entry)
    db.flush()
    return _order_to_view(db, order)


def credit_fx_wallet_from_redemption(
    db: Session,
    *,
    usd_t_units: int,
    settlement_order_id: UUID,
    timestamp: datetime,
    wallet_address: str = PEDRO_WALLET,
) -> DemoFxWallet:
    """Credit a KYC-approved beneficiary wallet on Market 09 when Challenge 06 settles a redemption."""
    ensure_fx_market_seeded(db)
    wallet = _require_approved_wallet(db, wallet_address, lock=True)
    credit_cents = int(usd_t_units) * 100
    if credit_cents > 0:
        wallet.usd_t_balance_cents += credit_cents
        wallet.updated_at = timestamp
        db.flush()
    _ = settlement_order_id
    return wallet


def credit_fx_wallet_from_portability(
    db: Session,
    *,
    units: int,
    settlement_order_id: UUID,
    timestamp: datetime,
    wallet_address: str = PEDRO_WALLET,
) -> DemoFxWallet:
    """Credit ported DEMO-CC position units to a KYC-approved wallet on Market 09."""
    ensure_fx_market_seeded(db)
    wallet = _require_approved_wallet(db, wallet_address, lock=True)
    if int(units) > 0:
        wallet.demo_cc_units_balance = int(wallet.demo_cc_units_balance or 0) + int(units)
        wallet.updated_at = timestamp
        db.flush()
    _ = settlement_order_id
    return wallet
