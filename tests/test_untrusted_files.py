"""Files that lie about themselves: previews stay bounded and answer
with a plain error instead of falling over."""

import io
import time
import zipfile

from app.services import attachments, mesh_convert


def make_card(client):
    p = client.post("/api/projects", json={"name": "P"}).json()
    cols = client.get(f"/api/projects/{p['id']}/board").json()["columns"]
    return client.post(
        "/api/cards",
        json={"project_id": p["id"], "column_id": cols[0]["id"], "title": "A"},
    ).json()


def upload(client, card, name, body):
    resp = client.post(
        f"/api/cards/{card['id']}/attachments", files={"file": (name, body)}
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def zipped(members: dict) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in members.items():
            z.writestr(name, data)
    return buf.getvalue()


def test_word_file_that_unpacks_huge_is_not_read(client, monkeypatch):
    monkeypatch.setattr(attachments, "UNPACKED_CAP", 1024 * 1024)
    doc = "<w:p><w:t>" + "A" * (2 * 1024 * 1024) + "</w:t></w:p>"
    att = upload(client, make_card(client), "big.docx", zipped({"word/document.xml": doc}))
    pv = client.get(f"/api/attachments/{att['id']}/preview").json()
    assert pv["kind"] == "error"
    assert "unpacks to more" in pv["note"]


def test_spreadsheet_that_unpacks_huge_is_not_read(client, monkeypatch):
    monkeypatch.setattr(attachments, "UNPACKED_CAP", 1024 * 1024)
    body = zipped({"xl/sharedStrings.xml": "A" * (2 * 1024 * 1024)})
    att = upload(client, make_card(client), "big.xlsx", body)
    pv = client.get(f"/api/attachments/{att['id']}/preview").json()
    assert pv["kind"] == "error"
    assert "unpacks to more" in pv["note"]


def test_ordinary_word_file_still_previews(client):
    doc = "<w:p><w:r><w:t>Hello there</w:t></w:r></w:p>"
    att = upload(client, make_card(client), "note.docx", zipped({"word/document.xml": doc}))
    pv = client.get(f"/api/attachments/{att['id']}/preview").json()
    assert pv["kind"] == "text"
    assert pv["text"] == "Hello there"


def test_3mf_that_unpacks_huge_is_refused(client, monkeypatch):
    monkeypatch.setattr(mesh_convert, "MODEL_XML_CAP", 1024)
    body = zipped({"3D/3dmodel.model": "<model>" + " " * 4096 + "</model>"})
    att = upload(client, make_card(client), "plate.3mf", body)
    resp = client.get(f"/api/attachments/{att['id']}/as-stl")
    assert resp.status_code == 422
    assert "too large" in resp.json()["detail"]


def test_damaged_3mf_is_a_plain_error(client):
    """A mesh with no vertex list, and a vertex that is not a number."""
    for model in (
        "<model><resources><object id='1'><mesh><triangles/></mesh></object></resources></model>",
        "<model><resources><object id='1'><mesh><vertices><vertex x='abc' y='0' z='0'/>"
        "</vertices><triangles/></mesh></object></resources></model>",
    ):
        att = upload(client, make_card(client), "bad.3mf", zipped({"3D/3dmodel.model": model}))
        resp = client.get(f"/api/attachments/{att['id']}/as-stl")
        assert resp.status_code == 422, resp.text


def test_upload_over_the_limit_is_refused(client, monkeypatch):
    monkeypatch.setattr(attachments, "MAX_SIZE", 1000)
    card = make_card(client)
    resp = client.post(
        f"/api/cards/{card['id']}/attachments", files={"file": ("big.bin", b"x" * 5000)}
    )
    assert resp.status_code == 413
    assert client.get(f"/api/cards/{card['id']}/attachments").json() == []


def test_long_text_file_preview_reads_only_the_start(client):
    att = upload(client, make_card(client), "big.log", b"line\n" * 200_000)
    pv = client.get(f"/api/attachments/{att['id']}/preview").json()
    assert pv["kind"] == "text"
    assert pv["truncated"] is True
    assert len(pv["text"]) == attachments.TEXT_CAP


def test_embedded_image_scan_stays_quick_on_a_crafted_stream():
    """Thousands of things that look like bitmap headers and are not."""
    blob = b"\x28\x00\x00\x00" * 500_000
    started = time.monotonic()
    assert mesh_convert._image_from_bytes(blob) is None
    assert time.monotonic() - started < 5


def test_damaged_container_gives_no_preview_instead_of_an_error(tmp_path):
    bad = tmp_path / "part.sldprt"
    bad.write_bytes(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\xff" * 2000)
    assert mesh_convert.extract_embedded_preview(bad) is None
