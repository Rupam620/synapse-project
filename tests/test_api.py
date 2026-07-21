from decimal import Decimal


def auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def create_restaurant(client, owner_token, name="Owner Kitchen"):
    payload = {
        "name": name,
        "description": "Tasty food",
        "address": "123 Main Street",
        "is_active": True,
    }
    res = client.post("/restaurants", json=payload, headers=auth_header(owner_token))
    assert res.status_code == 201, res.text
    return res.json()


def create_menu_item(client, owner_token, restaurant_id, name="Burger", price="120.50", is_available=True):
    payload = {
        "name": name,
        "description": "Fresh",
        "price": price,
        "is_available": is_available,
    }
    res = client.post(
        f"/restaurants/{restaurant_id}/menu-items",
        json=payload,
        headers=auth_header(owner_token),
    )
    assert res.status_code == 201, res.text
    return res.json()


def test_health_and_openapi(client):
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok"}

    openapi = client.get("/openapi.json")
    assert openapi.status_code == 200
    data = openapi.json()
    assert "paths" in data
    for required_path in [
        "/auth/register",
        "/auth/login",
        "/auth/me",
        "/restaurants",
        "/orders",
        "/orders/my",
    ]:
        assert required_path in data["paths"]


def test_register_login_me_and_password_not_plaintext(client, db_session, model_refs):
    payload = {
        "email": "alice@example.com",
        "password": "Password123!",
        "full_name": "Alice",
        "role": "customer",
    }
    reg = client.post("/auth/register", json=payload)
    assert reg.status_code == 201
    reg_body = reg.json()
    assert reg_body["email"] == payload["email"]
    assert reg_body["role"] == "customer"

    login = client.post("/auth/login", json={"email": payload["email"], "password": payload["password"]})
    assert login.status_code == 200
    login_body = login.json()
    assert login_body["token_type"] == "bearer"
    assert isinstance(login_body["expires_in"], int)
    token = login_body["access_token"]

    me = client.get("/auth/me", headers=auth_header(token))
    assert me.status_code == 200
    me_body = me.json()
    assert me_body["email"] == payload["email"]
    assert me_body["full_name"] == payload["full_name"]

    User = model_refs["User"]
    user_row = db_session.query(User).filter(User.email == payload["email"]).one()
    assert user_row.password_hash != payload["password"]
    assert user_row.password_hash.startswith("$2")


def test_invalid_token_returns_standardized_401(client):
    res = client.get("/auth/me", headers=auth_header("invalid.token.value"))
    assert res.status_code == 401
    body = res.json()
    assert body["error_code"] == "AUTHENTICATION_ERROR"
    assert "message" in body
    assert "path" in body
    assert "timestamp" in body


def test_owner_and_customer_rbac(client, token_factory):
    owner_token, _ = token_factory(role="owner", email="owner1@example.com", full_name="Owner One")
    customer_token, _ = token_factory(role="customer", email="cust1@example.com", full_name="Cust One")

    # customer forbidden to create restaurant
    bad_create = client.post(
        "/restaurants",
        json={"name": "X", "description": "Y", "address": "Addr", "is_active": True},
        headers=auth_header(customer_token),
    )
    assert bad_create.status_code == 403
    bad_body = bad_create.json()
    assert bad_body["error_code"] == "AUTHORIZATION_ERROR"

    # owner forbidden to create order
    restaurant = create_restaurant(client, owner_token)
    menu = create_menu_item(client, owner_token, restaurant["id"], name="Pizza", price="99.00")
    owner_order = client.post(
        "/orders",
        json={"restaurant_id": restaurant["id"], "items": [{"menu_item_id": menu["id"], "quantity": 1}]},
        headers=auth_header(owner_token),
    )
    assert owner_order.status_code == 403
    assert owner_order.json()["error_code"] == "AUTHORIZATION_ERROR"


