"""Web-Server 1.0.67: dieselben Funktionen wie die Desktop-App (Prueftypen, Projektmodus, Datenlink, 2TAG, Multi-Tag,
Viewer-Ausgaben). Gemeinsame Einstellungen werden nur gelesen."""
from __future__ import annotations

import io
import json
import zipfile
from urllib.parse import quote

import pytest

from p3d_pdfreader import paths
from p3d_pdfreader.core import project_store, tables, tag_edit, type_filter
from p3d_pdfreader.core.data_link import DataLink, ImportTable
from p3d_pdfreader.core.extract import read_pdf
from p3d_pdfreader.core.patterns import load
from p3d_pdfreader.core.project_defs import ProjectDB
from test_extract import SAMPLE, needs_sample
from test_web import Client, server  # noqa: F401 - Fixture


def call(client: Client, path: str, payload=None, **view):
    headers = {"Content-Type": "application/json", "X-View": quote(json.dumps(view))}
    data = None if payload is None else json.dumps(payload).encode()
    _status, head, body = client.req(path, data, headers)
    return head, body


def get(client: Client, path: str, payload=None, **view):
    return json.loads(call(client, path, payload, **view)[1])


@pytest.fixture(autouse=True)
def reset_rules():
    yield
    tag_edit.RULE.clear()


def configure(**state) -> dict:
    """Importliste mit „?“-Eintrag und Datenlinks wie von der Desktop-App gespeichert."""
    result = read_pdf(SAMPLE, load(paths.patterns_file()), False)
    tags = [t for t in result.tags if t.type != "Zeichnungsverweis" and any(c.isdigit() for c in t.tag)]
    first, second = tags[0], tags[1]
    drawing = result.drawing_no or result.name
    rows = [[drawing, first.tag, "A"], ["ANDERE-001", first.tag + "?", "B"], [drawing, "ZZ-999", "C"]]
    config = paths.config_dir()
    ImportTable(source="liste.xlsx", headers=["PID", "Tag", "Info"], rows=rows, link1="PID", link2="Tag").save(config)
    data = {"data_link_fields": {"files": "Zeichnungsnr." if result.drawing_no else "PDF", "tags": "Tag"}, **state}
    (config / "state.json").write_text(json.dumps(data), encoding="utf-8")
    return {"result": result, "first": first, "second": second, "drawing": drawing}


def snapshot() -> dict:
    return {p.name: p.read_bytes() for p in paths.config_dir().iterdir() if p.name != "tag_patterns.json"}


@needs_sample
def test_check_types_are_per_browser(server):  # noqa: F811
    a, b = Client(server[0]), Client(server[0])
    fa, fb = a.upload(SAMPLE)["id"], b.upload(SAMPLE)["id"]
    kind = get(a, f"/api/files/{fa}/tags")[0]["type"]
    types = {t["type"]: t for t in get(a, "/api/types")}
    assert types[kind]["tags"] > 0
    assert all(t["type"] != kind for t in get(a, f"/api/files/{fa}/tags", exclude=[kind]))
    assert all(t["type"] != kind for t in get(a, "/api/tags", exclude=[kind]))
    assert any(t["type"] == kind for t in get(b, f"/api/files/{fb}/tags"))
    assert not type_filter.excluded()                         # nichts bleibt prozessweit haengen
    _h, body = call(a, "/api/export", {"format": "csv"}, exclude=[kind])
    csv = zipfile.ZipFile(io.BytesIO(body))
    name = next(n for n in csv.namelist() if not n.endswith("_Dateien.csv"))
    assert not any(f";{kind};" in line for line in csv.read(name).decode("utf-8-sig").splitlines())


