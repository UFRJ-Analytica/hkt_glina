import os
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from test_demo import BASE, DEMO, activate, command, headers, start

from app.main import create_app

EVENT = f"{BASE}/demo/succession-event"
REDEEM = f"{BASE}/demo/invitations/redeem"
BENEFICIARY = f"{BASE}/demo/beneficiary"


@pytest.fixture
def client() -> Iterator[TestClient]:
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL requires migrated and seeded test PostgreSQL")
    with TestClient(create_app(database_url=url, demo_mode=True)) as browser:
        yield browser


def test_private_invitation_opens_a_single_versioned_case(client: TestClient) -> None:
    assert client.get(EVENT).status_code == 401
    plan = start(client)
    activation_command, activation_key = command(plan), headers()
    activated = activate(client, activation_command, activation_key)
    assert activated.status_code == 200
    assert activate(client, activation_command, activation_key).json() == activated.json()
    plan = activated.json()
    assert client.get(EVENT).status_code == 404
    event = {"expected_plan_id": plan["plan_id"], "expected_revision": plan["revision"]}
    key = headers()
    assert client.post(EVENT, json=event).status_code == 403
    assert (
        client.post(EVENT, headers=key, json={**event, "expected_revision": 1}).status_code == 409
    )
    created = client.post(EVENT, headers=key, json=event)
    assert created.status_code == 201, created.text
    view = created.json()
    token = view.pop("invitation_token")
    assert len(token) == 43
    assert view == {
        "case_id": view["case_id"],
        "plan_version": 3,
        "status": "REPORTED",
        "invitation_status": "PENDING",
    }
    assert created.headers["Cache-Control"] == "no-store"
    assert client.get(EVENT).json() == view
    replay = client.post(EVENT, headers=key, json=event)
    assert replay.status_code == 201
    assert replay.json() == {**view, "invitation_token": None}
    assert client.post(EVENT, headers=headers(), json=event).status_code == 409
    assert activate(client, command(plan), headers()).json()["code"] == "PLAN_FROZEN"
    assert client.get(BENEFICIARY).status_code == 401

    with TestClient(client.app) as pedro:
        assert pedro.get(BENEFICIARY).status_code == 401
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(
                pool.map(
                    lambda _: pedro.post(REDEEM, headers=DEMO, json={"token": token}), range(2)
                )
            )
        assert sorted(response.status_code for response in results) == [200, 404]
        accepted = next(response for response in results if response.status_code == 200)
        assert accepted.json() == {"status": "IDENTITY_PENDING"}
        assert "httponly" in accepted.headers["set-cookie"].lower()
        assert "samesite=strict" in accepted.headers["set-cookie"].lower()
        assert pedro.get(BENEFICIARY).json() == accepted.json()
        assert pedro.get(f"{BASE}/plans/demo").status_code == 401
        assert pedro.get(EVENT).status_code == 401
        reused = pedro.post(REDEEM, headers=DEMO, json={"token": token})
        unknown = pedro.post(REDEEM, headers=DEMO, json={"token": "x" * 43})
        assert reused.status_code == unknown.status_code == 404
        assert reused.json()["code"] == unknown.json()["code"] == "INVITATION_UNAVAILABLE"
    assert client.get(EVENT).json() == {**view, "invitation_status": "REDEEMED"}

    analyst = f"{BASE}/demo/analyst"
    assert client.post(f"{analyst}/session", headers=DEMO, json={}).status_code == 201
    audit_response = client.get(f"{analyst}/cases/{view['case_id']}")
    assert audit_response.status_code == 200
    trail = list(reversed(audit_response.json()["audit_events"]))
    assert [(item["action"], item["actor_role"], item["policy_version"]) for item in trail] == [
        ("PLAN_VERSION_ACTIVATED", "HOLDER", "NOT_APPLICABLE"),
        ("SUCCESSION_EVENT_REPORTED", "HOLDER", "A-SUCCESSION@1.0.0"),
        ("INVITATION_REDEEMED", "BENEFICIARY", "A-SUCCESSION@1.0.0"),
    ]
    assert (trail[0]["previous_state"], trail[0]["new_state"]) == (
        "PLAN_VERSION_2_ACTIVE", "PLAN_VERSION_3_ACTIVE"
    )
    assert token not in str(trail)


def test_succession_routes_absent_outside_demo() -> None:
    with TestClient(create_app()) as browser:
        assert browser.get(EVENT).status_code == 404
        assert browser.post(EVENT, headers=DEMO).status_code == 404
        assert browser.post(REDEEM, headers=DEMO).status_code == 404
        assert browser.get(BENEFICIARY).status_code == 404


def test_expired_invitation_stays_unavailable(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app import succession

    issued_at = datetime.now(UTC)
    monkeypatch.setattr(succession, "now", lambda: issued_at)
    plan = start(client)
    created = client.post(
        EVENT,
        headers=headers(),
        json={
            "expected_plan_id": plan["plan_id"],
            "expected_revision": plan["revision"],
        },
    )
    assert created.status_code == 201
    later = issued_at + timedelta(minutes=15)
    monkeypatch.setattr(succession, "now", lambda: later)
    assert client.get(EVENT).json()["invitation_status"] == "EXPIRED"
    denied = client.post(REDEEM, headers=DEMO, json={"token": created.json()["invitation_token"]})
    assert denied.status_code == 404
    assert denied.json()["code"] == "INVITATION_UNAVAILABLE"
    assert "set-cookie" not in denied.headers
