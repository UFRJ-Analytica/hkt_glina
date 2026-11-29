import os

import pytest
from fastapi.testclient import TestClient

from app.db import connect
from app.demo_seed import ensure_demo_showcase_seeded
from app.main import create_app


def test_healthz_endpoint_returns_ok() -> None:
    with TestClient(create_app(demo_mode=False)) as client:
        response = client.get("/healthz")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}
        assert response.headers["Cache-Control"] == "no-store"


def test_demo_showcase_seed_is_idempotent_in_postgres() -> None:
    database_url = os.environ.get("TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("TEST_DATABASE_URL requires migrated and seeded test PostgreSQL")
    engine = connect(database_url)
    try:
        ensure_demo_showcase_seeded(engine)
        second = ensure_demo_showcase_seeded(engine)
        assert second == {"family_a": False, "family_b": False}
    finally:
        engine.dispose()
