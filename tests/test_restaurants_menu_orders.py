from decimal import Decimal


def _create_restaurant(client, owner_header, name="Owner Resto"):
    r = client.post(
        "/restaurants",
        headers=owner_header,
        json={"name": name, "description": "Desc", "address": "Addr", "is_active": True},
    )
    assert r.status_code == 201, r.text
    return r.json()


def _create_menu_item(client, owner_header, restaurant_id, name="Burger", price="10.50", is_available=True):
    r = client.post(
        f"/restaurants/{restaurant_id}/menu-items",
        headers=owner_header,
        json={"name": name, "description": "Yum", "price": price, "is_available": is_available},
    )
    assert r.status_code == 201, r.text
    return r.json()


def test_owner_restaurant_crud_and_public_list(client, token_factory):
    owner = token_factory(role="owner", full_name="R Owner")
    other_owner = token_factory(role="owner", full_name="Other Owner")

    created = _create_restaurant(client, owner["auth_header"], name="Alpha")
    rid = created["id"]

    listed = client.get("/restaurants")
    assert listed.status_code == 200
    assert any(r["id"] == rid for r in listed.json())

    detail = client.get(f"/restaurants/{rid}")
    assert detail.status_code == 200
    assert detail.json()["id"] == rid

    forbidden_update = client.patch(
        f"/restaurants/{rid}",
        headers=other_owner["auth_header"],
        json={"name": "Should Fail"},
    )
    assert forbidden_update.status_code == 403

    allowed_update = client.patch(
        f"/restaurants/{rid}",
        headers=owner["auth_header"],
        json={"name": "Alpha Updated"},
    )
    assert allowed_update.status_code == 200
    assert allowed_update.json()["name"] == "Alpha Updated"

    forbidden_delete = client.delete(f"/restaurants/{rid}", headers=other_owner["auth_header"])
    assert forbidden_delete.status_code == 403

    allowed_delete = client.delete(f"/restaurants/{rid}", headers=owner["auth_header"])
    assert allowed_delete.status_code == 204

    gone = client.get(f"/restaurants/{rid}")
    assert gone.status_code == 404


def test_menu_owner_mutations_and_public_reads(client, token_factory):
    owner = token_factory(role="owner", full_name="Menu Owner")
    stranger_owner = token_factory(role="owner", full_name="Stranger Owner")

    restaurant = _create_restaurant(client, owner["auth_header"], name="Menu House")
    rid = restaurant["id"]

    item = _create_menu_item(client, owner["auth_header"], rid, name="Pizza", price="19.99")
    mid = item["id"]

    public_list = client.get(f"/restaurants/{rid}/menu-items")
    assert public_list.status_code == 200
    assert any(i["id"] == mid for i in public_list.json())

    public_get = client.get(f"/menu-items/{mid}")
    assert public_get.status_code == 200
    assert public_get.json()["name"] == "Pizza"

    forbidden_patch = client.patch(
        f"/menu-items/{mid}",
        headers=stranger_owner["auth_header"],
        json={"price": "22.00"},
    )
    assert forbidden_patch.status_code == 403

    ok_patch = client.patch(
        f"/menu-items/{mid}",
        headers=owner["auth_header"],
        json={"price": "21.00"},
    )
    assert ok_patch.status_code == 200
    assert Decimal(str(ok_patch.json()["price"])) == Decimal("21.00")


def test_customer_order_happy_path_total_and_snapshot(client, token_factory):
    owner = token_factory(role="owner", full_name="Order Owner")
    customer = token_factory(role="customer", full_name="Order Customer")

    restaurant = _create_restaurant(client, owner["auth_header"], name="Order Resto")
    rid = restaurant["id"]

    item1 = _create_menu_item(client, owner["auth_header"], rid, name="Item A", price="10.00")
    item2 = _create_menu_item(client, owner["auth_header"], rid, name="Item B", price="5.50")

    order = client.post(
        "/orders",
        headers=customer["auth_header"],
        json={
            "restaurant_id": rid,
            "items": [
                {"menu_item_id": item1["id"], "quantity": 2},
                {"menu_item_id": item2["id"], "quantity": 3},
            ],
        },
    )
    assert order.status_code == 201, order.text
    body = order.json()

    expected_total = Decimal("10.00") * 2 + Decimal("5.50") * 3
    assert Decimal(str(body["total_amount"])) == expected_total
    assert len(body["items"]) == 2
    for it in body["items"]:
        assert "item_name_snapshot" in it and it["item_name_snapshot"]
        assert Decimal(str(it["unit_price"])) > 0
        assert Decimal(str(it["line_total"])) > 0

    my_orders = client.get("/orders/my", headers=customer["auth_header"])
    assert my_orders.status_code == 200
    assert any(o["id"] == body["id"] for o in my_orders.json())

    owner_view = client.get(f"/orders/{body['id']}", headers=owner["auth_header"])
    assert owner_view.status_code == 200


def test_order_validation_cross_restaurant_and_unavailable_and_rollback_visibility(client, token_factory):
    owner = token_factory(role="owner", full_name="Validate Owner")
    customer = token_factory(role="customer", full_name="Validate Customer")

    r1 = _create_restaurant(client, owner["auth_header"], name="R1")
    r2 = _create_restaurant(client, owner["auth_header"], name="R2")

    i1 = _create_menu_item(client, owner["auth_header"], r1["id"], name="R1 Item", price="7.00")
    i2 = _create_menu_item(client, owner["auth_header"], r2["id"], name="R2 Item", price="8.00")
    unavailable = _create_menu_item(client, owner["auth_header"], r1["id"], name="Unavailable", price="3.00", is_available=False)

    before = client.get("/orders/my", headers=customer["auth_header"])
    assert before.status_code == 200
    before_ids = {o["id"] for o in before.json()}

    mixed = client.post(
        "/orders",
        headers=customer["auth_header"],
        json={
            "restaurant_id": r1["id"],
            "items": [
                {"menu_item_id": i1["id"], "quantity": 1},
                {"menu_item_id": i2["id"], "quantity": 1},
            ],
        },
    )
    assert mixed.status_code == 400

    bad_qty = client.post(
        "/orders",
        headers=customer["auth_header"],
        json={"restaurant_id": r1["id"], "items": [{"menu_item_id": i1["id"], "quantity": 0}]},
    )
    assert bad_qty.status_code in (400, 422)

    not_available = client.post(
        "/orders",
        headers=customer["auth_header"],
        json={"restaurant_id": r1["id"], "items": [{"menu_item_id": unavailable["id"], "quantity": 1}]},
    )
    assert not_available.status_code == 400

    after = client.get("/orders/my", headers=customer["auth_header"])
    assert after.status_code == 200
    after_ids = {o["id"] for o in after.json()}
    assert after_ids == before_ids, "failed orders should not create visible orders"
