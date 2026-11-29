import os
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from test_demo import DEMO
from test_evidence import ANALYST

from app.main import create_app
from app.policies import (
    POLICY_A_V1,
    POLICY_B_V1,
    PolicyEvaluationFacts,
    evaluate_policy_decision,
    resolve_jurisdiction_policy,
)


def _base_facts(**overrides: object) -> PolicyEvaluationFacts:
    defaults: dict[str, object] = {
        "structure_jurisdiction": "A",
        "beneficiary_jurisdiction": "A",
        "evidences_accepted": 3,
        "evidences_required": 3,
        "distinct_guardians_confirmed": 2,
        "analyst_review_approved": False,
        "has_minor": False,
        "minor_representative_approved": False,
        "open_contestations": 0,
        "upheld_contestations": 0,
        "plan_revoked": False,
        "challenge_started_at": None,
        "challenge_until": None,
    }
    defaults.update(overrides)
    return PolicyEvaluationFacts(**defaults)  # type: ignore[arg-type]


def test_policy_a_advances_while_policy_b_stays_pending_with_same_facts() -> None:
    t0 = datetime(2026, 11, 29, 18, 0, tzinfo=UTC)

    # Same facts: 3/3 evidences accepted, 2/3 distinct guardians, no final analyst review.
    eval_a_start = evaluate_policy_decision(_base_facts(), t0)
    assert eval_a_start.policy == POLICY_A_V1
    assert eval_a_start.should_start_challenge_window is True
    assert eval_a_start.computed_challenge_until == t0 + timedelta(seconds=60)
    assert eval_a_start.outcome == "PENDING"
    assert eval_a_start.execution_allowed is False
    assert [r.code for r in eval_a_start.reasons] == ["CHALLENGE_WINDOW_OPEN"]

    # After 60 s challenge window closes, A is AUTHORIZED.
    eval_a_done = evaluate_policy_decision(
        _base_facts(
            challenge_started_at=t0,
            challenge_until=t0 + timedelta(seconds=60),
        ),
        t0 + timedelta(seconds=61),
    )
    assert eval_a_done.outcome == "AUTHORIZED"
    assert eval_a_done.execution_allowed is True
    assert eval_a_done.recommended_case_status == "AUTHORIZED"

    # Policy B (A->B) with the EXACT SAME 2/3 guardians stays PENDING because analyst review is required.
    eval_b = evaluate_policy_decision(
        _base_facts(structure_jurisdiction="A", beneficiary_jurisdiction="B"),
        t0,
    )
    assert eval_b.policy == POLICY_B_V1
    assert eval_b.outcome == "PENDING"
    assert eval_b.execution_allowed is False
    assert eval_b.should_start_challenge_window is False
    assert [r.code for r in eval_b.reasons] == ["ANALYST_APPROVAL_MISSING"]


def test_minor_unknown_jurisdiction_contestation_and_revocation_block_execution() -> None:
    t0 = datetime(2026, 11, 29, 18, 0, tzinfo=UTC)

    # T09: Minor without approved representative is BLOCKED.
    minor_blocked = evaluate_policy_decision(
        _base_facts(
            structure_jurisdiction="A",
            beneficiary_jurisdiction="B",
            has_minor=True,
            minor_representative_approved=False,
            analyst_review_approved=True,
        ),
        t0,
    )
    assert minor_blocked.outcome == "BLOCKED"
    assert minor_blocked.execution_allowed is False
    assert any(r.code == "MINOR_REPRESENTATIVE_MISSING" for r in minor_blocked.reasons)

    # T10: Unconfigured jurisdiction pair B->A is BLOCKED.
    assert resolve_jurisdiction_policy("B", "A") is None
    unknown = evaluate_policy_decision(
        _base_facts(structure_jurisdiction="B", beneficiary_jurisdiction="A"),
        t0,
    )
    assert unknown.outcome == "BLOCKED"
    assert unknown.execution_allowed is False
    assert any(r.code == "UNKNOWN_JURISDICTION_PAIR" for r in unknown.reasons)

    # T11: Active contestation blocks even if challenge window already elapsed!
    disputed = evaluate_policy_decision(
        _base_facts(
            challenge_started_at=t0 - timedelta(seconds=120),
            challenge_until=t0 - timedelta(seconds=60),
            open_contestations=1,
        ),
        t0,
    )
    assert disputed.outcome == "BLOCKED"
    assert disputed.execution_allowed is False
    assert disputed.recommended_case_status == "DISPUTED"
    assert any(r.code == "ACTIVE_DISPUTE" for r in disputed.reasons)

    # Revocation after event suspends pending execution.
    revoked = evaluate_policy_decision(
        _base_facts(
            challenge_started_at=t0 - timedelta(seconds=120),
            challenge_until=t0 - timedelta(seconds=60),
            plan_revoked=True,
        ),
        t0,
    )
    assert revoked.outcome == "BLOCKED"
    assert revoked.execution_allowed is False
    assert revoked.recommended_case_status == "SUSPENDED"
    assert any(r.code == "PLAN_REVOKED" for r in revoked.reasons)


def test_decision_routes_absent_outside_demo() -> None:
    with TestClient(create_app(demo_mode=False)) as browser:
        assert browser.get(f"{ANALYST}/policies").status_code == 404
        assert browser.post(f"{ANALYST}/scenarios/family-b", headers=DEMO).status_code == 404


