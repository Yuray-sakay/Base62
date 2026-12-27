import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

import main


def create_link(client, code=None, url="https://example.com/original"):
    body = {"url": url}
    if code is not None:
        body["custom_slug"] = code
    response = client.post("/shorten", json=body)
    assert response.status_code == 200
    code = response.json()["code"]
    return next(link for link in client.get("/analytics/links").json() if link["code"] == code)


def test_analytics_page_assets_and_empty_list(client):
    page = client.get("/analytics")
    assert page.status_code == 200
    assert 'id="links"' in page.text
    assert 'href="/"' in page.text
    assert 'href="/analytics"' in client.get("/").text
    for asset in ["style.css", "theme.js", "analytics.js"]:
        assert client.get(f"/analytics/assets/{asset}").status_code == 200
    response = client.get("/analytics/links")
    assert response.json() == []
    assert response.headers["cache-control"] == "no-store"


@pytest.mark.parametrize("code", [None, "my-link_v2"])
def test_only_successful_redirects_count(client, code):
    link = create_link(client, code)
    assert link["clicks"] == 0
    for _ in range(3):
        assert client.get(f"/lookup/{link['code']}").status_code == 200
        assert client.get("/analytics").status_code == 200
        assert client.get("/").status_code == 200
        assert client.get("/missing", follow_redirects=False).status_code == 404
        assert client.get("/lookup/missing").status_code == 404
    assert client.get("/analytics/links").json()[0]["clicks"] == 0
    for clicks in range(1, 4):
        response = client.get(f"/{link['code']}", follow_redirects=False)
        assert response.status_code == 307
        assert response.headers["location"] == link["url"]
        assert response.headers["cache-control"] == "no-store"
        assert client.get("/analytics/links").json()[0]["clicks"] == clicks


def test_ranked_by_clicks_with_stable_ties(client):
    first, second, third = [create_link(client, code) for code in ["first", "second", "third"]]
    for code in ["third", "second", "second"]:
        client.get(f"/{code}", follow_redirects=False)
    links = client.get("/analytics/links").json()
    assert [(row["id"], row["clicks"]) for row in links] == [(second["id"], 2), (third["id"], 1), (first["id"], 0)]
    client.get("/first", follow_redirects=False)
    assert [row["id"] for row in client.get("/analytics/links").json()] == [second["id"], first["id"], third["id"]]


def test_migration_preserves_existing_links_and_counts_across_restarts(database):
    with sqlite3.connect(database) as connection:
        connection.execute("CREATE TABLE urls (id INTEGER PRIMARY KEY AUTOINCREMENT, url TEXT NOT NULL, code TEXT UNIQUE)")
        connection.executemany("INSERT INTO urls (url, code) VALUES (?, ?)", [
            ("https://example.com/auto", "1"), ("https://example.com/custom", "legacy-link")
        ])
    for expected in [0, 1]:
        with TestClient(main.app) as client:
            links = client.get("/analytics/links").json()
            assert [(link["code"], link["clicks"]) for link in links] == [("1", expected), ("legacy-link", expected)]
            for link in links:
                assert client.get(f"/lookup/{link['code']}").json() == {"url": link["url"]}
                assert client.get(f"/{link['code']}", follow_redirects=False).status_code == 307
    with TestClient(main.app) as client:
        assert [link["clicks"] for link in client.get("/analytics/links").json()] == [2, 2]
        assert client.post("/shorten", json={"url": "https://example.org"}).json() == {"code": "3"}


def test_concurrent_redirects_do_not_lose_clicks(client):
    link = create_link(client)
    with ThreadPoolExecutor(max_workers=8) as pool:
        responses = list(pool.map(lambda _: client.get(f"/{link['code']}", follow_redirects=False), range(32)))
    assert all(response.status_code == 307 for response in responses)
    assert client.get("/analytics/links").json()[0]["clicks"] == 32


@pytest.mark.parametrize("changes", [
    {"url": "https://example.org/updated?a=1#section"},
    {"code": "Renamed-link_2"},
    {"url": "https://example.org/updated", "code": "new-code"},
    {"code": "1"},
])
def test_updates_preserve_id_and_clicks(client, changes):
    original = create_link(client)
    client.get("/1", follow_redirects=False)
    response = client.patch(f"/analytics/links/{original['id']}", json=changes)
    expected = {**original, **changes, "clicks": 1}
    assert response.status_code == 200
    assert response.json() == expected
    assert client.get(f"/lookup/{expected['code']}").json() == {"url": expected["url"]}
    redirect = client.get(f"/{expected['code']}", follow_redirects=False)
    assert redirect.headers["location"] == expected["url"]
    assert redirect.headers["cache-control"] == "no-store"
    assert client.get("/analytics/links").json() == [{**expected, "clicks": 2}]
    if expected["code"] != "1":
        assert client.get("/1", follow_redirects=False).status_code == 404
        assert client.get("/lookup/1").status_code == 404
        assert create_link(client, "1")["clicks"] == 0


