from app.database import SessionLocal
from app.models.order import Order


def _owner_header(token_factory, email):
    return {"Authorization": f"Bearer {token_factory(email=email, role='owner', name='Owner')}"}


def _customer_header(token_factory, email):
    return {"Authorization": f"Bearer {token_factory(email=email, role='customer', name='Customer')}"}


def _create_restaurant(client, owner_header, name="R"):
    return client.post(
        "/restaurants",
        headers=owner_header,
        json={"name": name, "description": "desc", "address": "addr", "is_active": True},
    )


def _create_menu_item(client, owner_header, restaurant_id, name, price, is_available=True):
    return client.post(
        f"/restaurants/{restaurant_id}/menu-items",
        headers=owner_header,
        json={"name": name, "description": "item", "price": price, "is_available": is_available},
    )


def test_customer_can_place_valid_order_and_total_is_computed(client, token_factory):
    owner = _owner_header(token_factory, "ord-owner@example.com")
    customer = _customer_header(token_factory, "ord-customer@example.com")

    rest = _create_restaurant(client, owner, name="Order Rest")
    rid = rest.json()["data"]["id"]

    i1 = _create_menu_item(client, owner, rid, "Item1", "10.50").json()["data"]["id"]
    i2 = _create_menu_item(client, owner, rid, "Item2", "20.00").json()["data"]["id"]

    payload = {
        "restaurant_id": rid,
        "items": [
            {"menu_item_id": i1, "quantity": 2},
            {"menu_item_id": i2, "quantity": 1},
        ],
    }
    res = client.post("/orders", headers=customer, json=payload)
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["success"] is True
    assert body["data"]["restaurant_id"] == rid
    assert body["data"]["total_amount"] == "41.00"
    assert len(body["data"]["items"]) == 2


def test_mixed_restaurant_items_rejected(client, token_factory):
    owner1 = _owner_header(token_factory, "mix-owner1@example.com")
    owner2 = _owner_header(token_factory, "mix-owner2@example.com")
    customer = _customer_header(token_factory, "mix-customer@example.com")

    r1 = _create_restaurant(client, owner1, name="R1").json()["data"]["id"]
    r2 = _create_restaurant(client, owner2, name="R2").json()["data"]["id"]

    m1 = _create_menu_item(client, owner1, r1, "R1-Item", "10.00").json()["data"]["id"]
    m2 = _create_menu_item(client, owner2, r2, "R2-Item", "15.00").json()["data"]["id"]

    res = client.post(
        "/orders",
        headers=customer,
        json={"restaurant_id": r1, "items": [{"menu_item_id": m1, "quantity": 1}, {"menu_item_id": m2, "quantity": 1}]},
    )
    assert res.status_code == 400
    body = res.json()
    assert body["code"] == "MIXED_RESTAURANT_ITEMS"


def test_invalid_menu_item_rejected(client, token_factory):
    owner = _owner_header(token_factory, "inv-owner@example.com")
    customer = _customer_header(token_factory, "inv-customer@example.com")
    rid = _create_restaurant(client, owner, name="Inv Rest").json()["data"]["id"]

    res = client.post(
        "/orders",
        headers=customer,
        json={"restaurant_id": rid, "items": [{"menu_item_id": 99999, "quantity": 1}]},
    )
    assert res.status_code == 400
    assert res.json()["code"] == "INVALID_MENU_ITEMS"


def test_unavailable_menu_item_rejected_and_no_partial_order_persisted(client, token_factory):
    owner = _owner_header(token_factory, "unavail-owner@example.com")
    customer_email = "unavail-customer@example.com"
    customer = _customer_header(token_factory, customer_email)

    rid = _create_restaurant(client, owner, name="Unavail Rest").json()["data"]["id"]
    unavailable_id = _create_menu_item(client, owner, rid, "Hidden", "9.99", is_available=False).json()["data"]["id"]

    res = client.post(
        "/orders",
        headers=customer,
        json={"restaurant_id": rid, "items": [{"menu_item_id": unavailable_id, "quantity": 1}]},
    )
    assert res.status_code == 400
    assert res.json()["code"] == "MENU_ITEM_UNAVAILABLE"

    db = SessionLocal()
    try:
        count = db.query(Order).count()
        assert count == 0
    finally:
        db.close()


def test_order_visibility_customer_and_owner_and_denied_other_customer(client, token_factory):
    owner = _owner_header(token_factory, "vis-owner@example.com")
    customer1 = _customer_header(token_factory, "vis-cust1@example.com")
    customer2 = _customer_header(token_factory, "vis-cust2@example.com")

    rid = _create_restaurant(client, owner, name="Vis Rest").json()["data"]["id"]
    item = _create_menu_item(client, owner, rid, "Vis Item", "5.00").json()["data"]["id"]

    created = client.post(
        "/orders",
        headers=customer1,
        json={"restaurant_id": rid, "items": [{"menu_item_id": item, "quantity": 2}]},
    )
    assert created.status_code == 200
    order_id = created.json()["data"]["id"]

    mine = client.get("/orders/my", headers=customer1)
    assert mine.status_code == 200
    assert any(o["id"] == order_id for o in mine.json()["data"])

    owner_view = client.get(f"/orders/{order_id}", headers=owner)
    assert owner_view.status_code == 200
    assert owner_view.json()["data"]["id"] == order_id

    denied = client.get(f"/orders/{order_id}", headers=customer2)
    assert denied.status_code == 403
    assert denied.json()["code"] == "ORDER_ACCESS_DENIED"


def test_owner_orders_endpoint_lists_owned_restaurant_orders(client, token_factory):
    owner = _owner_header(token_factory, "ownorders-owner@example.com")
    customer = _customer_header(token_factory, "ownorders-customer@example.com")

    rid = _create_restaurant(client, owner, name="Owned Rest").json()["data"]["id"]
    item = _create_menu_item(client, owner, rid, "Owned Item", "7.00").json()["data"]["id"]

    place = client.post(
        "/orders",
        headers=customer,
        json={"restaurant_id": rid, "items": [{"menu_item_id": item, "quantity": 3}]},
    )
    assert place.status_code == 200
    oid = place.json()["data"]["id"]

    res = client.get("/owners/orders", headers=owner)
    assert res.status_code == 200
    assert any(o["id"] == oid for o in res.json()["data"])
