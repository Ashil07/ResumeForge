from tests.integration.conftest import register_and_login


async def test_register_login_me(client):
    headers = await register_and_login(client, "Grace@Example.com")
    res = await client.get("/api/v1/auth/me", headers=headers)
    assert res.status_code == 200
    assert res.json()["email"] == "grace@example.com"  # normalised


async def test_duplicate_registration_is_conflict(client):
    body = {"email": "dup@example.com", "password": "password123"}
    assert (await client.post("/api/v1/auth/register", json=body)).status_code == 201
    res = await client.post("/api/v1/auth/register", json=body)
    assert res.status_code == 409
    assert res.json()["error"]["code"] == "CONFLICT"


async def test_wrong_password_is_unauthorized(client):
    await register_and_login(client, "x@example.com")
    res = await client.post(
        "/api/v1/auth/login", json={"email": "x@example.com", "password": "nope-nope"}
    )
    assert res.status_code == 401


async def test_me_requires_token(client):
    res = await client.get("/api/v1/auth/me")
    assert res.status_code == 401
    res = await client.get("/api/v1/auth/me", headers={"Authorization": "Bearer junk"})
    assert res.status_code == 401


async def test_short_password_rejected(client):
    res = await client.post(
        "/api/v1/auth/register", json={"email": "s@example.com", "password": "short"}
    )
    assert res.status_code == 422