@pytest.fixture
def client() -> Iterator[TestClient]:
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL requires migrated and seeded test PostgreSQL")
    with TestClient(create_app(database_url=url, demo_mode=True)) as browser:
        yield browser


def test_family_b_minor_review_contestation_segregation_and_revocation(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app import decisions

    t0 = datetime(2026, 11, 29, 19, 0, tzinfo=UTC)
    monkeypatch.setattr(decisions, "now", lambda: t0)

    assert (
        client.post(
            f"{ANALYST}/session", headers=DEMO, json={"profile": "analyst_clara"}
        ).status_code
        == 201
    )
    catalog = client.get(f"{ANALYST}/policies")
    assert catalog.status_code == 200
    assert {p["policy_id"] for p in catalog.json()["policies"]} == {
        "A-SUCCESSION",
        "B-SUCCESSION",
    }

    # Seed Family B: 2/3 guardians confirmed, evidences accepted, but blocked/pending by B rules.
    seeded = client.post(f"{ANALYST}/scenarios/family-b", headers=DEMO)
    assert seeded.status_code == 201, seeded.text
    gov = seeded.json()
    case_id = gov["case_id"]
    assert gov["family_code"] == "B"
    assert gov["distinct_guardians_confirmed"] == 2
    assert gov["decision"]["execution_allowed"] is False
    codes = {r["code"] for r in gov["decision"]["reasons"]}
    assert "ANALYST_APPROVAL_MISSING" in codes
    assert "MINOR_REPRESENTATIVE_MISSING" in codes

    # Direct receipt by minor must be rejected.
    direct_minor = client.post(
        f"{ANALYST}/cases/{case_id}/minor-representation",
        headers=DEMO,
        json={"representative_name": "Clara", "direct_receipt_requested": True},
    )
    assert direct_minor.status_code == 422
    assert direct_minor.json()["code"] == "DIRECT_MINOR_RECEIPT_PROHIBITED"

    # Approve legal representative for minor Clara, then approve analyst final review -> 120 s window starts.
    after_rep = client.post(
        f"{ANALYST}/cases/{case_id}/minor-representation",
        headers=DEMO,
        json={
            "representative_name": "Rafael Duarte (representante legal sintético)",
            "direct_receipt_requested": False,
        },
    )
    assert after_rep.status_code == 200
    assert after_rep.json()["decision"]["execution_allowed"] is False

    after_review = client.post(
        f"{ANALYST}/cases/{case_id}/final-review",
        headers=DEMO,
        json={"note": "Revisão institucional completa de B e proteção do menor verificada."},
    )
    assert after_review.status_code == 200
    body = after_review.json()
    assert body["case_status"] == "CHALLENGE_WINDOW"
    assert body["decision"]["challenge_remaining_seconds"] == 120
    assert body["decision"]["execution_allowed"] is False

    # Open contestation -> immediately DISPUTED and BLOCKED.
    disputed = client.post(
        f"{ANALYST}/cases/{case_id}/contestations",
        headers=DEMO,
        json={
            "reason_code": "MINOR_PROTECTION",
            "description": "Divergência sintética sobre poderes do representante.",
        },
    )
    assert disputed.status_code == 201
    contestation_id = disputed.json()["contestations"][0]["id"]
    assert disputed.json()["case_status"] == "DISPUTED"
    assert disputed.json()["decision"]["outcome"] == "BLOCKED"

    # Clara (who opened it) CANNOT resolve her own contestation -> 403.
    self_resolve = client.post(
        f"{ANALYST}/contestations/{contestation_id}/resolve",
        headers=DEMO,
        json={"resolution": "DISMISSED", "resolution_note": "Tentativa pela própria autora."},
    )
    assert self_resolve.status_code == 403
    assert self_resolve.json()["code"] == "SEGREGATION_OF_DUTIES_VIOLATION"

    # Distinct analyst Helena resolves (DISMISSED) -> fresh 120 s challenge window starts.
    with TestClient(client.app) as helena:
        assert (
            helena.post(
                f"{ANALYST}/session", headers=DEMO, json={"profile": "analyst_helena"}
            ).status_code
            == 201
        )
        resolved = helena.post(
            f"{ANALYST}/contestations/{contestation_id}/resolve",
            headers=DEMO,
            json={"resolution": "DISMISSED", "resolution_note": "Documentação complementar válida."},
        )
        assert resolved.status_code == 200
        assert resolved.json()["case_status"] == "CHALLENGE_WINDOW"

        # After 121 s window elapses -> AUTHORIZED!
        monkeypatch.setattr(decisions, "now", lambda: t0 + timedelta(seconds=121))
        authorized = helena.post(f"{ANALYST}/cases/{case_id}/evaluate", headers=DEMO)
        assert authorized.status_code == 200
        assert authorized.json()["decision"]["outcome"] == "AUTHORIZED"
        assert authorized.json()["decision"]["execution_allowed"] is True

        # Revocation blocks pending execution and writes audit event.
        revoked = helena.post(
            f"{ANALYST}/cases/{case_id}/revoke",
            headers=DEMO,
            json={"reason": "Pedido de revogação posterior ao evento exige suspensão."},
        )
        assert revoked.status_code == 200
        rev_body = revoked.json()
        assert rev_body["case_status"] == "SUSPENDED"
        assert rev_body["decision"]["outcome"] == "BLOCKED"
        assert rev_body["decision"]["execution_allowed"] is False
        assert any(ev["action"] == "PLAN_REVOKED_AFTER_EVENT" for ev in rev_body["audit_events"])
