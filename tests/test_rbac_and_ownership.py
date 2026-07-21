def _create_restaurant(client, owner_header, name="R1"):
    return client.post(
        "/restaurants",
        headers=owner_header,
        json={"name": name, "description": "desc", "address": "addr", "is_active": True},
    )


def _create_menu_item(client, owner_header, restaurant_id, name="Burger", price="120.50", is_available=True):
    return client.post(
        f"/restaurants/{restaurant_id}/menu-items",
        headers=owner_header,
        json={"name": name, "description": "item", "price": price, "is_available": is_available},
    )


def test_customer_cannot_create_restaurant(client, token_factory):
    customer_token = token_factory(email="cust-rbac@example.com", role="customer", name="Customer")
    res = client.post(
        "/restaurants",
        headers={"Authorization": f"Bearer {customer_token}"},
        json={"name": "Nope", "description": "x", "address": "y", "is_active": True},
    )
    assert res.status_code == 403
    body = res.json()
    assert body["code"] == "OWNER_ROLE_REQUIRED"


def test_owner_cannot_create_order(client, token_factory):
    owner_token = token_factory(email="owner-rbac@example.com", role="owner", name="Owner")
    res = client.post(
        "/orders",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={"restaurant_id": 1, "items": [{"menu_item_id": 1, "quantity": 1}]},
    )
    assert res.status_code == 403
    body = res.json()
    assert body["code"] == "CUSTOMER_ROLE_REQUIRED"


def test_owner_a_cannot_update_or_delete_owner_b_restaurant(client, token_factory):
    owner_a = {"Authorization": f"Bearer {token_factory(email='ownera@example.com', role='owner', name='A')}"}
    owner_b = {"Authorization": f"Bearer {token_factory(email='ownerb@example.com', role='owner', name='B')}"}

    created = _create_restaurant(client, owner_a, name="A-Rest")
    assert created.status_code == 200
    rid = created.json()["data"]["id"]

    upd = client.patch(f"/restaurants/{rid}", headers=owner_b, json={"name": "Hacked"})
    assert upd.status_code == 403
    assert upd.json()["code"] == "NOT_RESOURCE_OWNER"

    dele = client.delete(f"/restaurants/{rid}", headers=owner_b)
    assert dele.status_code == 403
    assert dele.json()["code"] == "NOT_RESOURCE_OWNER"


def test_owner_a_cannot_mutate_owner_b_menu_items(client, token_factory):
    owner_a = {"Authorization": f"Bearer {token_factory(email='ownermenua@example.com', role='owner', name='A')}"}
    owner_b = {"Authorization": f"Bearer {token_factory(email='ownermenub@example.com', role='owner', name='B')}"}

    rest = _create_restaurant(client, owner_a, name="MenuRest")
    rid = rest.json()["data"]["id"]
    item = _create_menu_item(client, owner_a, rid, name="Pizza", price="250.00")
    assert item.status_code == 200
    iid = item.json()["data"]["id"]

    upd = client.patch(f"/menu-items/{iid}", headers=owner_b, json={"price": "300.00"})
    assert upd.status_code == 403
    assert upd.json()["code"] == "NOT_RESOURCE_OWNER"

    dele = client.delete(f"/menu-items/{iid}", headers=owner_b)
    assert dele.status_code == 403
    assert dele.json()["code"] == "NOT_RESOURCE_OWNER"


def test_public_can_list_restaurants_and_menu(client, token_factory):
    owner = {"Authorization": f"Bearer {token_factory(email='publicowner@example.com', role='owner', name='Owner')}"}
    rest = _create_restaurant(client, owner, name="Public Rest")
    rid = rest.json()["data"]["id"]
    _create_menu_item(client, owner, rid, name="Public Item", price="99.00")

    lr = client.get("/restaurants")
    assert lr.status_code == 200
    assert lr.json()["success"] is True
    assert any(r["id"] == rid for r in lr.json()["data"])

    lm = client.get(f"/restaurants/{rid}/menu-items")
    assert lm.status_code == 200
    assert lm.json()["success"] is True
    assert any(m["name"] == "Public Item" for m in lm.json()["data"])
