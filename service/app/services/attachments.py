"""Card attachments: any file, dragged onto a card, previewed in place.

Files live under data_dir/attachments as <uuid>.<ext> with the original
name kept in the database, so nothing user-controlled touches the
filesystem path. Previews are parsed server-side where a plain browser
cannot do it (CSV, Excel, Word); images, PDF, STL, and STEP go to the
browser raw, which renders them natively (STL through our own little
viewer, STEP tessellated in the browser by the vendored occt-import-js).
"""

import csv
import io
import re
import uuid
import zipfile
from pathlib import Path

from .. import config, database

MAX_SIZE = 100 * 1024 * 1024  # 100 MB, generous for meshes and archives

# The most a document may unpack to before SQ will read it for a preview.
# Office files and 3MF models are zips, and a small one can claim to hold
# gigabytes.
UNPACKED_CAP = 200 * 1024 * 1024

TABLE_ROW_CAP = 200
TABLE_COL_CAP = 30
TEXT_CAP = 60_000

TEXT_EXTS = {
    "txt", "md", "log", "json", "yaml", "yml", "toml", "ini", "py", "js",
    "html", "css", "sh", "c", "cpp", "h", "ino", "gcode", "scad", "xml",
}
IMAGE_EXTS = {"png", "jpg", "jpeg", "gif", "webp", "svg", "bmp"}
VIDEO_EXTS = {"mp4", "webm", "mov", "m4v"}
AUDIO_EXTS = {"mp3", "wav", "ogg", "flac", "m4a"}
CONVERTIBLE_MESH_EXTS = {"3mf", "obj"}
SOLIDWORKS_EXTS = {"sldprt", "sldasm", "slddrw", "eprt", "easm"}
VISIO_EXTS = {"vsd", "vsdx"}
EMBEDDED_PREVIEW_EXTS = SOLIDWORKS_EXTS | VISIO_EXTS
SOLIDWORKS_NOTE = (
    "SolidWorks files are proprietary, so this is the preview image saved"
    " inside the file (the same one Windows Explorer shows), not live"
    " geometry. Export STEP or STL for a full 3D preview."
)
SOLIDWORKS_NO_PREVIEW_NOTE = (
    "This SolidWorks file carries no embedded preview image (the Save"
    " preview picture option was off when it was saved). Export STEP for"
    " exchange or STL for an in-browser 3D preview."
)
VISIO_NOTE = (
    "Visio diagrams are proprietary, so this is the preview image saved"
    " inside the file. Export PDF from Visio for the full drawing."
)
VISIO_NO_PREVIEW_NOTE = (
    "This Visio file carries no embedded preview image. Export PDF from"
    " Visio for a full preview."
)
DIPTRACE_NOTE = (
    "DipTrace files have no preview SQ can read. Export a PDF or Gerber"
    " set from DipTrace and attach it alongside."
)


def _dir() -> Path:
    d = config.DATA_DIR / "attachments"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _ext(filename: str) -> str:
    return filename.rsplit(".", 1)[-1].lower() if "." in filename else ""


def save(card_id: int, filename: str, data: bytes) -> dict:
    filename = (filename or "file").strip().replace("\\", "/").split("/")[-1][:200]
    if not data:
        raise ValueError("the file is empty")
    if len(data) > MAX_SIZE:
        raise ValueError("files top out at 100 MB")
    ext = re.sub(r"[^a-z0-9]", "", _ext(filename))[:10]
    stored = f"{uuid.uuid4().hex}{'.' + ext if ext else ''}"
    (_dir() / stored).write_bytes(data)
    with database.connect() as conn:
        cur = conn.execute(
            "INSERT INTO attachments (card_id, filename, stored, size)"
            " VALUES (?, ?, ?, ?)",
            (card_id, filename, stored, len(data)),
        )
        row = conn.execute(
            "SELECT * FROM attachments WHERE id = ?", (cur.lastrowid,)
        ).fetchone()
    return dict(row)


def list_for_card(card_id: int) -> list[dict]:
    with database.connect() as conn:
        return [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM attachments WHERE card_id = ? ORDER BY id",
                (card_id,),
            )
        ]


def get(attachment_id: int) -> dict | None:
    with database.connect() as conn:
        row = conn.execute(
            "SELECT * FROM attachments WHERE id = ?", (attachment_id,)
        ).fetchone()
    return dict(row) if row else None


