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
    updated_at: datetime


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
        updated_at=wallet.updated_at,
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
