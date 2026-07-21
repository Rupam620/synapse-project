def test_owner_can_create_restaurant(client, token_factory):
    owner = token_factory(role="owner", full_name="Owner")
    r = client.post(
        "/restaurants",
        headers=owner["auth_header"],
        json={"name": "R1", "description": "D", "address": "A", "is_active": True},
    )
    assert r.status_code == 201


def test_public_can_list_restaurants(client):
    r = client.get("/restaurants")
    assert r.status_code == 200
    assert isinstance(r.json(), list)
