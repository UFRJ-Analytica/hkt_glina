import os
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from test_demo import BASE, DEMO, headers, start
from test_evidence import ANALYST
from test_succession import EVENT

from app.guardians import (
    QuorumSnapshotInput,
    compute_guardian_snapshot_digest,
    evaluate_guardian_quorum,
)
from app.main import create_app

GUARDIAN = f"{BASE}/demo/guardian"


def test_snapshot_digest_changes_on_plan_version_or_guardian_set_change() -> None:
    case_id = uuid4()
    base = compute_guardian_snapshot_digest(
        case_id=case_id,
        plan_version=2,
        guardian_revision=1,
        active_person_ids=["person:a2", "person:a1", "person:a3"],
    )
    reordered = compute_guardian_snapshot_digest(
        case_id=case_id,
        plan_version=2,
        guardian_revision=1,
        active_person_ids=["person:a1", "person:a3", "person:a2"],
    )
    assert base == reordered

    new_plan = compute_guardian_snapshot_digest(
        case_id=case_id,
        plan_version=3,
        guardian_revision=1,
        active_person_ids=["person:a1", "person:a2", "person:a3"],
    )
    replaced = compute_guardian_snapshot_digest(
        case_id=case_id,
        plan_version=2,
        guardian_revision=2,
        active_person_ids=["person:a1", "person:a2", "person:a4"],
    )
    assert base != new_plan
    assert base != replaced


def test_quorum_ignores_duplicate_person_stale_snapshots_and_never_authorizes() -> None:
    active = {"person:a1", "person:a2", "person:a3"}
    current = "a" * 64
    stale = "b" * 64

    same_person_twice = evaluate_guardian_quorum(
        active_guardian_person_ids=active,
        confirmations=[
            QuorumSnapshotInput(person_id="person:a1", snapshot_digest=current, status="ACTIVE"),
            QuorumSnapshotInput(person_id="person:a1", snapshot_digest=current, status="ACTIVE"),
        ],
        current_snapshot_digest=current,
    )
    assert same_person_twice.active_confirmations_count == 1
    assert same_person_twice.quorum_reached is False
    assert same_person_twice.authorization_granted is False

    stale_and_superseded = evaluate_guardian_quorum(
        active_guardian_person_ids=active,
        confirmations=[
            QuorumSnapshotInput(person_id="person:a1", snapshot_digest=current, status="ACTIVE"),
            QuorumSnapshotInput(person_id="person:a2", snapshot_digest=stale, status="ACTIVE"),
            QuorumSnapshotInput(
                person_id="person:a3", snapshot_digest=current, status="SUPERSEDED"
            ),
            QuorumSnapshotInput(
                person_id="person:outsider", snapshot_digest=current, status="ACTIVE"
            ),
        ],
        current_snapshot_digest=current,
    )
    assert stale_and_superseded.active_confirmations_count == 1
    assert stale_and_superseded.quorum_reached is False

    reached = evaluate_guardian_quorum(
        active_guardian_person_ids=active,
        confirmations=[
            QuorumSnapshotInput(person_id="person:a1", snapshot_digest=current, status="ACTIVE"),
            QuorumSnapshotInput(person_id="person:a2", snapshot_digest=current, status="ACTIVE"),
        ],
        current_snapshot_digest=current,
    )
    assert reached.active_confirmations_count == 2
    assert reached.quorum_reached is True
    assert reached.authorization_granted is False


def test_guardian_routes_absent_outside_demo() -> None:
    with TestClient(create_app(demo_mode=False)) as browser:
        assert browser.post(f"{GUARDIAN}/session", headers=DEMO).status_code == 404
        assert browser.get(f"{GUARDIAN}/me").status_code == 404
        assert browser.get(f"{GUARDIAN}/cases").status_code == 404


@pytest.fixture
def client() -> Iterator[TestClient]:
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL requires migrated and seeded test PostgreSQL")
    with TestClient(create_app(database_url=url, demo_mode=True)) as browser:
        yield browser


def _open_case(client: TestClient) -> dict:
    plan = start(client)
    created = client.post(
        EVENT,
        headers=headers(),
        json={"expected_plan_id": plan["plan_id"], "expected_revision": plan["revision"]},
    )
    assert created.status_code == 201
    return created.json()


