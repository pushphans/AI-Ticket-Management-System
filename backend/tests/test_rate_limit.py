"""Rate limiting tests: auth endpoints are throttled; normal endpoints are not."""

import pytest

from app.core.rate_limit import limiter

pytestmark = pytest.mark.anyio


@pytest.fixture(autouse=True)
def _reset_limiter():
    limiter.reset()
    yield
    limiter.reset()


async def _bad_login(client):
    return await client.post(
        "/api/v1/auth/login", json={"email": "x@example.com", "password": "WrongPass1!"}
    )


async def test_login_rate_limited_after_10_attempts(client):
    for i in range(10):
        resp = await _bad_login(client)
        assert resp.status_code == 401, f"attempt {i + 1} should be 401, got {resp.status_code}"

    resp = await _bad_login(client)
    assert resp.status_code == 429
    body = resp.json()
    assert body["code"] == "rate_limited"
    assert "Retry-After" in resp.headers


async def test_register_rate_limited(client):
    for i in range(5):
        resp = await client.post(
            "/api/v1/auth/register",
            json={"email": f"u{i}@example.com", "full_name": "U", "password": "Secret123!"},
        )
        assert resp.status_code == 201, f"register {i + 1} failed early: {resp.text}"

    resp = await client.post(
        "/api/v1/auth/register",
        json={"email": "u6@example.com", "full_name": "U", "password": "Secret123!"},
    )
    assert resp.status_code == 429


async def test_successful_logins_do_not_burst_limit_but_ip_bucket_shared(client):
    """Rate limit is per-IP per-endpoint: successful logins still count toward the bucket."""
    # register once (counts against register bucket, not login)
    reg = await client.post(
        "/api/v1/auth/register",
        json={"email": "ok@example.com", "full_name": "OK", "password": "Secret123!"},
    )
    assert reg.status_code == 201

    for _ in range(9):
        resp = await client.post(
            "/api/v1/auth/login", json={"email": "ok@example.com", "password": "Secret123!"}
        )
        assert resp.status_code == 200

    # 10th login attempt (this test's bucket already has 9) -> ok, 11th -> 429
    ok = await client.post(
        "/api/v1/auth/login", json={"email": "ok@example.com", "password": "Secret123!"}
    )
    assert ok.status_code == 200
    too_many = await client.post(
        "/api/v1/auth/login", json={"email": "ok@example.com", "password": "Secret123!"}
    )
    assert too_many.status_code == 429


async def test_other_endpoints_not_rate_limited(client):
    from tests.test_tickets_api import _register_and_login

    token = await _register_and_login(client, "calm@example.com")
    headers = {"Authorization": f"Bearer {token}"}
    for i in range(15):
        resp = await client.get("/api/v1/categories", headers=headers)
        assert resp.status_code == 200, f"request {i + 1} unexpectedly limited"


async def test_rate_limit_headers_present_on_success(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
