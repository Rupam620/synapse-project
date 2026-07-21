def test_404_error_shape_for_missing_restaurant(client):
    resp = client.get("/restaurants/999999")
    assert resp.status_code == 404
    body = resp.json()
    assert body["success"] is False
    assert body["code"] in {"RESTAURANT_NOT_FOUND", "NOT_FOUND"}
    assert isinstance(body.get("message"), str)
    assert body["path"] == "/restaurants/999999"
    assert isinstance(body.get("timestamp"), str)


def test_401_error_shape_for_invalid_token(client):
    resp = client.get("/auth/me", headers={"Authorization": "Bearer definitely.invalid.token"})
    assert resp.status_code == 401
    body = resp.json()
    assert body["success"] is False
    assert body["code"] in {"INVALID_TOKEN", "UNAUTHORIZED"}
    assert body["path"] == "/auth/me"
    assert isinstance(body.get("timestamp"), str)


def test_403_error_shape_for_forbidden_role_action(client, token_factory):
    customer = token_factory("customer", email="cust_403shape@example.com")
    resp = client.post(
        "/restaurants",
        headers=customer["headers"],
        json={"name": "Forbidden Create", "description": "d", "address": "a", "is_active": True},
    )
    assert resp.status_code == 403
    body = resp.json()
    assert body["success"] is False
    assert body["code"] in {"OWNER_ROLE_REQUIRED", "FORBIDDEN"}
    assert body["path"] == "/restaurants"
    assert isinstance(body.get("timestamp"), str)


def test_422_error_shape_for_invalid_payload(client):
    resp = client.post(
        "/restaurants",
        json={"name": "", "description": "d", "address": ""},
    )
    # No token and invalid body can yield 401 first depending on dependency resolution order.
    # Force 422 deterministically with authenticated owner and invalid payload.
    if resp.status_code != 422:
        from uuid import uuid4
        reg = client.post(
            "/auth/register",
            json={
                "email": f"owner_422_{uuid4().hex[:8]}@example.com",
                "password": "Password123!",
                "full_name": "Owner 422",
                "role": "owner",
            },
        )
        assert reg.status_code == 201
        login = client.post("/auth/login", json={"email": reg.json()["data"]["email"], "password": "Password123!"})
        token = login.json()["data"]["access_token"]
        resp = client.post(
            "/restaurants",
            headers={"Authorization": f"Bearer {token}"},
            json={"name": "", "description": "d", "address": ""},
        )

    assert resp.status_code == 422
    body = resp.json()
    assert body["success"] is False
    assert body["code"] == "VALIDATION_ERROR"
    assert isinstance(body.get("details"), list)
    assert body["path"] == "/restaurants"


def test_openapi_and_docs_routes_available(client):
    openapi = client.get("/openapi.json")
    assert openapi.status_code == 200
    schema = openapi.json()
    assert "paths" in schema
    for p in ["/auth/register", "/auth/login", "/auth/me", "/restaurants", "/orders"]:
        assert p in schema["paths"]

    docs = client.get("/docs")
    assert docs.status_code == 200


def test_app_routes_registered_by_path_strings():
    from main import app

    app_paths = []
    for r in app.routes:
        if hasattr(r, "path"):
            app_paths.append(r.path)

    expected = {
        "/auth/register",
        "/auth/login",
        "/auth/me",
        "/restaurants",
        "/restaurants/{restaurant_id}",
        "/restaurants/{restaurant_id}/menu-items",
        "/menu-items/{menu_item_id}",
        "/orders",
        "/orders/my",
        "/orders/{order_id}",
        "/owners/orders",
    }
    assert expected.issubset(set(app_paths))
