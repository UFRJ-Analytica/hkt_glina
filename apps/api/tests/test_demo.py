import os
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from http.cookies import SimpleCookie
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.db import DemoSession, connect
from app.main import COOKIE, create_app
from app.plans import digest

DEMO = {"X-Continuum-Demo": "1"}
BASE = "/api/v1"


def test_disabled_demo_is_not_exposed() -> None:
    with TestClient(create_app(demo_mode=False)) as client:
        assert client.post(f"{BASE}/demo/session", headers=DEMO).status_code == 404


@pytest.fixture
def client():
    database_url = os.environ.get("TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("TEST_DATABASE_URL requires migrated and seeded test PostgreSQL")
    with TestClient(create_app(database_url=database_url, demo_mode=True)) as client:
        yield client


def start(client: TestClient) -> dict:
    result = client.post(f"{BASE}/demo/session", headers=DEMO)
    assert result.status_code == 201, result.text
    assert "HttpOnly" in result.headers["set-cookie"]
    return result.json()


def headers() -> dict[str, str]:
    return {**DEMO, "Idempotency-Key": str(uuid4())}


def command(state: dict, shares: tuple[int, int] = (7000, 3000)) -> dict:
    return {
        "expected_plan_id": state["plan_id"],
        "expected_revision": state["revision"],
        "allocations": [
            {"beneficiary_id": beneficiary["id"], "bps": bps}
            for beneficiary, bps in zip(state["beneficiaries"], shares, strict=True)
        ],
    }


def activate(client: TestClient, body: dict, request_headers: dict[str, str]):
    return client.post(f"{BASE}/plans/demo/activate", json=body, headers=request_headers)


def test_load_seed_and_activate_with_replay(client: TestClient) -> None:
    read = f"{BASE}/plans/demo"
    assert client.get(read).status_code == 401
    before = start(client)
    assert before["holder_name"] == "Augusto Almeida"
    assert before["position"]["units"] == 1000
    assert [v["number"] for v in before["versions"]] == [2, 1]
    assert client.get(read).json() == before
    body, key = command(before), headers()
    result = activate(client, body, key)
    assert result.status_code == 200, result.text
    after = result.json()
    assert after["plan_id"] == before["plan_id"]
    assert after["revision"] == before["revision"] + 1
    assert after["versions"][0] == {
        "number": 3,
        "status": "ACTIVE",
        "allocations": body["allocations"],
    }
    assert after["versions"][1:] == [{**v, "status": "SUPERSEDED"} for v in before["versions"]]
    assert activate(client, body, key).json() == after
    conflict = activate(client, command(after), key)
    assert conflict.status_code == 409
    assert conflict.json()["code"] == "IDEMPOTENCY_CONFLICT"
    stale = activate(client, body, headers())
    assert stale.status_code == 409
    assert stale.json()["code"] == "STALE_REVISION"
    assert client.get(read).json() == after
    assert start(client) == after


@pytest.mark.parametrize(
    "defect", ["sum", "above", "duplicate", "unknown", "omitted", "string", "bool"]
)
def test_reject_invalid_shares_without_modifying_plan(client: TestClient, defect: str) -> None:
    before = start(client)
    body = command(before)
    first, second = body["allocations"]
    match defect:
        case "sum":
            first["bps"] -= 1
        case "above":
            first["bps"] += 1
        case "duplicate":
            first["beneficiary_id"] = second["beneficiary_id"]
        case "unknown":
            first["beneficiary_id"] = "unknown"
        case "omitted":
            body["allocations"] = [{**first, "bps": 10000}]
        case "string":
            first["bps"] = "7000"
        case "bool":
            first["bps"] = True
    result = activate(client, body, headers())
    assert result.status_code == 422, result.text
    if defect == "omitted":
        assert result.json()["code"] == "INCOMPLETE_ALLOCATIONS"
    assert set(result.json()) == {"code", "message", "details", "correlation_id"}
    assert client.get(f"{BASE}/plans/demo").json() == before


def test_demo_mutations_require_header_and_session(client: TestClient) -> None:
    assert client.post(f"{BASE}/demo/session").status_code == 403
    before = start(client)
    assert activate(client, command(before), {}).status_code == 403
    client.cookies.clear()
    assert activate(client, command(before), headers()).status_code == 401


def test_reviewed_plan_must_match_session_even_at_same_revision(client: TestClient) -> None:
    reviewed = start(client)
    client.cookies.clear()
    current = start(client)
    assert reviewed["revision"] == current["revision"]
    assert reviewed["plan_id"] != current["plan_id"]

    body, key = command(reviewed), headers()

    def assert_stale_plan() -> None:
        response = activate(client, body, key)
        assert response.status_code == 409, response.text
        assert response.json()["code"] == "STALE_PLAN"

    assert_stale_plan()
    assert client.get(f"{BASE}/plans/demo").json() == current
    accepted = activate(client, command(current), key)
    assert accepted.status_code == 200, accepted.text
    assert_stale_plan()  # The same key now has a receipt in the current plan.
    assert client.get(f"{BASE}/plans/demo").json() == accepted.json()


@pytest.mark.parametrize("remaining_seconds", [600, -1])
def test_reopening_session_respects_expiration(client: TestClient, remaining_seconds: int) -> None:
    before = start(client)
    token = client.cookies.get(COOKIE)
    assert token is not None
    expiry = datetime.now(UTC) + timedelta(seconds=remaining_seconds)
    engine = connect(os.environ["TEST_DATABASE_URL"])
    try:
        with Session(engine) as db, db.begin():
            db.execute(
                update(DemoSession)
                .where(DemoSession.token_digest == digest(token))
                .values(expires_at=expiry)
            )
        reused = client.post(f"{BASE}/demo/session", headers=DEMO)
        assert reused.status_code == 201, reused.text
        cookie = SimpleCookie(reused.headers["set-cookie"])[COOKIE]
        if remaining_seconds > 0:
            assert reused.json() == before
            assert cookie.value == token
            assert 0 < int(cookie["max-age"]) <= remaining_seconds
            with Session(engine) as db:
                assert (
                    db.scalar(
                        select(DemoSession.expires_at).where(
                            DemoSession.token_digest == digest(token)
                        )
                    )
                    == expiry
                )
        else:
            assert reused.json()["plan_id"] != before["plan_id"]
            assert cookie.value != token
    finally:
        engine.dispose()


@pytest.mark.parametrize("same_key", [False, True])
def test_concurrent_activation_applies_only_once(client: TestClient, same_key: bool) -> None:
    before = start(client)
    first, second = headers(), headers()
    requests = [first, first if same_key else second]
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda header: activate(client, command(before), header), requests))
    assert sorted(r.status_code for r in results) == ([200, 200] if same_key else [200, 409])
    after = client.get(f"{BASE}/plans/demo").json()
    assert after["revision"] == before["revision"] + 1
    assert len(after["versions"]) == 3
    if same_key:
        assert results[0].json() == results[1].json() == after
