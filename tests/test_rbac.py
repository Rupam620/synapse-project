def test_customer_cannot_create_restaurant(client, token_factory):
    customer = token_factory(role="customer", email="cust1@example.com")

    res = client.post(
        "/restaurants",
        headers=customer["headers"],
        json={
            "name": "Forbidden Diner",
            "description": "Nope",
            "address": "123 Street",
            "is_active": True,
        },
    )
    assert res.status_code == 403
    body = res.json()
    assert body["success"] is False
    assert body["code"] in {"OWNER_ROLE_REQUIRED", "FORBIDDEN"}


def test_owner_cannot_create_order(client, token_factory):
    owner = token_factory(role="owner", email="owner1@example.com")

    # create own restaurant/menu item as setup
    r = client.post(
        "/restaurants",
        headers=owner["headers"],
        json={"name": "Owner Spot", "description": "desc", "address": "A1", "is_active": True},
    )
    rid = r.json()["data"]["id"]
    m = client.post(
        f"/restaurants/{rid}/menu-items",
        headers=owner["headers"],
        json={"name": "Burger", "description": "desc", "price": "10.00", "is_available": True},
    )
    mid = m.json()["data"]["id"]

    res = client.post(
        "/orders",
        headers=owner["headers"],
        json={"restaurant_id": rid, "items": [{"menu_item_id": mid, "quantity": 1}]},
    )
    assert res.status_code == 403
    body = res.json()
    assert body["success"] is False
    assert body["code"] in {"CUSTOMER_ROLE_REQUIRED", "FORBIDDEN"}


def test_owner_a_cannot_edit_owner_b_restaurant_or_menu(client, token_factory):
    owner_a = token_factory(role="owner", email="ownera@example.com")
    owner_b = token_factory(role="owner", email="ownerb@example.com")

    # owner A creates resources
    r = client.post(
        "/restaurants",
        headers=owner_a["headers"],
        json={"name": "A Place", "description": "A", "address": "Addr A", "is_active": True},
    )
    assert r.status_code == 200
    rid = r.json()["data"]["id"]

    mi = client.post(
        f"/restaurants/{rid}/menu-items",
        headers=owner_a["headers"],
        json={"name": "A Dish", "description": "Dish", "price": "12.50", "is_available": True},
    )
    assert mi.status_code == 200
    mid = mi.json()["data"]["id"]

    # owner B tries to mutate A's resources
    upd_rest = client.patch(
        f"/restaurants/{rid}",
        headers=owner_b["headers"],
        json={"name": "Hacked"},
    )
    assert upd_rest.status_code == 403

    upd_menu = client.patch(
        f"/menu-items/{mid}",
        headers=owner_b["headers"],
        json={"price": "13.00"},
    )
    assert upd_menu.status_code == 403
