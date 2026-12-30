"""Runs the whole application against a real PostgreSQL.

Set TEST_POSTGRES_URL to an empty throwaway database; its tables are dropped.
"""

import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import make_url

from src.config.settings import Settings
from src.infrastructure.database.postgres.connector import create_postgres_engine
from src.infrastructure.fastapi.main import create_app
from src.interface.repositories.postgres.models import Base

DATABASE_URL = os.getenv("TEST_POSTGRES_URL")
pytestmark = pytest.mark.skipif(not DATABASE_URL, reason="TEST_POSTGRES_URL is not set")

USER = {
    "email": "ada@example.com",
    "password": "s3cret",
    "first_name": "Ada",
    "last_name": "Lovelace",
}


@pytest.fixture
def client():
    url = make_url(DATABASE_URL).set(drivername="postgresql+psycopg")
    engine = create_postgres_engine(url)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    engine.dispose()
    settings = Settings(
        _env_file=None,
        name="TEST APP",
        version="9.9.9",
        secret_key="integration-test-secret-key-long-enough",
        postgres_db_name=url.database,
        postgres_db_user=url.username,
        postgres_db_password=url.password or "",
        postgres_db_host=url.host,
        postgres_db_port=url.port or 5432,
    )
    with TestClient(create_app(settings)) as client:
        yield client


def login(client) -> dict:
    client.post("/api/v1/users/register", json=USER)
    response = client.post("/api/v1/users/login", json=USER)
    assert response.status_code == 200
    return response.json()["token"]


def auth(token: dict) -> dict:
    return {"Authorization": f"Bearer {token['access']}"}


def test_monitor(client) -> None:
    assert client.get("/api/v1/").json() == {"name": "TEST APP", "version": "9.9.9"}


def test_register(client) -> None:
    response = client.post("/api/v1/users/register", json=USER)
    assert response.status_code == 201
    assert set(response.json()) == {
        "id", "email", "first_name", "last_name", "created_at", "updated_at",
    }  # fmt: skip
    duplicate = client.post("/api/v1/users/register", json=USER)
    assert duplicate.status_code == 409
    assert duplicate.json() == {"trace_id": "users-001", "message": "email has been used"}


def test_session_lifecycle(client) -> None:
    token = login(client)
    for method in ("GET", "POST"):
        profile = client.request(method, "/api/v1/users/profile", headers=auth(token))
        assert profile.json()["email"] == USER["email"]

    refreshed = client.post(
        "/api/v1/users/refresh-token", json={"refresh_token": token["refresh"]}
    ).json()["token"]
    assert client.get("/api/v1/users/profile", headers=auth(token)).status_code == 401
    assert client.get("/api/v1/users/profile", headers=auth(refreshed)).status_code == 200

    body = {"refresh_token": refreshed["refresh"]}
    assert client.post("/api/v1/users/logout", json=body).status_code == 200
    assert client.get("/api/v1/users/profile", headers=auth(refreshed)).status_code == 401
    assert client.post("/api/v1/users/logout", json=body).json()["trace_id"] == "users-004"


def test_errors_share_one_shape(client) -> None:
    cases = [
        (client.post("/api/v1/users/login", json=USER), 400, "users-002"),
        (client.post("/api/v1/users/login", json={}), 400, "middlware-003"),
        (client.get("/api/v1/users/profile"), 401, "middlware-002"),
        (client.get("/api/v1/data/users"), 401, "middlware-002"),
        (client.get("/nope"), 404, "middlware-001"),
        (client.get("/api/v1/users/login"), 404, "middlware-001"),
    ]
    for response, status, trace_id in cases:
        assert response.status_code == status
        assert set(response.json()) == {"trace_id", "message"}
        assert response.json()["trace_id"] == trace_id


def test_data_list_paginates(client) -> None:
    headers = auth(login(client))
    for number in range(4):
        client.post("/api/v1/users/register", json={**USER, "email": f"u{number}@example.com"})
    result = client.get("/api/v1/data/users?_page=2&_pageSize=2", headers=headers).json()
    assert [row["email"] for row in result["data"]] == ["u1@example.com", "u2@example.com"]
    assert (result["total_data"], result["total_page"], result["page"]) == (5, 3, 2)
    beyond = client.get(f"/api/v1/data/users?_page={10**30}", headers=headers)
    assert beyond.status_code == 200 and beyond.json()["data"] == []


def test_data_never_exposes_secrets(client) -> None:
    headers = auth(login(client))
    for slug, secrets in {"users": {"password"}, "user-tokens": {"access", "refresh"}}.items():
        listed = client.get(f"/api/v1/data/{slug}", headers=headers).json()
        one = client.get(f"/api/v1/data/{slug}/1", headers=headers).json()
        described = client.get(f"/api/v1/data/{slug}/describe", headers=headers).json()
        assert listed["data"] and not secrets & set(listed["data"][0])
        assert not secrets & set(one["data"])
        assert not secrets & {field["name"] for field in described["fields"]}


def test_data_not_found(client) -> None:
    headers = auth(login(client))
    for path in ("nope", "nope/1", "nope/describe", "users/999", "users/abc", "users/9999999999"):
        assert client.get(f"/api/v1/data/{path}", headers=headers).status_code == 404
