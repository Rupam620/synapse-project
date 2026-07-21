import uuid


def _assert_error_envelope(payload):
    assert isinstance(payload, dict)
    assert "error" in payload
    assert "code" in payload["error"]
    assert "message" in payload["error"]
    assert "timestamp" in payload["error"]


def test_register_login_me_happy_path(client):
    email = f"customer-{uuid.uuid4().hex[:10]}@example.com"
    reg = client.post(
        "/auth/register",
        json={
            "email": email,
            "password": "password123",
            "full_name": "Customer One",
            "role": "customer",
        },
    )
    assert reg.status_code == 201
    reg_body = reg.json()
    assert reg_body["email"] == email
    assert reg_body["role"] == "customer"
    assert "password" not in reg_body
    assert "password_hash" not in reg_body

    login = client.post("/auth/login", json={"email": email, "password": "password123"})
    assert login.status_code == 200
    login_body = login.json()
    assert login_body["token_type"] == "bearer"
    assert isinstance(login_body.get("access_token"), str)
    assert len(login_body["access_token"]) > 20

    me = client.get("/auth/me", headers={"Authorization": f"Bearer {login_body['access_token']}"})
    assert me.status_code == 200
    me_body = me.json()
    assert me_body["email"] == email
    assert me_body["role"] == "customer"


def test_register_duplicate_email_conflict(client):
    email = f"dup-{uuid.uuid4().hex[:10]}@example.com"
    payload = {
        "email": email,
        "password": "password123",
        "full_name": "Dup User",
        "role": "owner",
    }
    first = client.post("/auth/register", json=payload)
    assert first.status_code == 201

    second = client.post("/auth/register", json=payload)
    assert second.status_code == 409
    _assert_error_envelope(second.json())


def test_login_invalid_credentials_returns_401(client):
    email = f"badlogin-{uuid.uuid4().hex[:10]}@example.com"
    client.post(
        "/auth/register",
        json={"email": email, "password": "password123", "full_name": "Bad Login", "role": "customer"},
    )
    bad = client.post("/auth/login", json={"email": email, "password": "wrong-pass-123"})
    assert bad.status_code == 401
    _assert_error_envelope(bad.json())


def test_invalid_token_returns_401(client):
    r = client.get("/auth/me", headers={"Authorization": "Bearer definitely.invalid.token"})
    assert r.status_code == 401
    _assert_error_envelope(r.json())


def test_owner_only_route_blocks_customer(client, token_factory):
    customer = token_factory(role="customer", full_name="RBAC Customer")
    r = client.post(
        "/restaurants",
        headers=customer["auth_header"],
        json={"name": "C Blocked", "description": "x", "address": "Addr", "is_active": True},
    )
    assert r.status_code == 403
    _assert_error_envelope(r.json())


def test_customer_only_order_creation_blocks_owner(client, token_factory):
    owner = token_factory(role="owner", full_name="RBAC Owner")
    r = client.post(
        "/orders",
        headers=owner["auth_header"],
        json={"restaurant_id": 1, "items": [{"menu_item_id": 1, "quantity": 1}]},
    )
    assert r.status_code == 403
    _assert_error_envelope(r.json())
