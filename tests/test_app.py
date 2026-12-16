def test_health(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_pages_are_served(client):
    for path in ("/", "/login.html", "/register.html", "/trips.html", "/trip.html"):
        response = client.get(path)
        assert response.status_code == 200, path
        assert "text/html" in response.headers["content-type"]


def test_unknown_api_route_uses_error_format(client):
    response = client.get("/api/nope")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_docs_are_available(client):
    assert client.get("/docs").status_code == 200
