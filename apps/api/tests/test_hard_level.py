"""Hard-level tests: Declarative Jurisdiction C, Challenge 09 FX Market, holder revocation & concurrency."""

import os
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from test_demo import BASE, DEMO, headers, start
from test_evidence import ANALYST, _confirmed_fields_for
from test_guardians import GUARDIAN
from test_succession import BENEFICIARY, EVENT, REDEEM

from app.custom_policies import _seal_policy
from app.fx_market import BLOCKED_WALLET, GLINA_MAKER_WALLET, PEDRO_WALLET
from app.main import create_app
from app.policies import (
    MinorPolicyRule,
    PolicyDefinition,
    PolicyEvaluationFacts,
    SettlementPolicyRule,
    evaluate_policy_decision,
)

CUSTOM_POLICIES = f"{BASE}/demo/policies/custom"
MARKET09 = f"{BASE}/demo/market09"
SETTLEMENT = f"{BENEFICIARY}/settlement"


def test_declarative_country_c_policy_evaluates_without_code_changes() -> None:
    now = datetime(2026, 11, 30, 12, 0, tzinfo=UTC)
    policy_c = _seal_policy(
        PolicyDefinition(
            policy_id="C-SUCCESSION",
            version="1.0.0",
            display_name="Jurisdição fictícia C (3/3)",
            summary="Regra declarativa exigindo unanimidade 3/3 e revisão analista.",
            required_evidence=["EVENT_NOTICE", "RELATIONSHIP", "CUSTODIAN_STATEMENT", "ANALYST_REVIEW"],
            guardian_eligible_count=3,
            guardian_threshold=3,
            analyst_review_required=True,
            challenge_period_seconds=90,
            minor=MinorPolicyRule(
                representative_required=True,
                additional_review_required=True,
                direct_receipt_allowed=False,
            ),
            settlement=SettlementPolicyRule(
                portability_allowed=True,
                redemption_allowed=True,
                lockup_days=120,
                early_redemption_penalty_bps=300,
            ),
        )
    )

    # With 2/3 guardians, C must remain PENDING (requires 3/3)
    facts_2_of_3 = PolicyEvaluationFacts(
        structure_jurisdiction="C",
        beneficiary_jurisdiction="C",
        evidences_accepted=3,
        evidences_required=3,
        distinct_guardians_confirmed=2,
        analyst_review_approved=True,
        has_minor=False,
        minor_representative_approved=False,
        open_contestations=0,
        upheld_contestations=0,
        plan_revoked=False,
        challenge_started_at=now - timedelta(seconds=120),
        challenge_until=now - timedelta(seconds=30),
    )
    res_pending = evaluate_policy_decision(facts_2_of_3, now, policy_override=policy_c)
    assert res_pending.outcome == "PENDING"
    assert res_pending.execution_allowed is False
    assert any(r.code == "INSUFFICIENT_DISTINCT_GUARDIANS" for r in res_pending.reasons)

    # With 3/3 guardians + analyst approval + elapsed challenge window, C authorizes!
    facts_3_of_3 = PolicyEvaluationFacts(
        structure_jurisdiction="C",
        beneficiary_jurisdiction="C",
        evidences_accepted=3,
        evidences_required=3,
        distinct_guardians_confirmed=3,
        analyst_review_approved=True,
        has_minor=False,
        minor_representative_approved=False,
        open_contestations=0,
        upheld_contestations=0,
        plan_revoked=False,
        challenge_started_at=now - timedelta(seconds=120),
        challenge_until=now - timedelta(seconds=30),
    )
    res_ok = evaluate_policy_decision(facts_3_of_3, now, policy_override=policy_c)
    assert res_ok.outcome == "AUTHORIZED"
    assert res_ok.execution_allowed is True


@pytest.fixture
def client() -> Iterator[TestClient]:
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL requires migrated and seeded test PostgreSQL")
    with TestClient(create_app(database_url=url, demo_mode=True)) as browser:
        yield browser


