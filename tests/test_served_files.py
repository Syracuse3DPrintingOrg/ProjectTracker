"""How uploaded files are handed back to a browser."""

import pytest


def make_card(client):
    p = client.post("/api/projects", json={"name": "P"}).json()
    cols = client.get(f"/api/projects/{p['id']}/board").json()["columns"]
    return client.post(
        "/api/cards",
        json={"project_id": p["id"], "column_id": cols[0]["id"], "title": "A"},
    ).json()


def serve(client, card, name, body):
    att = client.post(
        f"/api/cards/{card['id']}/attachments", files={"file": (name, body)}
    ).json()
    return client.get(f"/api/attachments/{att['id']}/file")


@pytest.mark.parametrize(
    "name",
    ["page.html", "page.HTM", "drawing.svg", "page.xhtml", "feed.xml", "noext", "a.js"],
)
def test_active_content_downloads_instead_of_rendering(client, name):
    resp = serve(client, make_card(client), name, b"<script>1</script>")
    assert resp.status_code == 200
    assert resp.headers["content-disposition"].startswith("attachment;")
    assert resp.headers["x-content-type-options"] == "nosniff"
    assert "sandbox" in resp.headers["content-security-policy"]


@pytest.mark.parametrize("name", ["scan.pdf", "photo.png", "photo.JPG", "clip.mp4", "notes.txt"])
def test_safe_types_still_open_in_place(client, name):
    resp = serve(client, make_card(client), name, b"%PDF-1.4 not really")
    assert resp.status_code == 200
    assert resp.headers["content-disposition"].startswith("inline;")
    assert resp.headers["x-content-type-options"] == "nosniff"


def test_download_keeps_the_original_name(client):
    resp = serve(client, make_card(client), "résumé final.html", b"<p>hi</p>")
    assert "filename*=UTF-8''r%C3%A9sum%C3%A9%20final.html" in resp.headers["content-disposition"]
