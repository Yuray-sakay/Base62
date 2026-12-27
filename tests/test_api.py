import sqlite3

import pytest
from fastapi.testclient import TestClient

import main


def test_frontend_is_served(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert 'id="shorten-form"' in response.text
    assert 'id="lookup-form"' in response.text


@pytest.mark.parametrize("url", ["http://example.com/path", "https://example.com/path?a=1&b=2#section"])
def test_shorten_stores_url_and_row_id_code(client, database, url):
    response = client.post("/shorten", json={"url": url})
    assert response.status_code == 200
    assert response.json() == {"code": "1"}
    with sqlite3.connect(database) as connection:
        assert connection.execute("SELECT id, url, code FROM urls").fetchall() == [(1, url, "1")]


def test_codes_are_unique_and_cross_base62_boundary(client):
    codes = []
    for _ in range(63):
        response = client.post("/shorten", json={"url": "https://example.com"})
        assert response.status_code == 200
        codes.append(response.json()["code"])
    assert len(set(codes)) == 63
    assert codes[9] == "a"
    assert codes[35] == "A"
    assert codes[60:63] == ["Z", "10", "11"]


@pytest.mark.parametrize("body", [
    {}, {"url": None}, {"url": 42}, {"url": ""},
    {"url": "not a URL"}, {"url": "ftp://example.com"},
    {"url": "javascript:alert(1)"},
])
def test_shorten_rejects_invalid_body(client, database, body):
    assert client.post("/shorten", json=body).status_code == 422
    with sqlite3.connect(database) as connection:
        assert connection.execute("SELECT COUNT(*) FROM urls").fetchone()[0] == 0


def test_shorten_rejects_malformed_json(client):
    response = client.post("/shorten", content="{", headers={"Content-Type": "application/json"})
    assert response.status_code == 422


def test_shorten_requires_body(client):
    assert client.post("/shorten").status_code == 422


def test_redirect_preserves_original_url(client):
    url = "https://example.com/path?a=1&b=two#section"
    code = client.post("/shorten", json={"url": url}).json()["code"]
    response = client.get(f"/{code}", follow_redirects=False)
    assert response.status_code == 307
    assert response.headers["location"] == url


def test_lookup_returns_original_url_without_redirect(client):
    url = "https://example.com/path?a=1"
    code = client.post("/shorten", json={"url": url}).json()["code"]
    response = client.get(f"/lookup/{code}", follow_redirects=False)
    assert response.status_code == 200
    assert response.json() == {"url": url}
    assert "location" not in response.headers


@pytest.mark.parametrize("prefix", ["", "/lookup"])
@pytest.mark.parametrize("code", ["missing", "0", "invalid!"])
def test_unknown_codes_return_404(client, prefix, code):
    response = client.get(f"{prefix}/{code}", follow_redirects=False)
    assert response.status_code == 404
    assert response.json() == {"detail": "Short URL not found"}


def test_lookup_and_redirect_are_case_sensitive(client):
    for row_id in range(1, 37):
        response = client.post("/shorten", json={"url": f"https://example.com/{row_id}"})
        assert response.status_code == 200
    for code, row_id in [("a", 10), ("A", 36)]:
        expected = f"https://example.com/{row_id}"
        assert client.get(f"/lookup/{code}").json() == {"url": expected}
        assert client.get(f"/{code}", follow_redirects=False).headers["location"] == expected


def test_links_persist_after_application_restart(database):
    with TestClient(main.app) as first_client:
        response = first_client.post("/shorten", json={"url": "https://example.com"})
        assert response.json() == {"code": "1"}
    with TestClient(main.app) as second_client:
        assert second_client.get("/lookup/1").json() == {"url": "https://example.com/"}
        response = second_client.get("/1", follow_redirects=False)
        assert response.status_code == 307
        assert response.headers["location"] == "https://example.com/"
        response = second_client.post("/shorten", json={"url": "https://example.org"})
        assert response.json() == {"code": "2"}