def test_custom_policy_c_crud_immutability_and_comparison(client: TestClient) -> None:
    unique_code = f"C{uuid4().hex[:4].upper()}"
    policy_id = f"{unique_code}-SUCCESSION"
    payload = {
        "jurisdiction_code": unique_code,
        "policy_id": policy_id,
        "version": "1.0.0",
        "display_name": f"Jurisdição fictícia {unique_code} — 3/3",
        "summary": "Política declarativa de teste exigindo unanimidade de 3 guardiões.",
        "guardian_eligible_count": 3,
        "guardian_threshold": 3,
        "analyst_review_required": True,
        "challenge_period_seconds": 90,
        "lockup_days": 120,
        "early_redemption_penalty_bps": 300,
    }
    created = client.post(CUSTOM_POLICIES, headers=DEMO, json=payload)
    assert created.status_code == 201
    assert created.json()["policy"]["policy_id"] == policy_id

    # Immutable version must reject duplicate
    dup = client.post(CUSTOM_POLICIES, headers=DEMO, json=payload)
    assert dup.status_code == 409
    assert dup.json()["code"] == "POLICY_VERSION_IMMUTABLE"

    # Compare A vs B vs C with identical facts (2 guardians, no analyst review)
    sim = client.post(
        f"{CUSTOM_POLICIES}/simulate",
        headers=DEMO,
        json={
            "policy_id": policy_id,
            "version": "1.0.0",
            "evidences_accepted": 3,
            "distinct_guardians_confirmed": 2,
            "analyst_review_approved": False,
            "challenge_window_elapsed": True,
        },
    )
    assert sim.status_code == 200
    rows = {r["policy_id"]: r for r in sim.json()["comparisons"]}
    assert rows["A-SUCCESSION"]["outcome"] == "AUTHORIZED"
    assert rows["B-SUCCESSION"]["outcome"] == "PENDING"
    assert rows[policy_id]["outcome"] == "PENDING"

    # Open a real case in the Analyst queue using the newly published declarative Country C policy
    opened = client.post(
        f"{CUSTOM_POLICIES}/open-case",
        headers=DEMO,
        json={"policy_id": policy_id, "version": "1.0.0"},
    )
    assert opened.status_code == 201
    opened_body = opened.json()
    assert opened_body["policy_id"] == policy_id
    assert opened_body["outcome"] == "PENDING"
    assert any(r["code"] == "INSUFFICIENT_DISTINCT_GUARDIANS" for r in opened_body["reasons"])

    # Verify the Analyst Console sees and evaluates the real Country C case via the declarative engine
    with TestClient(client.app) as clara:
        assert clara.post(f"{ANALYST}/session", headers=DEMO, json={"profile": "analyst_clara"}).status_code == 201
        gov = clara.get(f"{ANALYST}/cases/{opened_body['case_id']}/decision")
        assert gov.status_code == 200
        assert gov.json()["decision"]["policy_id"] == policy_id
        assert gov.json()["decision"]["outcome"] == "PENDING"


def test_holder_can_add_and_replace_beneficiaries_preserving_version_history(client: TestClient) -> None:
    plan = start(client)
    updated = client.post(
        f"{BASE}/plans/demo/activate",
        headers=headers(),
        json={
            "expected_plan_id": plan["plan_id"],
            "expected_revision": plan["revision"],
            "beneficiaries": [
                {"id": plan["beneficiaries"][0]["id"], "name": plan["beneficiaries"][0]["name"]},
                {"id": plan["beneficiaries"][1]["id"], "name": plan["beneficiaries"][1]["name"]},
                {"id": "ben_clara_nova", "name": "Clara Almeida (Nova beneficiária)"},
            ],
            "allocations": [
                {"beneficiary_id": plan["beneficiaries"][0]["id"], "bps": 5000},
                {"beneficiary_id": plan["beneficiaries"][1]["id"], "bps": 3000},
                {"beneficiary_id": "ben_clara_nova", "bps": 2000},
            ],
        },
    )
    assert updated.status_code == 200
    body = updated.json()
    assert len(body["beneficiaries"]) == 3
    assert body["versions"][0]["number"] == plan["versions"][0]["number"] + 1
    assert body["versions"][1]["status"] == "SUPERSEDED"