@needs_sample
def test_removed_tags_and_tag_edit(server):  # noqa: F811
    c = Client(server[0])
    fid = c.upload(SAMPLE)["id"]
    tags = get(c, f"/api/files/{fid}/tags")
    pair = [tags[0]["type"], tags[0]["tag"]]
    assert get(c, "/api/remove", {"id": fid, "pairs": [pair]})["changed"] == 1
    assert all([t["type"], t["tag"]] != pair for t in get(c, f"/api/files/{fid}/tags"))
    shown = get(c, f"/api/files/{fid}/tags", removed=True)
    assert any(t.get("removed") and [t["type"], t["tag"]] == pair for t in shown)
    assert get(c, "/api/remove", {"id": fid, "pairs": [pair], "removed": False})["changed"] == 1
    (paths.config_dir() / "state.json").write_text(json.dumps({"tag_edit": {"find": "-", "to": ""}}), encoding="utf-8")
    edited = [t for t in get(c, f"/api/files/{fid}/tags") if "-" in t["tag"]]
    assert edited and all(t["shown"] == t["tag"].replace("-", "") for t in edited)
    assert get(c, "/api/info")["tag_edit"]


@needs_sample
def test_data_link_two_tag_multitag_like_desktop(server):  # noqa: F811
    c = Client(server[0])
    fid = c.upload(SAMPLE)["id"]
    ctx = configure()
    first = ctx["first"]
    before = snapshot()
    info = get(c, "/api/info")
    assert info["link"]["linked"] and info["link"]["columns"][0] == "Treffer"
    rows = get(c, f"/api/files/{fid}/tags", join="both", two_tag=True)
    result = ctx["result"]
    fields = json.loads((paths.config_dir() / "state.json").read_text(encoding="utf-8"))["data_link_fields"]
    link = DataLink(ImportTable.load(paths.config_dir()), fields, True)
    base = tables.base_rows(result, result.tags, None, None, False, link, fields)
    expected = tables.joined_rows(result, base, link, fields, "both")
    assert [r["tag"] for r in rows] == [row[1] for _i, row, _h in expected]
    assert [r["imp"][0] for r in rows] == [len(h) for _i, _row, h in expected]
    assert any(r.get("na") for r in rows)                      # ZZ-999 fehlt im PDF
    hit = next(r for r in rows if r["tag"] == first.tag)
    assert hit["multi"].startswith("Multi Tag Eintrag") and "ANDERE-001" in hit["multi"]
    assert "imp" not in get(c, f"/api/files/{fid}/tags", link_cols=False)[0]

    review = get(c, "/api/linkreview")
    assert review["summary"]["Fehlt im PDF"] >= 1 and "Prüfergebnis" == review["headers"][0]
    assert call(c, "/api/linkreview", {})[1][:2] == b"PK"

    head, pdf = call(c, "/api/multitag", {"ids": [fid], "table": [{"label": "Tag", "width": 120},
                                                                  {"label": "Info", "width": 80, "imp": True}]})
    assert pdf[:4] == b"%PDF" and "_MultiTag_" in head["Content-Disposition"]
    notes = get(c, "/api/notes", {"id": fid})
    assert notes["notes"] and notes["notes"][0]["tag"] == first.tag
    key = notes["notes"][0]["key"]
    moved = get(c, "/api/notes", {"id": fid, "placed": {key: [5, 5]}})
    assert next(n for n in moved["notes"] if n["key"] == key)["rect"][:2] == [5, 5]
    refs = get(c, "/api/references", {"id": fid, "type": first.type, "tag": first.tag})
    assert refs[0]["file"] == fid and any(r["drawing"] == "ANDERE-001" and r["file"] is None for r in refs[1:])

    _h, z = call(c, "/api/bulk", {"ids": [fid], "options": {"multitag": True, "redline": True}, "table": True})
    names = zipfile.ZipFile(io.BytesIO(z)).namelist()
    assert any("_MultiTag_" in n for n in names) and any("_Redline_" in n for n in names)
    _h, z = call(c, "/api/bulk", {"ids": [fid], "options": {"redline": True, "only_multi_all": True}})
    assert any("_Redline_" in n for n in zipfile.ZipFile(io.BytesIO(z)).namelist())
    assert snapshot() == before                                # config nur gelesen


