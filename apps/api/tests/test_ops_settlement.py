import os
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from test_demo import BASE, DEMO, headers, start
from test_evidence import ANALYST, _confirmed_fields_for
from test_guardians import GUARDIAN
from test_succession import BENEFICIARY, EVENT, REDEEM

from app.main import create_app
from app.policies import POLICY_A_V1, POLICY_B_V1
from app.settlement import calculate_settlement_quotes

OPS = f"{BASE}/demo/ops"
SETTLEMENT = f"{BENEFICIARY}/settlement"


def test_settlement_quote_matches_spec_examples_before_and_after_lockup() -> None:
    # Spec §12 Example A: 600 units x 10 = 6,000; 2% = 120; net = 5,880.
    quotes_a_early = calculate_settlement_quotes(units=600, policy=POLICY_A_V1, holding_days=45)
    port_a, red_a = quotes_a_early
    assert port_a.kind == "PORTABILITY"
    assert port_a.penalty_bps == 0
    assert port_a.penalty_amount == 0
    assert port_a.units == 600

    assert red_a.kind == "REDEMPTION"
    assert red_a.gross_amount == 6000
    assert red_a.penalty_bps == 200
    assert red_a.penalty_amount == 120
    assert red_a.net_amount == 5880
    assert red_a.lockup_applies is True

    # Spec §12 Example B: 1,000 units x 10 = 10,000; 4% = 400; net = 9,600.
    _, red_b = calculate_settlement_quotes(units=1000, policy=POLICY_B_V1, holding_days=90)
    assert red_b.gross_amount == 10000
    assert red_b.penalty_bps == 400
    assert red_b.penalty_amount == 400
    assert red_b.net_amount == 9600

    # After lockup (>= 90 days in A, >= 180 days in B): penalty is 0.
    _, red_a_after = calculate_settlement_quotes(units=600, policy=POLICY_A_V1, holding_days=90)
    assert red_a_after.lockup_applies is False
    assert red_a_after.penalty_bps == 0
    assert red_a_after.penalty_amount == 0
    assert red_a_after.net_amount == 6000


def test_ops_and_settlement_routes_absent_outside_demo() -> None:
    with TestClient(create_app(demo_mode=False)) as browser:
        assert browser.post(f"{OPS}/session", headers=DEMO).status_code == 404
        assert browser.get(f"{OPS}/overview").status_code == 404
        assert browser.get(SETTLEMENT).status_code == 404
        assert browser.post(SETTLEMENT, headers=DEMO).status_code == 404


@pytest.fixture
def client() -> Iterator[TestClient]:
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL requires migrated and seeded test PostgreSQL")
    with TestClient(create_app(database_url=url, demo_mode=True)) as browser:
        yield browser


