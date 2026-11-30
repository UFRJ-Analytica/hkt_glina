"""Unit tests for curated Brazilian legal corpus, legitima calculator, and Merkle proof engine."""

from datetime import UTC, datetime
from uuid import uuid4

from app.db import DemoPortfolioAsset
from app.legal_corpus import compute_merkle_root, get_legal_corpus_view
from app.vault import (
    analyze_legitima,
    build_ai_legal_opinion,
    compute_asset_leaf_hash,
    compute_merkle_proof,
    verify_merkle_proof,
)


def _fake_asset(
    *,
    asset_class: str,
    regime: str,
    cents: int,
    allocations: list[dict[str, object]],
) -> DemoPortfolioAsset:
    now = datetime.now(UTC)
    asset_id = uuid4()
    return DemoPortfolioAsset(
        id=asset_id,
        plan_id=uuid4(),
        asset_class=asset_class,
        title=f"Ativo {asset_class}",
        custodian="Custódia Fictícia",
        jurisdiction="BR",
        succession_regime=regime,
        estimated_value_cents=cents,
        currency_code="BRL",
        metadata_json={"referencia": "REF-001"},
        allocations_json=allocations,
        leaf_hash=compute_asset_leaf_hash(
            asset_id=asset_id,
            asset_class=asset_class,
            jurisdiction="BR",
            succession_regime=regime,
            estimated_value_cents=cents,
            allocations=allocations,
        ),
        created_at=now,
        updated_at=now,
    )


def test_legal_corpus_deterministic_merkle_root_and_filtering() -> None:
    corpus = get_legal_corpus_view()
    assert corpus.article_count == 12
    assert corpus.corpus_merkle_root.startswith("0x")
    assert len(corpus.corpus_merkle_root) == 66

    pension = get_legal_corpus_view(asset_class="PENSION_INSURANCE")
    codes = {a.code for a in pension.articles}
    assert "CC-794" in codes

    search = get_legal_corpus_view(query="legítima")
    assert any(a.code == "CC-1846" for a in search.articles)


def test_merkle_proof_generation_and_tamper_detection() -> None:
    leaves = [
        compute_asset_leaf_hash(
            asset_id=uuid4(),
            asset_class="CRYPTO_WEB3",
            jurisdiction="GLOBAL",
            succession_regime="PROGRAMMABLE_ONCHAIN",
            estimated_value_cents=100_000 * (i + 1),
            allocations=[{"heir_id": "pedro_almeida", "bps": 10000}],
        )
        for i in range(7)
    ]
    root = compute_merkle_root(leaves)
    for idx, leaf in enumerate(leaves):
        proof = compute_merkle_proof(leaves, idx)
        assert verify_merkle_proof(leaf, proof, root) is True

    tampered_leaf = "0x" + ("f" * 64)
    assert verify_merkle_proof(tampered_leaf, compute_merkle_proof(leaves, 0), root) is False


def test_legitima_separates_vgbl_outside_inventory_and_blocks_violation() -> None:
    # 1.000.000 BRL in inventory (60% necessary heirs, 40% third party) + 2.000.000 BRL VGBL 100% third party
    # Because VGBL is OUTSIDE_INVENTORY (CC art. 794), legitima MUST remain compliant (60% >= 50%)!
    compliant_assets = [
        _fake_asset(
            asset_class="REAL_ESTATE",
            regime="INVENTORY_LEGITIMA",
            cents=100_000_000,
            allocations=[
                {"heir_id": "pedro_almeida", "bps": 6000},
                {"heir_id": "instituto_horizonte", "bps": 4000},
            ],
        ),
        _fake_asset(
            asset_class="PENSION_INSURANCE",
            regime="OUTSIDE_INVENTORY",
            cents=200_000_000,
            allocations=[{"heir_id": "instituto_horizonte", "bps": 10000}],
        ),
    ]
    result = analyze_legitima(compliant_assets)
    assert result.legitima_compliant is True
    assert result.necessary_heirs_share_bps == 6000
    assert result.outside_inventory_cents == 200_000_000
    assert result.deficit_cents == 0

    # Now add a 1.000.000 BRL offshore asset 100% to third party -> necessary heirs drop to 30% (< 50%)!
    violated_assets = [
        *compliant_assets,
        _fake_asset(
            asset_class="OFFSHORE_INVESTMENT",
            regime="INVENTORY_LEGITIMA",
            cents=100_000_000,
            allocations=[{"heir_id": "instituto_horizonte", "bps": 10000}],
        ),
    ]
    violated = analyze_legitima(violated_assets)
    assert violated.legitima_compliant is False
    assert violated.necessary_heirs_share_bps == 3000
    assert violated.deficit_cents == 40_000_000
    assert any(a.code == "LEGITIMA_VIOLATED" and a.severity == "BLOCKER" for a in violated.alerts)

    opinion = build_ai_legal_opinion(violated_assets, violated)
    assert opinion.provider_mode == "DETERMINISTIC_RAG"
    cited = {a.code for a in opinion.cited_articles}
    assert "CC-1846" in cited
    assert "CC-794" in cited


def test_dynamic_minor_heir_triggers_minor_protection_and_progressive_itcmd() -> None:
    from app.vault import HeirProfileView, analyze_legitima

    heirs = [
        HeirProfileView(
            heir_id="pedro_almeida",
            name="Pedro Almeida",
            relationship="Filho · Herdeiro necessário",
            is_necessary_heir=True,
            is_minor=False,
        ),
        HeirProfileView(
            heir_id="lucas_almeida",
            name="Lucas Almeida (Menor)",
            relationship="Filho menor · Herdeiro necessário",
            is_necessary_heir=True,
            is_minor=True,
        ),
    ]
    assets = [
        _fake_asset(
            asset_class="REAL_ESTATE",
            regime="INVENTORY_LEGITIMA",
            cents=500_000_000,  # R$ 5M -> 8% didactic bracket
            allocations=[
                {"heir_id": "pedro_almeida", "bps": 6000},
                {"heir_id": "lucas_almeida", "bps": 4000},
            ],
        ),
        _fake_asset(
            asset_class="PENSION_INSURANCE",
            regime="OUTSIDE_INVENTORY",
            cents=100_000_000,  # R$ 1M exempt from ITCMD under CC art. 794
            allocations=[{"heir_id": "pedro_almeida", "bps": 10000}],
        ),
    ]
    result = analyze_legitima(assets, heirs)
    assert result.has_minor_heir is True
    assert result.estimated_itcmd_rate_bps == 800
    assert result.estimated_itcmd_cents == 40_000_000
    assert result.itcmd_exempt_cents == 100_000_000
    alert_codes = {a.code for a in result.alerts}
    assert "MINOR_PROTECTION_REQUIRED" in alert_codes
