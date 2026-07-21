from app.database import SessionLocal
from app.models.user import User, UserRole


def test_register_customer_defaults_and_alias_name(client):
    payload = {
        "email": "cust@example.com",
        "password": "password123",
        "name": "Customer One"
    }
    res = client.post("/auth/register", json=payload)
    assert res.status_code == 201
    body = res.json()
    assert body["success"] is True
    assert body["message"] == "User registered successfully"
    assert body["data"]["email"] == "cust@example.com"
    assert body["data"]["full_name"] == "Customer One"
    assert body["data"]["role"] == "customer"


def test_register_owner_and_password_is_hashed(client):
    payload = {
        "email": "owner@example.com",
        "password": "password123",
        "full_name": "Owner One",
        "role": "owner",
    }
    res = client.post("/auth/register", json=payload)
    assert res.status_code == 201

    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == "owner@example.com").one()
        assert user.role == UserRole.OWNER
        assert user.password_hash != "password123"
        assert user.password_hash.startswith("$2")
    finally:
        db.close()


def test_register_duplicate_email_returns_409(client):
    payload = {
        "email": "dupe@example.com",
        "password": "password123",
        "name": "First",
    }
    r1 = client.post("/auth/register", json=payload)
    assert r1.status_code == 201

    r2 = client.post("/auth/register", json=payload)
    assert r2.status_code == 409
    body = r2.json()
    assert body["success"] is False
    assert body["code"] == "EMAIL_ALREADY_EXISTS"
    assert body["path"] == "/auth/register"
    assert "timestamp" in body


def test_login_success_and_token_contract(client, register_user):
    register_user(email="loginok@example.com", password="password123", name="Login Ok", role="customer")
    res = client.post("/auth/login", json={"email": "loginok@example.com", "password": "password123"})
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert body["message"] == "Login successful"
    assert body["data"]["token_type"] == "bearer"
    assert isinstance(body["data"]["access_token"], str)
    assert body["data"]["expires_in"] > 0


def test_login_invalid_credentials_returns_401(client, register_user):
    register_user(email="badlogin@example.com", password="password123", name="Bad Login", role="customer")
    res = client.post("/auth/login", json={"email": "badlogin@example.com", "password": "wrongpass123"})
    assert res.status_code == 401
    body = res.json()
    assert body["success"] is False
    assert body["code"] == "INVALID_CREDENTIALS"
    assert body["path"] == "/auth/login"


def test_auth_me_requires_token(client):
    res = client.get("/auth/me")
    assert res.status_code == 401
    body = res.json()
    assert body["success"] is False
    assert body["code"] == "AUTH_REQUIRED"
    assert body["path"] == "/auth/me"


def test_auth_me_with_valid_token(client, token_factory):
    token = token_factory(email="me@example.com", password="password123", name="Me User", role="customer")
    res = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert body["data"]["email"] == "me@example.com"
    assert body["data"]["role"] == "customer"


def test_invalid_bearer_token_returns_401(client):
    res = client.get("/auth/me", headers={"Authorization": "Bearer not-a-valid-token"})
    assert res.status_code == 401
    body = res.json()
    assert body["success"] is False
    assert body["code"] == "INVALID_TOKEN"