def test_ops_tracks_real_fallback_without_pii_and_settlement_executes_once(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app import decisions, settlement

    t0 = datetime(2026, 11, 29, 20, 0, tzinfo=UTC)
    monkeypatch.setattr(decisions, "now", lambda: t0)
    monkeypatch.setattr(settlement, "now", lambda: t0)

    # 1. Open Family A case and redeem Pedro's invitation.
    plan = start(client)
    reported = client.post(
        EVENT,
        headers=headers(),
        json={"expected_plan_id": plan["plan_id"], "expected_revision": plan["revision"]},
    ).json()
    case_id = reported["case_id"]

    with (
        TestClient(client.app) as pedro,
        TestClient(client.app) as clara,
        TestClient(client.app) as ops,
    ):
        assert pedro.post(REDEEM, headers=DEMO, json={"token": reported["invitation_token"]}).status_code == 200
        # Before verification, settlement preview is blocked (409).
        assert pedro.get(SETTLEMENT).status_code == 409

        # 2. Analyst Clara triggers real extraction fallback + accepts all 3 evidences.
        assert clara.post(f"{ANALYST}/session", headers=DEMO, json={"profile": "analyst_clara"}).status_code == 201
        detail = clara.get(f"{ANALYST}/cases/{case_id}").json()
        fallback = clara.post(
            f"{ANALYST}/evidences/{detail['evidences'][2]['id']}/extract",
            headers=DEMO,
            json={"simulate_failure": "PROVIDER_TIMEOUT"},
        ).json()
        corr_id = fallback["recent_telemetry"][0]["correlation_id"]

        for ev in detail["evidences"]:
            res = clara.post(
                f"{ANALYST}/evidences/{ev['id']}/review",
                headers=headers(),
                json={
                    "expected_revision": ev["revision"],
                    "decision": "ACCEPTED",
                    "confirmed_fields": _confirmed_fields_for(ev),
                    "review_note": "Conferido.",
                },
            )
            assert res.status_code == 200

        # 3. Ops console sees the real fallback + zero family PII or document content.
        assert ops.post(f"{OPS}/session", headers=DEMO).status_code == 201
        # Ops cookie must NOT grant access to analyst or holder routes.
        assert ops.get(f"{ANALYST}/cases").status_code == 401
        overview = ops.get(f"{OPS}/overview?organization_id=org_continuum_br").json()
        assert any(
            item["category"] == "TECHNICAL_FALLBACK" and item["correlation_id"] == corr_id
            for item in overview["exceptions"]
        )
        serialized_ops = str(overview).lower()
        assert "augusto" not in serialized_ops
        assert "marina" not in serialized_ops
        assert "northstar" not in serialized_ops

        correlated = ops.get(f"{OPS}/events/{corr_id}")
        assert correlated.status_code == 200
        assert correlated.json()["failure_type"] == "PROVIDER_TIMEOUT"

        # 4. Pedro sees preview (400 units), but settlement is blocked before guardians/window!
        preview = pedro.get(SETTLEMENT).json()
        assert preview["stage"] == "PREVIEW_NOT_AUTHORIZED"
        assert preview["execution_allowed"] is False
        assert preview["allocated_units"] == 400
        blocked = pedro.post(
            SETTLEMENT,
            headers=headers(),
            json={"kind": "REDEMPTION", "destination_label": "Conta destino sintética Pedro"},
        )
        assert blocked.status_code == 409
        assert blocked.json()["code"] == "CASE_NOT_AUTHORIZED"

        # 5. Two distinct guardians confirm -> evaluate starts 60 s window -> after 61 s authorized!
        for profile in ("guardian_a1", "guardian_a2"):
            with TestClient(client.app) as guardian:
                assert guardian.post(f"{GUARDIAN}/session", headers=DEMO, json={"profile": profile}).status_code == 201
                gcase = guardian.get(f"{GUARDIAN}/cases/{case_id}").json()
                assert guardian.post(
                    f"{GUARDIAN}/cases/{case_id}/confirmations",
                    headers=headers(),
                    json={
                        "expected_plan_version": gcase["plan_version"],
                        "expected_snapshot_digest": gcase["snapshot_digest"],
                    },
                ).status_code == 200

        started_window = clara.post(f"{ANALYST}/cases/{case_id}/evaluate", headers=DEMO).json()
        assert started_window["case_status"] == "CHALLENGE_WINDOW"
        # Still blocked while challenge window is open!
        assert pedro.post(
            SETTLEMENT,
            headers=headers(),
            json={"kind": "REDEMPTION", "destination_label": "Conta destino sintética Pedro"},
        ).status_code == 409

        # Advance past 60 s challenge window.
        after_window = t0 + timedelta(seconds=61)
        monkeypatch.setattr(decisions, "now", lambda: after_window)
        monkeypatch.setattr(settlement, "now", lambda: after_window)
        waiting = pedro.get(SETTLEMENT).json()
        assert waiting["execution_allowed"] is False
        assert waiting["decision_id"] is None
        assert waiting["blocking_reasons"][0]["code"] == "PERSISTED_AUTHORIZATION_REQUIRED"
        assert clara.post(f"{ANALYST}/cases/{case_id}/evaluate", headers=DEMO).json()["decision"]["execution_allowed"] is True

        # 6. Concurrent settlement attempts execute ONLY ONCE (T14); replay returns same receipt.
        key_a = headers()
        key_b = headers()
        ready = pedro.get(SETTLEMENT).json()
        assert ready["execution_allowed"] is True
        quote = next(item for item in ready["quotes"] if item["kind"] == "REDEMPTION")
        payload = {
            "kind": "REDEMPTION",
            "destination_label": "Conta destino sintética Pedro",
            "quote_digest": quote["quote_digest"],
            "quote_expires_at": quote["quote_expires_at"],
        }
        for changes in (
            {"kind": "PORTABILITY"},
            {"quote_digest": "0" * 64},
            {"quote_expires_at": (after_window + timedelta(minutes=10)).isoformat()},
            {"quote_digest": None, "quote_expires_at": None},
        ):
            mismatch = pedro.post(SETTLEMENT, headers=headers(), json=payload | changes)
            assert mismatch.status_code == 409
            assert mismatch.json()["code"] == "SETTLEMENT_QUOTE_MISMATCH"

        expires_at = datetime.fromisoformat(quote["quote_expires_at"])
        monkeypatch.setattr(settlement, "now", lambda: expires_at)
        expired = pedro.post(SETTLEMENT, headers=headers(), json=payload)
        assert expired.status_code == 409
        assert expired.json()["code"] == "SETTLEMENT_QUOTE_EXPIRED"
        before_reevaluation = pedro.get(SETTLEMENT).json()
        fresh = next(item for item in before_reevaluation["quotes"] if item["kind"] == "REDEMPTION")
        payload.update(quote_digest=fresh["quote_digest"], quote_expires_at=fresh["quote_expires_at"])
        monkeypatch.setattr(decisions, "now", lambda: expires_at)
        assert clara.post(f"{ANALYST}/cases/{case_id}/evaluate", headers=DEMO).status_code == 200
        stale = pedro.post(SETTLEMENT, headers=headers(), json=payload)
        assert stale.status_code == 409
        assert stale.json()["code"] == "SETTLEMENT_QUOTE_MISMATCH"
        updated = pedro.get(SETTLEMENT).json()
        assert updated["receipt"] is None
        assert updated["decision_id"] != ready["decision_id"]
        fresh = next(item for item in updated["quotes"] if item["kind"] == "REDEMPTION")
        payload.update(quote_digest=fresh["quote_digest"], quote_expires_at=fresh["quote_expires_at"])
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(
                pool.map(
                    lambda hdr: pedro.post(SETTLEMENT, headers=hdr, json=payload),
                    [key_a, key_b],
                )
            )
        assert sorted(r.status_code for r in results) == [200, 409]
        accepted = next(r for r in results if r.status_code == 200).json()
        assert accepted["decision_id"] == updated["decision_id"]
        assert accepted["quote_digest"] == payload["quote_digest"]
        assert accepted["settlement_mode"] == "SIMULATED_LEDGER"
        assert accepted["on_chain"] is False
        assert accepted["gross_amount"] == 4000
        assert accepted["penalty_bps"] == 200
        assert accepted["penalty_amount"] == 80
        assert accepted["net_amount"] == 3920
        # Balanced ledger conservation in DEMO-USD: -4000 + 3920 + 80 == 0.
        usd_entries = [e for e in accepted["ledger_entries"] if e["asset_code"] == "DEMO-USD"]
        assert sum(e["delta"] for e in usd_entries) == 0

        # Replay with the winning key returns identical receipt without double movement.
        winner_key = key_a if results[0].status_code == 200 else key_b
        monkeypatch.setattr(settlement, "now", lambda: datetime.fromisoformat(fresh["quote_expires_at"]))
        replay = pedro.post(SETTLEMENT, headers=winner_key, json=payload)
        assert replay.status_code == 200
        assert replay.json() == accepted
        assert pedro.get(SETTLEMENT).json()["receipt"] == accepted
