from pathlib import Path


def test_not_found_error_shape(client):
    res = client.get("/restaurants/999999")
    assert res.status_code == 404
    body = res.json()
    assert body["success"] is False
    assert body["code"] in {"RESTAURANT_NOT_FOUND", "NOT_FOUND"}
    assert "message" in body
    assert "path" in body
    assert "timestamp" in body


def test_invalid_token_error_shape(client):
    res = client.get("/auth/me", headers={"Authorization": "Bearer invalid.token.value"})
    assert res.status_code == 401
    body = res.json()
    assert body["success"] is False
    assert body["code"] in {"INVALID_TOKEN", "UNAUTHORIZED"}


def test_500_error_shape_no_stack_leak(client, app_and_db):
    app, app_database = app_and_db

    def boom_get_db():
        raise RuntimeError("sensitive stack details")
        yield  # pragma: no cover

    app.dependency_overrides[app_database.get_db] = boom_get_db
    try:
        res = client.get("/restaurants")
        assert res.status_code == 500
        body = res.json()
        assert body["success"] is False
        assert body["code"] == "INTERNAL_SERVER_ERROR"
        assert "unexpected error" in body["message"].lower()
        # Ensure sensitive raw exception text is not leaked
        assert "sensitive stack details" not in str(body)
    finally:
        app.dependency_overrides.clear()


def test_openapi_and_docs_routes_available(client):
    docs = client.get("/docs")
    assert docs.status_code == 200

    openapi = client.get("/openapi.json")
    assert openapi.status_code == 200
    schema = openapi.json()
    assert "paths" in schema
    expected_paths = {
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
    }
    assert expected_paths.issubset(set(schema["paths"].keys()))


def test_router_paths_registered_flat_check(app_and_db):
    app, _ = app_and_db
    app_paths = {getattr(route, "path", None) for route in app.routes if hasattr(route, "path")}

    assert "/auth/register" in app_paths
    assert "/auth/login" in app_paths
    assert "/auth/me" in app_paths
    assert "/restaurants" in app_paths
    assert "/orders" in app_paths


def test_requirements_manifest_present_and_contains_core_deps():
    req_path = Path(__file__).resolve().parent.parent / "output" / "swiggy-demo-api" / "requirements.txt"
    assert req_path.exists(), "requirements.txt must exist"

    content = req_path.read_text(encoding="utf-8").lower()
    for dep in ["fastapi", "sqlalchemy", "uvicorn", "python-jose", "bcrypt"]:
        assert dep in content, f"Missing dependency in requirements.txt: {dep}"
