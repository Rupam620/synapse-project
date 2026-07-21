def _collect_paths(app):
    paths = []
    for route in app.routes:
        if hasattr(route, "path"):
            paths.append(route.path)
        elif hasattr(route, "original_router"):
            for nested in getattr(route.original_router, "routes", []):
                if hasattr(nested, "path"):
                    paths.append(nested.path)
    return set(paths)


def test_health_endpoint(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_openapi_and_docs_available(client):
    o = client.get("/openapi.json")
    assert o.status_code == 200
    body = o.json()
    assert body["info"]["title"] == "Backend API"
    assert "paths" in body

    d = client.get("/docs")
    assert d.status_code == 200
    assert "text/html" in d.headers.get("content-type", "")


def test_required_paths_registered(app):
    app_paths = _collect_paths(app)
    required = {
        "/auth/register",
        "/auth/login",
        "/auth/me",
        "/restaurants",
        "/restaurants/{restaurant_id}",
        "/restaurants/{restaurant_id}/menu-items",
        "/menu-items/{menu_item_id}",
        "/orders",
        "/orders/my",
        "/orders/{order_id}",
        "/owners/orders",
    }
    missing = required - app_paths
    assert not missing, f"Missing required routes: {sorted(missing)}"
