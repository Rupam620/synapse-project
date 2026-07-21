import uuid


def test_auth_register_and_login_smoke(client):
    email = f"smoke-{uuid.uuid4().hex[:8]}@example.com"
    register = client.post(
        "/auth/register",
        json={"email": email, "password": "password123", "name": "Smoke User", "role": "customer"},
    )
    assert register.status_code == 201

    login = client.post("/auth/login", json={"email": email, "password": "password123"})
    assert login.status_code == 200
    assert "access_token" in login.json()


def test_owner_only_restaurant_mutation_blocks_customer(client, token_factory):
    customer = token_factory(role="customer", full_name="Customer RBAC")

    response = client.post(
        "/restaurants",
        json={"name": "Nope", "description": "Desc", "address": "Addr", "is_active": True},
        headers=customer["auth_header"],
    )
    assert response.status_code == 403


def test_customer_only_order_creation_blocks_owner(client, token_factory):
    owner = token_factory(role="owner", full_name="Owner RBAC")

    response = client.post(
        "/orders",
        json={"restaurant_id": 1, "items": [{"menu_item_id": 1, "quantity": 1}]},
        headers=owner["auth_header"],
    )
    assert response.status_code == 403