def test_restaurant_ownership_enforcement(client, token_factory):
    owner1, _ = token_factory(role="owner", email="ownerA@example.com", full_name="Owner A")
    owner2, _ = token_factory(role="owner", email="ownerB@example.com", full_name="Owner B")

    restaurant = create_restaurant(client, owner1, name="Owner A Rest")

    # owner2 cannot patch owner1 restaurant
    patch = client.patch(
        f"/restaurants/{restaurant['id']}",
        json={"name": "Hijack Name"},
        headers=auth_header(owner2),
    )
    assert patch.status_code == 403
    assert patch.json()["error_code"] == "AUTHORIZATION_ERROR"

    # owner2 cannot delete owner1 restaurant
    delete = client.delete(f"/restaurants/{restaurant['id']}", headers=auth_header(owner2))
    assert delete.status_code == 403


def test_menu_ownership_and_public_reads(client, token_factory):
    owner1, _ = token_factory(role="owner", email="menuowner1@example.com", full_name="Menu Owner One")
    owner2, _ = token_factory(role="owner", email="menuowner2@example.com", full_name="Menu Owner Two")

    restaurant = create_restaurant(client, owner1)
    item = create_menu_item(client, owner1, restaurant["id"], name="Noodles", price="149.99")

    public_list = client.get(f"/restaurants/{restaurant['id']}/menu-items")
    assert public_list.status_code == 200
    assert len(public_list.json()) >= 1

    public_get = client.get(f"/menu-items/{item['id']}")
    assert public_get.status_code == 200
    assert public_get.json()["name"] == "Noodles"

    # owner2 cannot mutate owner1's menu item
    patch = client.patch(
        f"/menu-items/{item['id']}",
        json={"price": "200.00"},
        headers=auth_header(owner2),
    )
    assert patch.status_code == 403
    assert patch.json()["error_code"] == "AUTHORIZATION_ERROR"


def test_order_success_and_total_computation_with_snapshot(client, token_factory):
    owner_token, _ = token_factory(role="owner", email="ord-owner@example.com", full_name="Order Owner")
    customer_token, _ = token_factory(role="customer", email="ord-cust@example.com", full_name="Order Customer")

    restaurant = create_restaurant(client, owner_token)
    i1 = create_menu_item(client, owner_token, restaurant["id"], name="Item A", price="10.00")
    i2 = create_menu_item(client, owner_token, restaurant["id"], name="Item B", price="5.50")

    res = client.post(
        "/orders",
        json={
            "restaurant_id": restaurant["id"],
            "items": [
                {"menu_item_id": i1["id"], "quantity": 2},
                {"menu_item_id": i2["id"], "quantity": 3},
            ],
        },
        headers=auth_header(customer_token),
    )
    assert res.status_code == 201, res.text
    body = res.json()

    expected_total = Decimal("10.00") * 2 + Decimal("5.50") * 3
    assert Decimal(str(body["total_amount"])) == expected_total
    assert len(body["items"]) == 2

    item_snapshots = {x["menu_item_id"]: x for x in body["items"]}
    assert item_snapshots[i1["id"]]["item_name_snapshot"] == "Item A"
    assert Decimal(str(item_snapshots[i1["id"]]["unit_price"])) == Decimal("10.00")


def test_order_rejects_cross_restaurant_items_and_rolls_back(client, token_factory, db_session, model_refs):
    owner_token, _ = token_factory(role="owner", email="mix-owner@example.com", full_name="Mix Owner")
    customer_token, _ = token_factory(role="customer", email="mix-cust@example.com", full_name="Mix Customer")

    r1 = create_restaurant(client, owner_token, name="R1")
    r2 = create_restaurant(client, owner_token, name="R2")
    m1 = create_menu_item(client, owner_token, r1["id"], name="R1 Item", price="12.00")
    m2 = create_menu_item(client, owner_token, r2["id"], name="R2 Item", price="8.00")

    Order = model_refs["Order"]
    OrderItem = model_refs["OrderItem"]

    before_orders = db_session.query(Order).count()
    before_order_items = db_session.query(OrderItem).count()

    bad = client.post(
        "/orders",
        json={
            "restaurant_id": r1["id"],
            "items": [
                {"menu_item_id": m1["id"], "quantity": 1},
                {"menu_item_id": m2["id"], "quantity": 1},
            ],
        },
        headers=auth_header(customer_token),
    )
    assert bad.status_code == 400
    bad_body = bad.json()
    assert bad_body["error_code"] == "BUSINESS_VALIDATION_ERROR"

    after_orders = db_session.query(Order).count()
    after_order_items = db_session.query(OrderItem).count()
    assert after_orders == before_orders
    assert after_order_items == before_order_items