def path_for(att: dict) -> Path:
    return _dir() / att["stored"]


def delete(attachment_id: int) -> bool:
    att = get(attachment_id)
    if not att:
        return False
    with database.connect() as conn:
        conn.execute("DELETE FROM attachments WHERE id = ?", (attachment_id,))
    try:
        path_for(att).unlink()
    except OSError:
        pass
    return True


def delete_files_for_card(card_id: int) -> None:
    """Remove stored files before a card row (and its cascade) goes."""
    for att in list_for_card(card_id):
        try:
            path_for(att).unlink()
        except OSError:
            pass


def delete_files_for_project(project_id: int) -> None:
    with database.connect() as conn:
        rows = conn.execute(
            "SELECT attachments.stored FROM attachments"
            " JOIN cards ON cards.id = attachments.card_id"
            " WHERE cards.project_id = ?",
            (project_id,),
        ).fetchall()
    for r in rows:
        try:
            (_dir() / r["stored"]).unlink()
        except OSError:
            pass


def counts_by_card(project_id: int) -> dict[int, int]:
    with database.connect() as conn:
        return {
            r["card_id"]: r["n"]
            for r in conn.execute(
                "SELECT card_id, COUNT(*) AS n FROM attachments"
                " JOIN cards ON cards.id = attachments.card_id"
                " WHERE cards.project_id = ? GROUP BY card_id",
                (project_id,),
            )
        }


# ---- preview ----

def preview(att: dict) -> dict:
    """What the browser should render for this attachment."""
    ext = _ext(att["filename"])
    url = f"/api/attachments/{att['id']}/file"
    base = {"name": att["filename"], "size": att["size"]}
    try:
        if ext == "csv":
            return {**base, **_preview_csv(path_for(att))}
        if ext == "xlsx":
            return {**base, **_preview_xlsx(path_for(att))}
        if ext == "docx":
            return {**base, **_preview_docx(path_for(att))}
        if ext in TEXT_EXTS:
            return {**base, **_preview_text(path_for(att))}
    except Exception as exc:
        return {**base, "kind": "error", "note": f"could not parse this file: {exc}"}
    if ext in IMAGE_EXTS:
        return {**base, "kind": "image", "url": url}
    if ext == "pdf":
        return {**base, "kind": "pdf", "url": url}
    if ext in VIDEO_EXTS:
        return {**base, "kind": "video", "url": url}
    if ext in AUDIO_EXTS:
        return {**base, "kind": "audio", "url": url}
    if ext == "stl":
        return {**base, "kind": "stl", "url": url}
    if ext in CONVERTIBLE_MESH_EXTS:
        return {
            **base,
            "kind": "stl",
            "url": f"/api/attachments/{att['id']}/as-stl",
            "converted_from": ext,
        }
    if ext in ("step", "stp"):
        return {**base, "kind": "step", "url": url, "format": "step"}
    if ext in ("iges", "igs"):
        return {**base, "kind": "step", "url": url, "format": "iges"}
    if ext == "zip":
        return {**base, **_preview_zip(path_for(att))}
    if ext == "ai":
        # Illustrator files saved with PDF compatibility are PDFs.
        head = _head(path_for(att))
        if b"%PDF" in head:
            return {
                **base,
                "kind": "pdf",
                "url": f"/api/attachments/{att['id']}/file-as-pdf",
            }
        return {
            **base,
            "kind": "binary",
            "note": "This Illustrator file was saved without PDF compatibility;"
            " re-save it with that option on and it previews here.",
        }
    if ext == "dip":
        return {**base, "kind": "model-unsupported", "note": DIPTRACE_NOTE}
    if ext in EMBEDDED_PREVIEW_EXTS:
        from . import mesh_convert

        head = _head(path_for(att))
        # Vendor sites hand out STEP files wearing SolidWorks extensions
        # (McMaster and friends); those get the real 3D viewer.
        if head.lstrip()[:10].upper().startswith(b"ISO-10303"):
            return {**base, "kind": "step", "url": url, "format": "step"}
        solidworks = ext in SOLIDWORKS_EXTS
        found = mesh_convert.extract_embedded_preview(path_for(att))
        if found:
            return {
                **base,
                "kind": "image",
                "url": f"/api/attachments/{att['id']}/embedded-preview",
                "note": SOLIDWORKS_NOTE if solidworks else VISIO_NOTE,
            }
        if solidworks and not head.startswith(b"\xd0\xcf\x11\xe0"):
            return {
                **base,
                "kind": "model-unsupported",
                "note": "This file uses the newer SolidWorks format, which keeps"
                " its preview in a sealed container SQ cannot read yet."
                " Export STEP for exchange or STL for an in-browser 3D preview.",
            }
        return {
            **base,
            "kind": "model-unsupported",
            "note": SOLIDWORKS_NO_PREVIEW_NOTE if solidworks else VISIO_NO_PREVIEW_NOTE,
        }
    return {**base, "kind": "binary", "note": "no preview for this type; download to open it"}


