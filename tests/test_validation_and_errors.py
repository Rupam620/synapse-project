from fastapi import APIRouter


def _assert_error(payload):
    assert isinstance(payload, dict)
    assert "error" in payload
    assert "code" in payload["error"]
    assert "message" in payload["error"]
    assert "timestamp" in payload["error"]


def test_404_error_shape(client):
    r = client.get("/definitely-not-a-real-path")
    assert r.status_code == 404
    _assert_error(r.json())


def test_422_validation_error_shape_register_invalid_email(client):
    r = client.post(
        "/auth/register",
        json={"email": "not-an-email", "password": "password123", "full_name": "X", "role": "customer"},
    )
    assert r.status_code == 422
    _assert_error(r.json())


def test_401_missing_auth_header_on_me(client):
    r = client.get("/auth/me")
    assert r.status_code == 401
    _assert_error(r.json())


def test_403_customer_forbidden_on_owner_route(client, token_factory):
    customer = token_factory(role="customer", full_name="Forbidden Customer")
    r = client.post(
        "/restaurants",
        headers=customer["auth_header"],
        json={"name": "No", "description": "No", "address": "No", "is_active": True},
    )
    assert r.status_code == 403
    _assert_error(r.json())


def test_500_handler_does_not_leak_stacktrace(client, app):
    router = APIRouter()

    @router.get("/__boom")
    def boom():
        raise RuntimeError("super-secret-internal-details")

    app.include_router(router)

    r = client.get("/__boom")
    assert r.status_code == 500
    payload = r.json()
    _assert_error(payload)
    assert payload["error"]["message"] == "An unexpected error occurred"
    assert "super-secret" not in str(payload)