def test_order_rejects_unavailable_item(client, token_factory):
    owner_token, _ = token_factory(role="owner", email="unav-owner@example.com", full_name="Unav Owner")
    customer_token, _ = token_factory(role="customer", email="unav-cust@example.com", full_name="Unav Customer")

    restaurant = create_restaurant(client, owner_token)
    item = create_menu_item(client, owner_token, restaurant["id"], name="Hidden", price="42.00", is_available=False)

    res = client.post(
        "/orders",
        json={"restaurant_id": restaurant["id"], "items": [{"menu_item_id": item["id"], "quantity": 1}]},
        headers=auth_header(customer_token),
    )
    assert res.status_code == 400
    assert res.json()["error_code"] == "BUSINESS_VALIDATION_ERROR"


def test_orders_visibility_rules(client, token_factory):
    owner1, _ = token_factory(role="owner", email="vis-owner1@example.com", full_name="Vis Owner One")
    owner2, _ = token_factory(role="owner", email="vis-owner2@example.com", full_name="Vis Owner Two")
    customer1, _ = token_factory(role="customer", email="vis-c1@example.com", full_name="Vis Customer One")
    customer2, _ = token_factory(role="customer", email="vis-c2@example.com", full_name="Vis Customer Two")

    r1 = create_restaurant(client, owner1, name="Owner1 Rest")
    m1 = create_menu_item(client, owner1, r1["id"], name="Only Item", price="10.00")

    order_res = client.post(
        "/orders",
        json={"restaurant_id": r1["id"], "items": [{"menu_item_id": m1["id"], "quantity": 1}]},
        headers=auth_header(customer1),
    )
    assert order_res.status_code == 201
    order_id = order_res.json()["id"]

    # customer owner can view
    own_view = client.get(f"/orders/{order_id}", headers=auth_header(customer1))
    assert own_view.status_code == 200

    # other customer cannot
    other_customer_view = client.get(f"/orders/{order_id}", headers=auth_header(customer2))
    assert other_customer_view.status_code == 403

    # restaurant owner can
    owner_view = client.get(f"/orders/{order_id}", headers=auth_header(owner1))
    assert owner_view.status_code == 200

    # unrelated owner cannot
    owner2_view = client.get(f"/orders/{order_id}", headers=auth_header(owner2))
    assert owner2_view.status_code == 403


def test_validation_422_schema(client):
    # short password + invalid email + missing full_name constraints should fail at schema layer
    res = client.post(
        "/auth/register",
        json={"email": "not-email", "password": "123", "full_name": "", "role": "customer"},
    )
    assert res.status_code == 422
    body = res.json()
    assert body["error_code"] == "REQUEST_VALIDATION_ERROR"
    assert isinstance(body.get("details"), list)
    assert "path" in body
    assert "timestamp" in body


def test_not_found_schema(client, token_factory):
    owner_token, _ = token_factory(role="owner", email="nf-owner@example.com", full_name="NF Owner")
    res = client.get("/restaurants/999999", headers=auth_header(owner_token))
    assert res.status_code == 404
    body = res.json()
    assert body["error_code"] == "NOT_FOUND"
    assert "message" in body


def test_generic_500_handler_sanitizes_response(client, monkeypatch, token_factory):
    owner_token, _ = token_factory(role="owner", email="err-owner@example.com", full_name="Err Owner")

    from app.services.restaurant_service import RestaurantService

    def boom(*args, **kwargs):
        raise RuntimeError("sensitive stack info")

    monkeypatch.setattr(RestaurantService, "list_all", boom)

    res = client.get("/restaurants", headers=auth_header(owner_token))
    assert res.status_code == 500
    body = res.json()
    assert body["error_code"] == "INTERNAL_SERVER_ERROR"
    assert body["message"] == "An unexpected error occurred"
    assert "sensitive" not in str(body).lower()


def test_docs_endpoint_available(client):
    docs = client.get("/docs")
    assert docs.status_code == 200
    assert "Swagger UI" in docs.text
