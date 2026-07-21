def test_health_endpoint_exists_and_returns_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_openapi_and_docs_are_available(client):
    openapi = client.get("/openapi.json")
    assert openapi.status_code == 200
    data = openapi.json()
    assert "paths" in data

    docs = client.get("/docs")
    assert docs.status_code == 200


def test_app_title_is_set(client):
    openapi = client.get("/openapi.json")
    assert openapi.status_code == 200
    data = openapi.json()
    assert data.get("info", {}).get("title") == "Backend API"