def test_market09_blocks_unapproved_wallets_and_settles_atomically_once(
    client: TestClient,
) -> None:
    overview = client.get(f"{MARKET09}/overview")
    assert overview.status_code == 200
    wallets_before = {w["wallet_address"]: w for w in overview.json()["wallets"]}
    assert wallets_before[BLOCKED_WALLET]["kyc_status"] == "BLOCKED"

    # Unapproved wallet blocked at offer creation
    bad_offer = client.post(
        f"{MARKET09}/offers",
        headers=DEMO,
        json={"maker_wallet": BLOCKED_WALLET, "sell_amount_usd_t": 100, "rate_brl_per_usd": 5.45},
    )
    assert bad_offer.status_code == 403
    assert bad_offer.json()["code"] == "WALLET_NOT_APPROVED"

    # Pedro creates valid USD-T -> BRL-T offer
    offer = client.post(
        f"{MARKET09}/offers",
        headers=DEMO,
        json={"maker_wallet": PEDRO_WALLET, "sell_amount_usd_t": 500, "rate_brl_per_usd": 5.45},
    )
    assert offer.status_code == 201
    order_id = offer.json()["id"]

    # Unapproved wallet blocked at counterparty proposal
    bad_prop = client.post(
        f"{MARKET09}/offers/{order_id}/propose",
        headers=DEMO,
        json={"taker_wallet": BLOCKED_WALLET, "proposed_rate_brl_per_usd": 5.50},
    )
    assert bad_prop.status_code == 403
    assert bad_prop.json()["code"] == "WALLET_NOT_APPROVED"

    # Approved Glina Liquidity Maker proposes match
    prop = client.post(
        f"{MARKET09}/offers/{order_id}/propose",
        headers=DEMO,
        json={"taker_wallet": GLINA_MAKER_WALLET, "proposed_rate_brl_per_usd": 5.50},
    )
    assert prop.status_code == 200
    assert prop.json()["status"] == "PROPOSED"

    # Atomic DvP settlement executes once
    settled = client.post(f"{MARKET09}/offers/{order_id}/settle", headers=DEMO)
    assert settled.status_code == 200
    body = settled.json()
    assert body["status"] == "SETTLED"
    assert body["atomic_tx_hash"].startswith("0x")
    assert len(body["transfers"]) == 4

    # Double settlement blocked
    second = client.post(f"{MARKET09}/offers/{order_id}/settle", headers=DEMO)
    assert second.status_code == 409
    assert second.json()["code"] == "FX_ORDER_ALREADY_SETTLED"


