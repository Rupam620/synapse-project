def _assert_error_shape(body, expected_path):
    assert body["success"] is False
    assert isinstance(body.get("code"), str) and body["code"]
    assert isinstance(body.get("message"), str) and body["message"]
    assert body.get("path") == expected_path
    assert "timestamp" in body


def test_422_validation_shape_on_register(client):
    # Missing required email/password/name/full_name
    res = client.post("/auth/register", json={"role": "customer"})
    assert res.status_code == 422
    body = res.json()
    _assert_error_shape(body, "/auth/register")
    assert body["code"] == "VALIDATION_ERROR"
    assert isinstance(body.get("details"), list)


def test_404_not_found_shape(client):
    res = client.get("/restaurants/999999")
    assert res.status_code == 404
    body = res.json()
    _assert_error_shape(body, "/restaurants/999999")
    assert body["code"] == "RESTAURANT_NOT_FOUND"


def test_401_shape_for_missing_auth(client):
    res = client.get("/orders/my")
    assert res.status_code == 401
    body = res.json()
    _assert_error_shape(body, "/orders/my")
    assert body["code"] == "AUTH_REQUIRED"


def test_openapi_docs_and_route_registration(client, app):
    docs = client.get("/docs")
    assert docs.status_code == 200

    openapi = client.get("/openapi.json")
    assert openapi.status_code == 200
    spec = openapi.json()
    assert "paths" in spec

    required_paths = {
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

    app_paths = {getattr(r, "path") for r in app.routes if hasattr(r, "path")}
    assert required_paths.issubset(app_paths)


def test_success_envelope_contract_for_restaurants_listing(client):
    res = client.get("/restaurants")
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert "message" in body
    assert "data" in body
    assert isinstance(body["data"], list)
