"""Odd input and edge cases: the answer is a plain refusal or the right
result, never a server error."""

import pathlib

import httpx
import pytest

from app import config
from app.services import auth, connectors, llm, store, users

APP = pathlib.Path(__file__).parent.parent / "service" / "app"


def lock(client):
    users.create_user("dan", "hunter2", "admin")
    config.save_settings({"display_token": "wall", "connector_token": "conn"})


def login(client, username, password):
    return client.post(
        "/login",
        data={"username": username, "password": password, "next": "/"},
        follow_redirects=False,
    )


def board(client, name="P", kind="board"):
    p = client.post("/api/projects", json={"name": name, "kind": kind}).json()
    cols = client.get(f"/api/projects/{p['id']}/board").json()["columns"]
    return p, cols


def card(client, p, col, title="A", **extra):
    resp = client.post(
        "/api/cards",
        json={"project_id": p["id"], "column_id": col["id"], "title": title, **extra},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


# ---- tokens and the request guard ----


def test_tokens_with_unusual_characters_are_simply_wrong(client):
    lock(client)
    assert client.get("/api/display", params={"token": "é"}).status_code == 401
    resp = client.post(
        "/api/connectors/claude-code",
        json={"machine": "m", "projects": []},
        headers={"X-Connector-Token": "é".encode("latin-1")},
    )
    assert resp.status_code == 401
    assert auth.same_secret("wall", "wall")
    assert not auth.same_secret("wall", "")
    assert not auth.same_secret(None, "wall")


def test_only_the_real_sign_in_pages_are_open(client):
    lock(client)
    for path in ("/loginx", "/healthz", "/login-as/admin"):
        resp = client.get(path, follow_redirects=False)
        assert resp.status_code == 303, path
        assert resp.headers["location"].startswith("/login?next=")
    assert client.get("/login").status_code == 200
    assert client.get("/health").status_code == 200


def test_viewer_can_use_the_sign_in_form(client):
    lock(client)
    users.create_user("gran", "looking", "viewer")
    assert login(client, "gran", "looking").status_code == 303
    # Signed in as a viewer, switching to another account still works.
    assert login(client, "dan", "hunter2").status_code == 303


def test_every_answer_carries_the_basic_headers(client):
    lock(client)
    for resp in (
        client.get("/health"),
        client.get("/api/projects"),  # 401
        client.get("/login"),
    ):
        assert resp.headers["x-content-type-options"] == "nosniff"
        assert resp.headers["referrer-policy"] == "same-origin"


def test_empty_session_key_file_is_replaced(temp_data_dir):
    (temp_data_dir / "secret_key").write_text("")
    auth._secret_cache.clear()
    assert len(auth._secret_key()) == 64
    assert len((temp_data_dir / "secret_key").read_text()) == 64
    auth._secret_cache.clear()


# ---- reports from the connector ----


def test_connector_report_with_wrong_shapes_is_cleaned_not_refused():
    snap = connectors.store_snapshot(
        "box",
        [
            {"path": "/r/a", "sessions": 5, "beads": {"in_progress_titles": {"a": 1}}},
            {"path": "/r/b", "sessions": [{"state": "working", "age_seconds": float("inf")}]},
            "not a project",
        ],
    )
    assert [p["path"] for p in snap["projects"]] == ["/r/a", "/r/b"]
    assert snap["projects"][0]["sessions"] == []
    assert snap["projects"][0]["beads"]["in_progress_titles"] == []
    assert snap["projects"][1]["sessions"][0]["age_seconds"] == 0


def test_connector_report_is_capped():
    many = [{"path": f"/r/{i}"} for i in range(connectors.PROJECT_CAP + 50)]
    assert len(connectors.store_snapshot("box", many)["projects"]) == connectors.PROJECT_CAP


# ---- notifications and AI replies ----


def test_marking_too_many_notifications_at_once_is_refused(client):
    lock(client)
    login(client, "dan", "hunter2")
    resp = client.post("/api/notifications/read", json={"ids": list(range(40_000))})
    assert resp.status_code == 422
    assert client.post("/api/notifications/read", json={"ids": [1, 2, 3]}).status_code == 200


def test_ai_reply_that_is_not_json_is_a_readable_error(monkeypatch):
    def fake_post(url, **kwargs):
        return httpx.Response(200, text="<html>hello</html>", request=httpx.Request("POST", url))

    monkeypatch.setattr(llm.httpx, "post", fake_post)
    with pytest.raises(llm.LLMError):
        llm.complete("hi", {"llm_provider": "ollama", "ollama_url": "http://x", "llm_model": ""})


# ---- cards ----


def test_new_card_needs_a_column_from_its_own_project(client):
    p1, cols1 = board(client, "One")
    p2, cols2 = board(client, "Two")
    foreign = client.post(
        "/api/cards",
        json={"project_id": p1["id"], "column_id": cols2[0]["id"], "title": "x"},
    )
    assert foreign.status_code == 422
    missing = client.post(
        "/api/cards", json={"project_id": p1["id"], "column_id": 424242, "title": "x"}
    )
    assert missing.status_code == 422
    assert store.list_cards(p1["id"]) == [] and store.list_cards(p2["id"]) == []


@pytest.mark.parametrize(
    "field", ["title", "description", "labels", "priority", "due_date", "recur_days"]
)
def test_null_in_a_card_update_leaves_the_field_alone(client, field):
    p, cols = board(client)
    c = card(client, p, cols[0], "Keep me", description="d", labels="x", due_date="2026-12-20")
    resp = client.patch(f"/api/cards/{c['id']}", json={field: None})
    assert resp.status_code == 200, resp.text
    assert resp.json()[field] == c[field]


def test_moving_a_subtask_answers_with_where_it_went(client):
    p, cols = board(client)
    done = next(c for c in cols if c["is_done"])
    parent = card(client, p, cols[0], "Parent")
    sub = client.post(f"/api/cards/{parent['id']}/subtasks", json={"title": "Step"}).json()
    moved = client.post(
        f"/api/cards/{sub['id']}/move", json={"column_id": done["id"], "position": 0}
    )
    assert moved.status_code == 200
    assert moved.json()["column_id"] == done["id"]
    actions = [e["kind"] for e in client.get(f"/api/cards/{sub['id']}/events").json()]
    assert "moved" in actions


def test_drop_position_ignores_archived_cards(client):
    p, cols = board(client)
    col, other = cols[0], cols[1]
    a = card(client, p, col, "A")
    b = card(client, p, col, "B")
    c = card(client, p, col, "C")
    d = card(client, p, col, "D")
    x = card(client, p, other, "X")
    for hidden in (a, b):
        client.patch(f"/api/cards/{hidden['id']}", json={"archived": True})
    # The board shows C, D; dropping X between them is index 1.
    client.post(f"/api/cards/{x['id']}/move", json={"column_id": col["id"], "position": 1})
    shown = [k["title"] for k in store.list_cards(p["id"]) if k["column_id"] == col["id"]]
    assert shown == ["C", "X", "D"]
    assert d["id"]  # quiet the linter about the unused name


def test_search_takes_percent_and_underscore_literally(client):
    p, cols = board(client)
    card(client, p, cols[0], "Save 50% on filament")
    card(client, p, cols[0], "Order snake_case stickers")
    card(client, p, cols[0], "Unrelated")
    titles = lambda q: [c["title"] for c in client.get("/api/search", params={"q": q}).json()]
    assert titles("%") == ["Save 50% on filament"]
    assert titles("_") == ["Order snake_case stickers"]
    assert len(titles("e")) == 3


# ---- backup and restore ----


def test_restore_keeps_project_description_and_kind(client):
    p, _ = board(client, "Groceries", kind="list")
    store.set_project_description(p["id"], "Weekly shop")
    backup = client.get("/api/export").json()
    resp = client.post("/api/import", json={**backup, "confirm": True})
    assert resp.status_code == 200, resp.text
    restored = store.get_project(p["id"])
    assert restored["description"] == "Weekly shop"
    assert restored["kind"] == "list"


@pytest.mark.parametrize(
    "broken",
    [
        {"cards": [{"title": "no project or column"}]},
        {"columns": ["not a row"]},
        {"cards": [{"project_id": 999, "column_id": 999, "title": "dangling"}]},
        {"projects": [{"id": 1, "name": "A"}, {"id": 1, "name": "A again"}]},
    ],
)
def test_damaged_backup_is_refused_and_changes_nothing(client, broken):
    p, cols = board(client, "Keep")
    card(client, p, cols[0], "Still here")
    resp = client.post("/api/import", json={"confirm": True, **broken})
    assert resp.status_code == 422
    assert "nothing was changed" in resp.json()["detail"]
    assert [c["title"] for c in store.list_cards(p["id"])] == ["Still here"]


def test_trello_file_with_wrong_shapes_is_refused_plainly(client):
    resp = client.post(
        "/api/import/trello",
        json={"lists": [{"id": {"a": 1}, "name": "L"}], "cards": [{"idList": ["x"], "name": "c"}]},
    )
    assert resp.status_code == 422


# ---- wall displays ----


@pytest.mark.parametrize("page", ["/kiosk", "/display"])
def test_display_scale_is_a_number_or_the_default(client, page):
    evil = client.get(page, params={"scale": "1);} body{background:url(//x.test/a)} .x{y:calc(1"}).text
    assert "x.test" not in evil
    assert "vh * 1)" in evil
    assert "vh * 1.5)" in client.get(page, params={"scale": "1.5"}).text
    for junk in ("nan", "inf", "-3", "1e9", ""):
        assert "vh * 1)" in client.get(page, params={"scale": junk}).text


# ---- the pages' own escaping ----


@pytest.mark.parametrize(
    "path",
    [
        "static/js/board.js",
        "static/js/calendar.js",
        "static/js/dashboard-claude.js",
        "templates/kiosk.html",
        "templates/display.html",
    ],
)
def test_page_escape_helpers_cover_quotes(path):
    """These helpers feed values into quoted attributes as well as text,
    so they have to escape quotes too, which a textContent round trip
    does not."""
    source = (APP / path).read_text()
    start = source.index("function esc(")
    helper = source[start : start + 400]
    assert "&quot;" in helper and "&#39;" in helper and "&amp;" in helper
    assert "innerHTML" not in helper