def test_concurrent_holder_revocation_contestation_and_settlement_never_double_executes(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Challenge 06 Guide & Hard Level: simultaneous revocation, contestation, and settlement."""
    from app import decisions, settlement, succession

    t0 = datetime(2026, 11, 30, 14, 0, tzinfo=UTC)
    monkeypatch.setattr(decisions, "now", lambda: t0)
    monkeypatch.setattr(settlement, "now", lambda: t0)
    monkeypatch.setattr(succession, "now", lambda: t0)

    plan = start(client)
    reported = client.post(
        EVENT,
        headers=headers(),
        json={"expected_plan_id": plan["plan_id"], "expected_revision": plan["revision"]},
    )
    assert reported.status_code == 201
    case_id = reported.json()["case_id"]
    inv_token = reported.json()["invitation_token"]

    with TestClient(client.app) as pedro, TestClient(client.app) as clara:
        assert pedro.post(REDEEM, headers=DEMO, json={"token": inv_token}).status_code == 200

        # Accept all 3 evidences as analyst_clara
        assert clara.post(f"{ANALYST}/session", headers=DEMO, json={"profile": "analyst_clara"}).status_code == 201
        detail = clara.get(f"{ANALYST}/cases/{case_id}").json()
        for ev in detail["evidences"]:
            rev = clara.post(
                f"{ANALYST}/evidences/{ev['id']}/review",
                headers=headers(),
                json={
                    "expected_revision": ev["revision"],
                    "decision": "ACCEPTED",
                    "confirmed_fields": _confirmed_fields_for(ev),
                    "review_note": "Conferido.",
                },
            )
            assert rev.status_code == 200

        # Confirm 2/3 distinct guardians
        for profile in ("guardian_a1", "guardian_a2"):
            with TestClient(client.app) as guardian:
                assert guardian.post(f"{GUARDIAN}/session", headers=DEMO, json={"profile": profile}).status_code == 201
                g_case = guardian.get(f"{GUARDIAN}/cases/{case_id}").json()
                conf = guardian.post(
                    f"{GUARDIAN}/cases/{case_id}/confirmations",
                    headers=headers(),
                    json={
                        "expected_plan_version": g_case["plan_version"],
                        "expected_snapshot_digest": g_case["snapshot_digest"],
                        "note": "Confirmado",
                    },
                )
                assert conf.status_code == 200

        # Open challenge window then advance clock past 60s so case becomes AUTHORIZED
        assert clara.post(f"{ANALYST}/cases/{case_id}/evaluate", headers=DEMO).status_code == 200
        t1 = t0 + timedelta(seconds=65)
        monkeypatch.setattr(decisions, "now", lambda: t1)
        monkeypatch.setattr(settlement, "now", lambda: t1)
        monkeypatch.setattr(succession, "now", lambda: t1)

        eval_auth = clara.post(f"{ANALYST}/cases/{case_id}/evaluate", headers=DEMO)
        assert eval_auth.status_code == 200
        assert eval_auth.json()["decision"]["execution_allowed"] is True

        # Capture reviewed settlement quote before the race
        ov = pedro.get(SETTLEMENT).json()
        red_quote = next(q for q in ov["quotes"] if q["kind"] == "REDEMPTION")

        # Race: holder revocation + analyst contestation + beneficiary settlement concurrently!
        url = os.environ["TEST_DATABASE_URL"]
        holder_cookies = dict(client.cookies)
        clara_cookies = dict(clara.cookies)
        pedro_cookies = dict(pedro.cookies)

        def run_holder_revoke() -> int:
            with TestClient(create_app(database_url=url, demo_mode=True), cookies=holder_cookies) as c:
                resp = c.post(
                    f"{EVENT}/revoke",
                    headers=DEMO,
                    json={"reason": "Titular revogou instrução antes da liquidação."},
                )
                return resp.status_code

        def run_contestation() -> int:
            with TestClient(create_app(database_url=url, demo_mode=True), cookies=clara_cookies) as c:
                resp = c.post(
                    f"{ANALYST}/cases/{case_id}/contestations",
                    headers=DEMO,
                    json={
                        "reason_code": "BENEFICIARY_DISPUTE",
                        "description": "Contestação concorrente aberta durante validação.",
                    },
                )
                return resp.status_code

        def run_settlement() -> int:
            with TestClient(create_app(database_url=url, demo_mode=True), cookies=pedro_cookies) as c:
                resp = c.post(
                    SETTLEMENT,
                    headers=headers(),
                    json={
                        "kind": "REDEMPTION",
                        "destination_label": "Conta Pedro BR",
                        "quote_digest": red_quote["quote_digest"],
                        "quote_expires_at": red_quote["quote_expires_at"],
                    },
                )
                return resp.status_code

        with ThreadPoolExecutor(max_workers=3) as pool:
            f_rev = pool.submit(run_holder_revoke)
            f_con = pool.submit(run_contestation)
            f_set = pool.submit(run_settlement)
            rev_status, con_status, set_status = f_rev.result(), f_con.result(), f_set.result()

        # Invariant: either settlement won BEFORE revocation/contestation (200/201 and revocation blocked 409)
        # OR revocation/contestation won BEFORE settlement (settlement blocked 409). Never both!
        if set_status in (200, 201):
            assert rev_status == 409
        else:
            assert set_status == 409
            assert 200 in (rev_status, con_status) or 201 in (rev_status, con_status)

        # Regardless of race winner, a second settlement with a new key MUST always be blocked (409).
        second_settle = pedro.post(
            SETTLEMENT,
            headers=headers(),
            json={
                "kind": "REDEMPTION",
                "destination_label": "Conta Pedro BR",
                "quote_digest": red_quote["quote_digest"],
                "quote_expires_at": red_quote["quote_expires_at"],
            },
        )
        assert second_settle.status_code == 409


def test_fast_forward_window_and_portability_credits_market09_and_dynamic_minor_heir(
    client: TestClient,
) -> None:
    """Verify audited fast-forward window, Portability->Market09 credit, open pricing, and minor vault heir."""
    plan = start(client)

    # 1. Dynamic minor heir in /cofre triggers MINOR_PROTECTION_REQUIRED and Solidity revert until approved
    add_heir = client.post(
        "/api/v1/vault/heirs",
        headers=DEMO,
        json={
            "name": "Lucas Almeida (Menor)",
            "relationship": "Filho menor · Herdeiro necessário",
            "is_necessary_heir": True,
            "is_minor": True,
        },
    )
    assert add_heir.status_code == 201
    vault_data = add_heir.json()
    assert vault_data["legitima"]["has_minor_heir"] is True
    assert vault_data["legitima"]["estimated_itcmd_cents"] > 0
    assert any(a["code"] == "MINOR_PROTECTION_REQUIRED" for a in vault_data["legitima"]["alerts"])

    sim_reverted = client.post(
        "/api/v1/vault/simulate-contract",
        headers=DEMO,
        json={
            "evidence_sealed": True,
            "guardian_approvals": 2,
            "disputed": False,
            "enforce_legitima": True,
            "minor_representative_approved": False,
        },
    )
    assert sim_reverted.status_code == 200
    assert sim_reverted.json()["status"] == "REVERTED"
    assert sim_reverted.json()["revert_reason"] == "MINOR_REPRESENTATIVE_REQUIRED"

    sim_confirmed = client.post(
        "/api/v1/vault/simulate-contract",
        headers=DEMO,
        json={
            "evidence_sealed": True,
            "guardian_approvals": 2,
            "disputed": False,
            "enforce_legitima": True,
            "minor_representative_approved": True,
        },
    )
    assert sim_confirmed.status_code == 200
    assert sim_confirmed.json()["status"] == "CONFIRMED"

    # 2. Fast-forward challenge window (audited) -> Portability credits DEMO-CC units in Market 09
    report = client.post(
        EVENT,
        headers=headers(),
        json={"expected_plan_id": plan["plan_id"], "expected_revision": plan["revision"]},
    )
    assert report.status_code == 201
    case_id = report.json()["case_id"]
    inv_token = report.json()["invitation_token"]

    with TestClient(client.app) as pedro, TestClient(client.app) as clara:
        assert pedro.post(REDEEM, headers=DEMO, json={"token": inv_token}).status_code == 200
        assert clara.post(f"{ANALYST}/session", headers=DEMO, json={"profile": "analyst_clara"}).status_code == 201

        detail = clara.get(f"{ANALYST}/cases/{case_id}").json()
        for ev in detail["evidences"]:
            assert (
                clara.post(
                    f"{ANALYST}/evidences/{ev['id']}/review",
                    headers=headers(),
                    json={
                        "expected_revision": ev["revision"],
                        "decision": "ACCEPTED",
                        "confirmed_fields": _confirmed_fields_for(ev),
                        "review_note": "Conferido.",
                    },
                ).status_code
                == 200
            )

        for profile in ("guardian_a1", "guardian_a2"):
            with TestClient(client.app) as guardian:
                assert guardian.post(f"{GUARDIAN}/session", headers=DEMO, json={"profile": profile}).status_code == 201
                g_case = guardian.get(f"{GUARDIAN}/cases/{case_id}").json()
                assert (
                    guardian.post(
                        f"{GUARDIAN}/cases/{case_id}/confirmations",
                        headers=headers(),
                        json={
                            "expected_plan_version": g_case["plan_version"],
                            "expected_snapshot_digest": g_case["snapshot_digest"],
                            "note": "Confirmado",
                        },
                    ).status_code
                    == 200
                )

        # Open challenge window (60s remaining)
        eval_win = clara.post(f"{ANALYST}/cases/{case_id}/evaluate", headers=DEMO)
        assert eval_win.status_code == 200
        assert eval_win.json()["case_status"] == "CHALLENGE_WINDOW"

        # Audited fast-forward immediately transitions to AUTHORIZED
        ff = clara.post(f"{ANALYST}/cases/{case_id}/fast-forward-window", headers=DEMO)
        assert ff.status_code == 200
        ff_body = ff.json()
        assert ff_body["case_status"] == "AUTHORIZED"
        assert ff_body["decision"]["execution_allowed"] is True
        assert any(a["action"] == "DEMO_WINDOW_FAST_FORWARD" for a in ff_body["audit_events"])

        # Settle via PORTABILITY and verify DEMO-CC units credited on Market 09 + open pricing table
        ov = pedro.get(SETTLEMENT).json()
        port_quote = next(q for q in ov["quotes"] if q["kind"] == "PORTABILITY")
        settle_resp = pedro.post(
            SETTLEMENT,
            headers=headers(),
            json={
                "kind": "PORTABILITY",
                "destination_label": "Custódia Elegível Pedro · Mercado 09",
                "quote_digest": port_quote["quote_digest"],
                "quote_expires_at": port_quote["quote_expires_at"],
            },
        )
        assert settle_resp.status_code == 200
        receipt = settle_resp.json()
        assert receipt["fx_market_wallet"] == PEDRO_WALLET
        assert receipt["fx_market_credited_cc_units"] == port_quote["units"]

        mkt = client.get("/api/v1/demo/market09/overview").json()
        pedro_wallet = next(w for w in mkt["wallets"] if w["wallet_address"] == PEDRO_WALLET)
        assert pedro_wallet["demo_cc_units_balance"] >= port_quote["units"]
        assert mkt["economic_comparison"] is not None
        assert len(mkt["economic_comparison"]["scenarios"]) == 3


def test_session_reset_invite_reissue_and_guardian_divergence_suspends_case(
    client: TestClient,
) -> None:
    """Verify isolated demo reset, one-time invite rotation, and guardian divergence -> DISPUTED."""
    plan1 = start(client)
    reset_resp = client.post(f"{BASE}/demo/session/reset", headers=DEMO)
    assert reset_resp.status_code == 201
    plan2 = reset_resp.json()
    assert plan2["plan_id"] != plan1["plan_id"]

    # Report event on fresh session -> get initial invite token
    reported = client.post(
        EVENT,
        headers=headers(),
        json={"expected_plan_id": plan2["plan_id"], "expected_revision": plan2["revision"]},
    )
    assert reported.status_code == 201
    case_id = reported.json()["case_id"]
    old_token = reported.json()["invitation_token"]

    # Reissue invitation -> revokes old token, mints fresh working token
    reissued = client.post(f"{EVENT}/reissue-invitation", headers=DEMO)
    assert reissued.status_code == 200
    new_token = reissued.json()["invitation_token"]
    assert new_token and new_token != old_token

    with TestClient(client.app) as pedro:
        assert pedro.post(REDEEM, headers=DEMO, json={"token": old_token}).status_code == 404
        assert pedro.post(REDEEM, headers=DEMO, json={"token": new_token}).status_code == 200

    # Unassigned outsider guardian cannot report divergence (403)
    with TestClient(client.app) as outsider:
        assert (
            outsider.post(
                f"{GUARDIAN}/session", headers=DEMO, json={"profile": "guardian_outsider"}
            ).status_code
            == 201
        )
        denied = outsider.post(
            f"{GUARDIAN}/cases/{case_id}/contestations",
            headers=DEMO,
            json={
                "reason_code": "HOLDER_ALIVE_SUSPECTED",
                "description": "Tentativa externa não autorizada.",
            },
        )
        assert denied.status_code == 403
        assert denied.json()["code"] == "GUARDIAN_NOT_ASSIGNED"

    # Active guardian A1 reports divergence -> immediately suspends case to DISPUTED
    with TestClient(client.app) as g1:
        assert (
            g1.post(f"{GUARDIAN}/session", headers=DEMO, json={"profile": "guardian_a1"}).status_code
            == 201
        )
        div = g1.post(
            f"{GUARDIAN}/cases/{case_id}/contestations",
            headers=DEMO,
            json={
                "reason_code": "HOLDER_ALIVE_SUSPECTED",
                "description": "Falei com o titular ontem; suspender imediatamente.",
            },
        )
        assert div.status_code == 201
        assert div.json()["case_status"] == "DISPUTED"
