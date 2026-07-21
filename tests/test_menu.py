def test_public_menu_reads_work(client):
    r = client.get("/restaurants/1/menu-items")
    assert r.status_code == 200
    assert isinstance(r.json(), list)