def test_guardian_distinct_quorum_concurrency_and_obsolete_invalidation(client: TestClient) -> None:
    case = _open_case(client)
    case_id = case["case_id"]

    # Cross-org guardian cannot view case.
    with TestClient(client.app) as other_org:
        assert (
            other_org.post(
                f"{GUARDIAN}/session", headers=DEMO, json={"profile": "guardian_other_org"}
            ).status_code
            == 201
        )
        assert other_org.get(f"{GUARDIAN}/cases/{case_id}").status_code == 404

    # Outsider cannot confirm.
    with TestClient(client.app) as outsider:
        assert (
            outsider.post(
                f"{GUARDIAN}/session", headers=DEMO, json={"profile": "guardian_outsider"}
            ).status_code
            == 201
        )
        detail = outsider.get(f"{GUARDIAN}/cases/{case_id}").json()
        assert detail["current_actor_assigned"] is False
        # Privacy check: zero patrimonial / beneficiary leakage.
        serialized = str(detail).lower()
        assert "marina" not in serialized
        assert "pedro" not in serialized
        assert "1000" not in serialized

        denied = outsider.post(
            f"{GUARDIAN}/cases/{case_id}/confirmations",
            headers=headers(),
            json={
                "expected_plan_version": detail["plan_version"],
                "expected_snapshot_digest": detail["snapshot_digest"],
            },
        )
        assert denied.status_code == 403
        assert denied.json()["code"] == "GUARDIAN_NOT_ASSIGNED"

    # Same person (A1 via two separate credentials/sessions) submits concurrently -> counts ONCE.
    with (
        TestClient(client.app) as a1_primary,
        TestClient(client.app) as a1_alt,
    ):
        assert (
            a1_primary.post(
                f"{GUARDIAN}/session", headers=DEMO, json={"profile": "guardian_a1"}
            ).status_code
            == 201
        )
        assert (
            a1_alt.post(
                f"{GUARDIAN}/session", headers=DEMO, json={"profile": "guardian_a1_alt"}
            ).status_code
            == 201
        )
        detail = a1_primary.get(f"{GUARDIAN}/cases/{case_id}").json()
        original_snapshot = detail["snapshot_digest"]

        # Stale snapshot and stale plan version rejected.
        stale = a1_primary.post(
            f"{GUARDIAN}/cases/{case_id}/confirmations",
            headers=headers(),
            json={
                "expected_plan_version": detail["plan_version"],
                "expected_snapshot_digest": "0" * 64,
            },
        )
        assert stale.status_code == 409
        assert stale.json()["code"] == "STALE_SNAPSHOT"

        stale_plan = a1_primary.post(
            f"{GUARDIAN}/cases/{case_id}/confirmations",
            headers=headers(),
            json={
                "expected_plan_version": 1,
                "expected_snapshot_digest": original_snapshot,
            },
        )
        assert stale_plan.status_code == 409
        assert stale_plan.json()["code"] == "STALE_PLAN_VERSION"

        payload = {
            "expected_plan_version": detail["plan_version"],
            "expected_snapshot_digest": original_snapshot,
            "note": "Confirmação simultânea pela mesma pessoa em 2 dispositivos.",
        }
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(
                pool.map(
                    lambda browser: browser.post(
                        f"{GUARDIAN}/cases/{case_id}/confirmations",
                        headers=headers(),
                        json=payload,
                    ),
                    [a1_primary, a1_alt],
                )
            )
        assert sorted(r.status_code for r in results) == [200, 409]
        after_a1 = a1_primary.get(f"{GUARDIAN}/cases/{case_id}").json()
        assert after_a1["active_confirmations_count"] == 1
        assert after_a1["quorum_reached"] is False
        assert after_a1["authorization_granted"] is False

        # Concurrent confirmations from A2 and A3 -> quorum reached ONCE without double transition!
        with (
            TestClient(client.app) as a2,
            TestClient(client.app) as a3,
        ):
            assert (
                a2.post(
                    f"{GUARDIAN}/session", headers=DEMO, json={"profile": "guardian_a2"}
                ).status_code
                == 201
            )
            assert (
                a3.post(
                    f"{GUARDIAN}/session", headers=DEMO, json={"profile": "guardian_a3"}
                ).status_code
                == 201
            )
            with ThreadPoolExecutor(max_workers=2) as pool:
                quorum_results = list(
                    pool.map(
                        lambda browser: browser.post(
                            f"{GUARDIAN}/cases/{case_id}/confirmations",
                            headers=headers(),
                            json=payload,
                        ),
                        [a2, a3],
                    )
                )
            assert [r.status_code for r in quorum_results] == [200, 200]
            after_quorum = a2.get(f"{GUARDIAN}/cases/{case_id}").json()
            assert after_quorum["active_confirmations_count"] == 3
            assert after_quorum["quorum_reached"] is True
            assert after_quorum["authorization_granted"] is False

        # Check analyst audit trail has EXACTLY ONE GUARDIAN_QUORUM_REACHED event, then replace A3.
        with TestClient(client.app) as clara:
            assert (
                clara.post(
                    f"{ANALYST}/session", headers=DEMO, json={"profile": "analyst_clara"}
                ).status_code
                == 201
            )
            analyst_case = clara.get(f"{ANALYST}/cases/{case_id}").json()
            quorum_events = [
                ev
                for ev in analyst_case["audit_events"]
                if ev["action"] == "GUARDIAN_QUORUM_REACHED"
            ]
            assert len(quorum_events) == 1

            replaced = clara.post(
                f"{ANALYST}/cases/{case_id}/guardians/replace",
                headers=DEMO,
                json={
                    "replace_person_id": "person:a3",
                    "replacement_person_id": "person:a4",
                    "replacement_display_name": "Renato Azevedo · Guardião substituto A4",
                    "reason": "Substituição simulada para testar invalidação de snapshot.",
                },
            )
            assert replaced.status_code == 200
            rotated = replaced.json()
            assert rotated["guardian_revision"] == 2
            assert rotated["snapshot_digest"] != original_snapshot
            assert rotated["active_confirmations_count"] == 0
            assert rotated["quorum_reached"] is False
            assert all(c["status"] == "SUPERSEDED" for c in rotated["confirmations"])

        # Confirmation with old snapshot is rejected and does NOT elevate quorum.
        obsolete = a1_primary.post(
            f"{GUARDIAN}/cases/{case_id}/confirmations",
            headers=headers(),
            json=payload,
        )
        assert obsolete.status_code == 409
        assert obsolete.json()["code"] == "STALE_SNAPSHOT"