@pytest.mark.parametrize("changes", [
    {}, {"url": None}, {"code": None}, {"url": ""}, {"url": "ftp://example.com"},
    {"url": "javascript:alert(1)"}, {"url": 42}, {"code": ""}, {"code": "with space"},
    {"code": "trailing\n"}, {"code": "a/b"}, {"code": "é"}, {"code": "x" * 65},
    {"code": 42}, {"code": "shorten"}, {"code": "lookup"}, {"code": "analytics"},
    {"code": "docs"}, {"code": "redoc"}, {"code": "openapi.json"},
    {"clicks": 100}, {"id": 5}, {"custom_slug": "wrong-field"},
])
def test_invalid_edits_leave_row_unchanged(client, changes):
    link = create_link(client, "original")
    response = client.patch(f"/analytics/links/{link['id']}", json=changes)
    assert response.status_code == 422
    assert client.get("/analytics/links").json() == [link]


def test_duplicate_rename_rolls_back_url_change(client):
    original = create_link(client, "original")
    taken = create_link(client, "taken")
    response = client.patch(f"/analytics/links/{original['id']}", json={"url": "https://example.org/changed", "code": "taken"})
    assert response.status_code == 409
    assert client.get("/analytics/links").json() == [original, taken]
    assert client.patch(f"/analytics/links/{original['id']}", json={"code": "Taken"}).status_code == 200


@pytest.mark.parametrize("code", [None, "reusable-link"])
def test_delete_and_reuse_starts_fresh_and_stale_id_cannot_modify_new_link(client, code):
    old = create_link(client, code)
    client.get(f"/{old['code']}", follow_redirects=False)
    response = client.delete(f"/analytics/links/{old['id']}")
    assert response.status_code == 204
    assert response.content == b""
    assert client.get("/analytics/links").json() == []
    assert client.get(f"/{old['code']}", follow_redirects=False).status_code == 404
    assert client.get(f"/lookup/{old['code']}").status_code == 404
    new = create_link(client, old["code"], "https://example.org/reused")
    assert new["id"] != old["id"]
    assert new["clicks"] == 0
    assert client.patch(f"/analytics/links/{old['id']}", json={"url": "https://example.net"}).status_code == 404
    assert client.delete(f"/analytics/links/{old['id']}").status_code == 404
    response = client.get(f"/{new['code']}", follow_redirects=False)
    assert response.headers["location"] == new["url"]
    assert response.headers["cache-control"] == "no-store"


def test_automatic_generation_can_use_deleted_custom_code(client):
    old = create_link(client, "2")
    client.delete(f"/analytics/links/{old['id']}")
    assert create_link(client)["code"] == "2"


def test_changes_and_deletion_persist(database):
    with TestClient(main.app) as client:
        keep = create_link(client, "keep")
        remove = create_link(client, "remove")
        client.get("/keep", follow_redirects=False)
        assert client.patch(f"/analytics/links/{keep['id']}", json={"url": "https://example.org/saved", "code": "saved"}).status_code == 200
        assert client.delete(f"/analytics/links/{remove['id']}").status_code == 204
    with TestClient(main.app) as client:
        assert client.get("/analytics/links").json() == [{"id": keep["id"], "code": "saved", "url": "https://example.org/saved", "clicks": 1}]
        assert client.get("/keep", follow_redirects=False).status_code == 404
        assert client.get("/remove", follow_redirects=False).status_code == 404


def test_editing_and_clicks_do_not_reset_each_other(client):
    link = create_link(client)

    def click_or_edit(index):
        if index % 2:
            return client.patch(f"/analytics/links/{link['id']}", json={"url": f"https://example.com/{index}"}).status_code
        return client.get(f"/{link['code']}", follow_redirects=False).status_code

    with ThreadPoolExecutor(max_workers=4) as pool:
        statuses = list(pool.map(click_or_edit, range(16)))
    assert statuses.count(307) == 8
    assert statuses.count(200) == 8
    assert client.get("/analytics/links").json()[0]["clicks"] == 8
