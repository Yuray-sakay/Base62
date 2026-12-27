import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

import main


@pytest.mark.parametrize("slug", ["launch", "My-Link_v2", "0", "-", "_", "a" * 64])
def test_custom_slug_creation_lookup_and_redirect(client, database, slug):
    url = "https://example.com/path?a=1&b=2#section"
    response = client.post("/shorten", json={"url": url, "custom_slug": slug})
    assert response.status_code == 200
    assert response.json() == {"code": slug}
    with sqlite3.connect(database) as connection:
        assert connection.execute("SELECT id, url, code FROM urls").fetchall() == [(1, url, slug)]
    lookup = client.get(f"/lookup/{slug}", follow_redirects=False)
    assert lookup.status_code == 200
    assert lookup.json() == {"url": url}
    assert "location" not in lookup.headers
    redirect = client.get(f"/{slug}", follow_redirects=False)
    assert redirect.status_code == 307
    assert redirect.headers["location"] == url


@pytest.mark.parametrize("extra", [{}, {"custom_slug": None}])
def test_omitted_or_null_slug_uses_row_id(client, extra):
    response = client.post("/shorten", json={"url": "https://example.com", **extra})
    assert response.status_code == 200
    assert response.json() == {"code": "1"}


@pytest.mark.parametrize("slug", [
    "", " ", " leading", "trailing ", "two words", "a\n", "a\r\n",
    "a/b", "a?b", "a#b", "a.b", "a%b", "é", "１", "a" * 65,
    123, True, [], {},
])
def test_invalid_slug_does_not_create_row(client, database, slug):
    response = client.post("/shorten", json={"url": "https://example.com", "custom_slug": slug})
    assert response.status_code == 422
    with sqlite3.connect(database) as connection:
        assert connection.execute("SELECT COUNT(*) FROM urls").fetchone()[0] == 0


@pytest.mark.parametrize("slug", ["shorten", "lookup", "docs", "redoc", "openapi.json", "analytics"])
def test_reserved_slug_is_rejected(client, database, slug):
    response = client.post("/shorten", json={"url": "https://example.com", "custom_slug": slug})
    assert response.status_code == 422
    with sqlite3.connect(database) as connection:
        assert connection.execute("SELECT COUNT(*) FROM urls").fetchone()[0] == 0


@pytest.mark.parametrize("custom_first", [True, False])
def test_duplicate_slug_does_not_overwrite_existing_link(client, database, custom_first):
    body = {"url": "https://example.com/original"}
    if custom_first:
        body["custom_slug"] = "my-link"
    code = client.post("/shorten", json=body).json()["code"]
    for url in [body["url"], "https://example.com/different"]:
        response = client.post("/shorten", json={"url": url, "custom_slug": code})
        assert response.status_code == 409
        assert response.json() == {"detail": "This short code is already taken"}
    assert client.get(f"/lookup/{code}").json() == {"url": body["url"]}
    with sqlite3.connect(database) as connection:
        assert connection.execute("SELECT COUNT(*) FROM urls").fetchone()[0] == 1
    # Rejected requests do not consume row IDs.
    assert client.post("/shorten", json={"url": "https://example.org"}).json() == {"code": "2"}


def test_custom_slugs_are_case_sensitive(client):
    for slug in ["My-Link", "my-link"]:
        url = f"https://example.com/{slug}"
        assert client.post("/shorten", json={"url": url, "custom_slug": slug}).status_code == 200
        assert client.get(f"/lookup/{slug}").json() == {"url": url}
    assert client.get("/lookup/MY-LINK").status_code == 404


def test_automatic_generation_skips_consecutive_claimed_codes(client, database):
    for slug in ["3", "4"]:
        assert client.post("/shorten", json={"url": f"https://example.com/{slug}", "custom_slug": slug}).status_code == 200
    response = client.post("/shorten", json={"url": "https://example.org/automatic"})
    assert response.status_code == 200
    assert response.json() == {"code": "5"}
    with sqlite3.connect(database) as connection:
        assert connection.execute("SELECT id, code FROM urls ORDER BY id").fetchall() == [(1, "3"), (2, "4"), (5, "5")]
    for slug in ["3", "4"]:
        assert client.get(f"/lookup/{slug}").json() == {"url": f"https://example.com/{slug}"}


@pytest.mark.parametrize("reserved", ["shorten", "lookup", "docs", "redoc", "analytics"])
def test_automatic_generation_skips_reserved_codes(client, database, reserved):
    client.post("/shorten", json={"url": "https://example.com"})
    reserved_id = main.base62_decode(reserved)
    with sqlite3.connect(database) as connection:
        connection.execute("UPDATE sqlite_sequence SET seq = ? WHERE name = 'urls'", (reserved_id - 1,))
    response = client.post("/shorten", json={"url": "https://example.org"})
    assert response.status_code == 200
    assert response.json() == {"code": main.base62_encode(reserved_id + 1)}
    with sqlite3.connect(database) as connection:
        assert connection.execute("SELECT COUNT(*) FROM urls").fetchone()[0] == 2
        assert connection.execute("SELECT 1 FROM urls WHERE code IS NULL").fetchone() is None


def test_custom_slug_persists_after_restart(database):
    with TestClient(main.app) as client:
        assert client.post("/shorten", json={"url": "https://example.com", "custom_slug": "saved-link"}).status_code == 200
    with TestClient(main.app) as client:
        assert client.get("/lookup/saved-link").json() == {"url": "https://example.com/"}
        assert client.get("/saved-link", follow_redirects=False).headers["location"] == "https://example.com/"
        assert client.post("/shorten", json={"url": "https://example.org", "custom_slug": "saved-link"}).status_code == 409


def test_concurrent_duplicate_requests_only_create_one_link(client, database):
    def create(index):
        return client.post("/shorten", json={"url": f"https://example.com/{index}", "custom_slug": "shared-link"})

    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(create, range(2)))
    assert sorted(response.status_code for response in responses) == [200, 409]
    with sqlite3.connect(database) as connection:
        rows = connection.execute("SELECT url, code FROM urls").fetchall()
    assert len(rows) == 1
    assert rows[0][1] == "shared-link"
    assert client.get("/lookup/shared-link").json() == {"url": rows[0][0]}