def test_multitag_needs_link(server):  # noqa: F811
    c = Client(server[0])
    with pytest.raises(Exception, match="400"):
        call(c, "/api/multitag", {"ids": []})


@needs_sample
def test_project_mode_is_read_only(server, tmp_path):  # noqa: F811
    c = Client(server[0])
    fid = c.upload(SAMPLE)["id"]
    db = ProjectDB.create(tmp_path / "projekt.db", "Testprojekt")
    db.close()
    (paths.config_dir() / "state.json").write_text(
        json.dumps({"project_db": str(tmp_path / "projekt.db"), "project_mode": True}), encoding="utf-8")
    project_store.load_review(tmp_path / "projekt.db", "x")      # Review-Tabellen anlegen (wie die Desktop-App)
    defs = (tmp_path / "projekt.db").read_bytes()
    info = get(c, "/api/info")
    assert info["project_mode"] and info["project"] == "Testprojekt"
    rows = get(c, f"/api/files/{fid}/tags")
    assert all(len(r["check"]) == 2 for r in rows) and any(r["check"][0] for r in rows)
    assert (tmp_path / "projekt.db").read_bytes() == defs      # Projekt-Datenbank nicht veraendert
    _h, xlsx = call(c, "/api/review", {"ids": [fid]})
    import openpyxl
    head = [cell.value for cell in openpyxl.load_workbook(io.BytesIO(xlsx))["Review"][1]]
    assert "Projekt-Prüfung" in head
    assert call(c, "/api/redline", {"id": fid, "mono": True, "table": True})[1][:4] == b"%PDF"


@needs_sample
def test_autofill_view_pdf_table_and_help(server):  # noqa: F811
    c = Client(server[0])
    fid = c.upload(SAMPLE)["id"]
    tag = get(c, f"/api/files/{fid}/tags")[0]
    get(c, "/api/audit", {"id": fid, "changes": [{"type": tag["type"], "tag": tag["tag"], "field": "Review",
                                                  "value": "OK"}]})
    dry = get(c, "/api/autofill", {"id": fid, "user": "Web"})
    assert dry["changed"] == 1 and dry["tags"][0]["audit"]["User"] != "Web"
    done = get(c, "/api/autofill", {"id": fid, "user": "Web", "apply": True})
    assert done["tags"][0]["audit"]["User"] == "Web"

    panel = {"id": fid, "page": 0, "clip": [0, 0, 300, 200], "slot": [0, 0, 1, 1], "title": "P1", "tab": "review",
             "rects": [["ok", [10, 10, 50, 30]], ["dup", [60, 10, 90, 30]], ["fremd", [0, 0, 1, 1]]],
             "texts": [[20, 40, ["Zeile"]]], "lines": [[[0, 0], [10, 10]]]}
    head, pdf = call(c, "/api/viewpdf", {"panels": [panel], "aspect": 1.5, "name": "X"})
    assert pdf[:4] == b"%PDF" and "_Ansicht_" in head["Content-Disposition"]

    _h, xlsx = call(c, "/api/table", {"title": "Tags", "headers": ["Tag", "N"], "rows": [["=1+1", 2]],
                                      "widths": [100, 40], "marks": [[0, 0]]})
    import openpyxl
    ws = openpyxl.load_workbook(io.BytesIO(xlsx)).active
    assert ws["A2"].value == "'=1+1" and ws["B2"].value == 2 and ws["A2"].fill.fgColor.rgb.endswith("FFF2CC")

    status, headers, page = c.req("/handbuch/")
    assert status == 200 and b"Handbuch" in page
    assert c.req("/handbuch/workflow.js")[0] == 200
    with pytest.raises(Exception, match="404"):
        c.req("/handbuch/..%2f..%2fconstants.py")