def _head(path: Path, size: int = 4096) -> bytes:
    try:
        with open(path, "rb") as f:
            return f.read(size)
    except OSError:
        return b""


def check_unpacked_size(z: zipfile.ZipFile) -> None:
    """Refuse an archive that would unpack to more than the cap. zipfile
    holds each member to its declared size, so the declared sizes are a
    true upper bound."""
    if sum(i.file_size for i in z.infolist()) > UNPACKED_CAP:
        raise ValueError("it unpacks to more than SQ will read for a preview")


def _preview_zip(path: Path) -> dict:
    """What is inside an archive, as a table."""
    try:
        with zipfile.ZipFile(path) as z:
            infos = z.infolist()
    except zipfile.BadZipFile:
        return {"kind": "error", "note": "this zip could not be read"}
    rows = [
        [i.filename, f"{i.file_size:,}", f"{i.compress_size:,}"]
        for i in infos[:TABLE_ROW_CAP]
        if not i.is_dir()
    ]
    return {
        "kind": "table",
        "columns": ["file", "size (bytes)", "compressed"],
        "rows": rows,
        "truncated": len(infos) > TABLE_ROW_CAP,
    }


def _preview_csv(path: Path) -> dict:
    rows = []
    truncated = False
    with open(path, "r", errors="replace", newline="") as f:
        sample = f.read(4096)
        f.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
        except csv.Error:
            dialect = csv.excel
        for i, row in enumerate(csv.reader(f, dialect)):
            if i >= TABLE_ROW_CAP:
                truncated = True
                break
            rows.append([str(c) for c in row[:TABLE_COL_CAP]])
    columns = rows[0] if rows else []
    return {"kind": "table", "columns": columns, "rows": rows[1:], "truncated": truncated}


def _preview_xlsx(path: Path) -> dict:
    import openpyxl

    with zipfile.ZipFile(path) as z:
        check_unpacked_size(z)
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb[wb.sheetnames[0]]
    rows = []
    truncated = False
    for i, row in enumerate(ws.iter_rows(values_only=True)):
        if i >= TABLE_ROW_CAP:
            truncated = True
            break
        rows.append(["" if c is None else str(c) for c in row[:TABLE_COL_CAP]])
    wb.close()
    columns = rows[0] if rows else []
    return {
        "kind": "table",
        "columns": columns,
        "rows": rows[1:],
        "truncated": truncated,
        "sheet": wb.sheetnames[0],
        "sheets": wb.sheetnames,
    }


def _preview_docx(path: Path) -> dict:
    """Word text without python-docx: a .docx is a zip; paragraphs are
    w:p elements in word/document.xml."""
    with zipfile.ZipFile(path) as z:
        check_unpacked_size(z)
        xml = z.read("word/document.xml").decode("utf-8", errors="replace")
    paragraphs = []
    for p in re.findall(r"<w:p[ >].*?</w:p>", xml, re.DOTALL):
        text = "".join(re.findall(r"<w:t[^>]*>(.*?)</w:t>", p, re.DOTALL))
        text = (
            text.replace("&amp;", "&").replace("&lt;", "<")
            .replace("&gt;", ">").replace("&quot;", '"').replace("&apos;", "'")
        )
        paragraphs.append(text)
    text = "\n\n".join(p for p in paragraphs if p.strip())
    truncated = len(text) > TEXT_CAP
    return {"kind": "text", "text": text[:TEXT_CAP], "truncated": truncated}


def _preview_text(path: Path) -> dict:
    # Characters can take up to four bytes each, so read that much and no more.
    with open(path, "rb") as f:
        data = f.read(TEXT_CAP * 4 + 1)
    text = data.decode("utf-8", errors="replace")
    return {"kind": "text", "text": text[:TEXT_CAP], "truncated": len(text) > TEXT_CAP}
