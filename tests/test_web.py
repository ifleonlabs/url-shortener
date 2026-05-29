"""API + redirect tests for the FastAPI layer."""

from __future__ import annotations


def test_index_served(client):
    res = client.get("/")
    assert res.status_code == 200
    assert "shortlink" in res.text.lower()


def test_create_and_list(client):
    res = client.post("/api/links", json={"url": "https://example.com/x"})
    assert res.status_code == 201
    body = res.json()
    assert body["code"]
    assert body["short_url"].endswith("/" + body["code"])
    assert body["clicks"] == 0

    res = client.get("/api/links")
    assert res.status_code == 200
    assert len(res.json()) == 1


def test_create_custom_alias(client):
    res = client.post("/api/links", json={"url": "https://example.com", "alias": "cool"})
    assert res.status_code == 201
    assert res.json()["code"] == "cool"


def test_create_invalid_url_400(client):
    res = client.post("/api/links", json={"url": "ftp://nope.com"})
    assert res.status_code == 400


def test_create_reserved_alias_400(client):
    res = client.post("/api/links", json={"url": "https://a.com", "alias": "docs"})
    assert res.status_code == 400


def test_redirect_and_click_counting(client):
    code = client.post("/api/links", json={"url": "https://example.com/dest"}).json()["code"]

    res = client.get(f"/{code}", follow_redirects=False)
    assert res.status_code == 307
    assert res.headers["location"] == "https://example.com/dest"

    # The click should now be reflected in the info endpoint.
    info = client.get(f"/api/links/{code}").json()
    assert info["clicks"] == 1
    assert info["last_clicked"] is not None


def test_redirect_unknown_code_404(client):
    assert client.get("/nope", follow_redirects=False).status_code == 404


def test_reserved_code_not_redirected(client):
    # 'docs' is reserved; hitting it should not be treated as a short code.
    # (FastAPI's Swagger UI lives there and returns 200.)
    assert client.get("/docs").status_code == 200


def test_info_unknown_404(client):
    assert client.get("/api/links/missing").status_code == 404


def test_delete(client):
    code = client.post("/api/links", json={"url": "https://a.com"}).json()["code"]
    assert client.delete(f"/api/links/{code}").status_code == 204
    assert client.delete(f"/api/links/{code}").status_code == 404
