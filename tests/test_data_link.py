"""Datenlink (1.0.30): Excel-Liste importieren, Datenlink 1/2, Abgleich mit Dateiliste und Tag-Tabelle."""
from __future__ import annotations

import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from p3d_pdfreader.core.data_link import DataLink, ImportTable, read_sheet, suffixes  # noqa: E402

HEAD = ["P&ID No.", "Tag", "Service", "Leer", "Location"]
ROWS = [["SGOPS-P-DL1-PID-00-EQPM-122", "203-17-336-XV-332", "Process Nitrogen Inlet", None, "203-3-11B"],
        ["SGOPS-P-DL1-PID-00-EQPM-124", "203-17-339-XV-332", "Inlet A2", None, "203-2-13C"],
        ["SGOPS-P-DL1-PID-00-EQPM-124", "203-17-339-XV-330", "Inlet A4", None, None],
        ["SGOPS-P-DL1-PID-00-EQPM-124", "PV-330A", "Exakt", None, "X"]]


def _xlsx(path: Path) -> Path:
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "Blattuebersicht"
    ws.append(["nur", "info"])
    ws2 = wb.create_sheet("Gesamtliste")
    ws2.append(["Titelzeile"])            # nur ein Eintrag: keine Kopfzeile
    ws2.append(HEAD)
    for r in ROWS:
        ws2.append(r)
    ws2.append([None] * 5)
    wb.save(path)
    return path


def _table(tmp_path) -> ImportTable:
    headers, rows = read_sheet(_xlsx(tmp_path / "liste.xlsx"), "Gesamtliste")
    return ImportTable(source="liste.xlsx", sheet="Gesamtliste", headers=headers, rows=rows,
                       link1="P&ID No.", link2="Tag")


def test_read_sheet_finds_header_and_drops_empty(tmp_path):
    headers, rows = read_sheet(_xlsx(tmp_path / "liste.xlsx"), "Gesamtliste")
    assert headers == HEAD
    assert "Leer" in headers                   # Kopf vorhanden -> Spalte bleibt (Werte leer)
    assert len(rows) == 4 and rows[0][1] == "203-17-336-XV-332"


def test_suffix_and_matching(tmp_path):
    assert suffixes("301-30-149-ti-300") == ["30-149-ti-300", "149-ti-300", "ti-300", "300"]
    t = _table(tmp_path)
    link = DataLink(t, {"files": "Zeichnungsnr.", "tags": "Tag"})
    assert link.active(1) and link.active(2)
    assert link.file_rows("sgops-p-dl1-pid-00-eqpm-124 ") == [1, 2, 3]
    # Endung ab Bindestrich, nur Zeilen derselben Zeichnung
    assert link.tag_rows("XV-332", "SGOPS-P-DL1-PID-00-EQPM-122") == [0]
    assert link.tag_rows("XV-332", "SGOPS-P-DL1-PID-00-EQPM-124") == [1]
    assert sorted(link.tag_rows("XV-332")) == [0, 1]
    assert link.tag_rows("XV-999", "SGOPS-P-DL1-PID-00-EQPM-124") == []
    # exakter Treffer geht vor
    assert link.tag_rows("pv-330a") == [3]
    t.hidden = ["Leer", "P&ID No."]
    link = DataLink(t, {"tags": "Tag"})
    assert not link.active(1) and link.columns == ["Tag", "Service", "Location"]
    assert link.values([0, 1]) == ["203-17-336-XV-332 | 203-17-339-XV-332", "Process Nitrogen Inlet | Inlet A2",
                                   "203-3-11B | 203-2-13C"]


def test_save_and_load(tmp_path):
    t = _table(tmp_path)
    t.hidden = ["Leer"]
    t.save(tmp_path)
    back = ImportTable.load(tmp_path)
    assert back == t
    ImportTable.remove(tmp_path)
    assert ImportTable.load(tmp_path) is None


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def test_tile_editor_window_full(app, tmp_path):
    """Kachel-Editor als Vollfenster: Ladebildschirm, drei Bereiche, Datenlinks, Export ja/nein, Anpassung bleibt."""
    os.environ.setdefault("QT_QUICK_BACKEND", "software")
    from p3d_pdfreader.core.data_link import write_excel
    from p3d_pdfreader.gui.tile_editor import TileEditorWindow
    t = _table(tmp_path)
    t.link1 = ""
    win = TileEditorWindow(t, maximized=False)
    seen = []
    step = win.overlay.step
    win.overlay.step = lambda f, text="": (seen.append((f, text)), step(f, text))
    win.open()
    try:
        assert win.overlay.title == "Kachel-Editor wird geladen …" and not win.overlay.isVisible()
        assert seen[0][1] == "Kachel-Editor wird erstellt …" and seen[-1][0] == 1.0
        assert win.panel is not None and win.panel.state == "ready", win.notes
        assert win.panel.ribbon.tabs.tabText(0) == "Start"                     # Bereich 1, deutsch
        assert win.deck.side_for(win.panel) is not None and win.deck.isVisible()   # Bereich 2: Seitenleiste im Dock
        assert win.model.columnCount() == len(HEAD) and win.model.rowCount() == len(ROWS)   # Bereich 3
        assert win.links == {1: "", 2: "Tag"} and "Datenlink 2" in win.model.headerData(1, Qt.Horizontal)
        win.link_boxes[1].setCurrentIndex(win.link_boxes[1].findData("P&ID No."))
        assert win.links[1] == "P&ID No." and win._link_columns() == {0, 1}
        # 1.0.40: Tabellenstandard - Filterfeld je Spalte, Wertauswahl, Blattfilter, Zeilenzahl, Kopf-Menue
        header = win.view.horizontalHeader()
        assert len(header.editors) == len(HEAD)
        win.proxy.set_filter_values(HEAD.index("P&ID No."), ["SGOPS-P-DL1-PID-00-EQPM-124"])
        win._count()
        assert win.proxy.rowCount() == 3 and win.count.text() == "3 / 4 Zeilen"
        win.filter.setText("exakt")
        assert win.proxy.rowCount() == 1
        win.clear_filters()
        assert win.proxy.rowCount() == 4 and not win.proxy.value_filters
        from PySide6.QtWidgets import QMenu
        menu = QMenu()
        win._header_hook(menu, HEAD.index("Service"))
        assert any("Als Datenlink 2 setzen" in a.text() for a in menu.actions())
        assert [win.proxy.index(r, 0).data() for r in range(4)] == [r[0] for r in ROWS]   # Listenreihenfolge
        ctl, keys = win.panel.controller, win.panel.model.keys()
        assert ctl.setExport(keys.index("Leer"), False)                        # Leer nicht uebergeben
        ctl.moveColumn(keys.index("Service"), 0)
        app.processEvents()
        win.source.flush()
        assert win.model.keys()[0] == "Service"
        assert ctl.renameOutput(win.panel.model.keys().index("Location"), "Ort") == ""
        win.source.flush()
        res = win.build_result()
        assert res.headers[0] == "Service" and "Ort" in res.headers and res.hidden == ["Leer"]
        assert res.link1 == "P&ID No." and res.link2 == "Tag" and res.raw_headers == HEAD and res.tile_config
        headers, rows = res.export_view()
        assert "Leer" not in headers and rows[0][0] == "Process Nitrogen Inlet"
        path = write_excel(tmp_path / "out.xlsx", headers, rows)
        assert read_sheet(path)[0] == headers                                  # kompatibel zu "Liste importieren"
        win.grab()
        win.accept()
        assert win.result is not None and not win.isVisible() and win.panel is None
    finally:
        win.close()
    # erneut oeffnen: Anpassung wird auf die Originalliste angewendet
    again = TileEditorWindow(win.result, maximized=False)
    again.open()
    try:
        assert again.build_result().headers == win.result.headers
        assert again.build_result().hidden == ["Leer"] and again.links[1] == "P&ID No."
        assert not again.dirty
    finally:
        again.close()


def test_main_window_link_fields_and_columns(app, tmp_path, monkeypatch):
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path))
    from p3d_pdfreader import paths
    from p3d_pdfreader.core.extract import PdfResult, Tag
    from p3d_pdfreader.gui import main_window
    from p3d_pdfreader.gui.data_link_ui import HITS
    _table(tmp_path).save(paths.config_dir())
    w = main_window.MainWindow(app, "test")
    assert "data_link" in w.ribbon.buttons
    result = PdfResult(path=tmp_path / "a.pdf", drawing_no="SGOPS-P-DL1-PID-00-EQPM-124",
                       tags=[Tag(tag="XV-332", type="Instrument"), Tag(tag="XV-777", type="Instrument")])
    w.results = [result]
    w._refresh()
    assert w.page.files.headers == [*main_window.FILE_COLS, "Aktiv"]      # ohne Datenlink-Feld keine Zusatzspalten
    # Rechtsklick-Menue des Spaltenkopfs: Eintrag "als Datenlink-Feld setzen"
    from PySide6.QtWidgets import QMenu
    menu = QMenu()
    w.page.files.table._shared_header_menu_hook(menu, main_window.FILE_COLS.index("Zeichnungsnr."))
    act = next(a for a in menu.actions() if "Datenlink-Feld setzen" in a.text())
    act.trigger()
    assert w.links.fields == {"files": "Zeichnungsnr."}
    # 1.0.44: Dateiliste zeigt keine Importspalten, Datenlink 1 bleibt aktiv (Abgleich)
    assert w.page.files.headers == [*main_window.FILE_COLS, "Aktiv"]
    assert w.links.active(1) and w.links.link.columns
    assert len(w.links.link.file_rows("SGOPS-P-DL1-PID-00-EQPM-124")) == 3
    w.links.set_field("tags", "Tag")
    w.page._store_result, w.page.store = result, None
    w.page._only_duplicates()
    headers = w.page.tags.headers
    assert headers[len(main_window.TAG_COLS)] == HITS and "Tag (Liste)" in headers and "Service" in headers
    rows = {r[1]: r for r in w.page.tags.rows()}
    service = headers.index("Service")
    assert rows["XV-332"][service] == "Inlet A2" and rows["XV-332"][headers.index(HITS)] == 1
    assert rows["XV-777"][headers.index(HITS)] == 0
    # gruener Kopf: Datenlink-Feld wird erkannt, Zeichnen laeuft
    assert w.links._field_columns("tags", w.page.tags) == {main_window.TAG_COLS.index("Tag")}
    w.page.tags.table.horizontalHeader().grab()
    # Feld wieder entfernen -> Spalten weg
    w.links.set_field("tags", "")
    w.page._only_duplicates()
    assert w.page.tags.headers == main_window.TAG_COLS
    w.close()


def test_help_workflow_data():
    """Handbuch-Kapitel "Workflow Schritt fuer Schritt": workflow.js gueltig, alle Bilder vorhanden, Nummern im Bild."""
    import json
    help_dir = Path(__file__).resolve().parent.parent / "src" / "p3d_pdfreader" / "assets" / "help"
    html = (help_dir / "handbuch.html").read_text(encoding="utf-8")
    assert '<script src="workflow.js"></script>' in html and 'id="workflow"' in html
    js = (help_dir / "workflow.js").read_text(encoding="utf-8")
    steps = json.loads(js[js.index("["):js.rindex("]") + 1])
    assert [s["id"] for s in steps][:2] == ["overview", "project"] and len(steps) >= 7
    for step in steps:
        for fig in step["figs"]:
            assert (help_dir / fig["img"]).is_file() and fig["marks"]
            for m in fig["marks"]:
                assert 0 <= m["pin"][0] <= 100 and 0 <= m["pin"][1] <= 100 and m["title"] and m["text"]


def test_file_link_by_pdf_name(tmp_path):
    """1.0.40: Datenlink-Feld „PDF“ (Dateiname mit .pdf, ggf. Kopie „ (2)“) findet die Zeichnung der Importliste,
    damit auch die Tags dieser PDF (Beispiel PIT-107 in UTLY-002)."""
    from p3d_pdfreader.core.data_link import file_variants
    assert file_variants("A-PID-1 (2).PDF") == ["A-PID-1 (2).PDF", "A-PID-1 (2)", "A-PID-1"]
    link = DataLink(_table(tmp_path), {"files": "PDF", "tags": "Tag"})
    assert link.file_rows("SGOPS-P-DL1-PID-00-EQPM-124.pdf") == [1, 2, 3]
    assert link.file_rows("SGOPS-P-DL1-PID-00-EQPM-124 (3).pdf") == [1, 2, 3]
    assert link.tag_rows("XV-332", "SGOPS-P-DL1-PID-00-EQPM-124.pdf") == [1]
    assert link.match_count(1, ["SGOPS-P-DL1-PID-00-EQPM-122.pdf", "X.pdf"]) == (1, 2)


def test_tag_join_modes(tmp_path):
    """1.0.38: PDF -> Liste, Liste -> PDF, beide; Importzeilen nur der eigenen Zeichnung; fehlend = n.a."""
    from p3d_pdfreader.core.data_link import JOIN_BOTH, JOIN_LIST, JOIN_PDF, NA
    link = DataLink(_table(tmp_path), {"files": "Zeichnungsnr.", "tags": "Tag"})
    dwg = "SGOPS-P-DL1-PID-00-EQPM-124"
    values = ["XV-332", "XV-777"]                         # XV-332 -> Zeile 1, XV-777 nicht in der Liste
    assert link.tag_join(values, dwg, JOIN_PDF) == [(0, [1]), (1, [])]
    assert link.tag_join(values, dwg, JOIN_LIST) == [(0, [1]), (None, [2]), (None, [3])]
    assert link.tag_join(values, dwg, JOIN_BOTH) == [(0, [1]), (1, []), (None, [2]), (None, [3])]
    assert link.values_or_na([]) == [NA] * len(link.columns)
    no_dwg = DataLink(_table(tmp_path), {"tags": "Tag"})  # ohne Datenlink 1: alle Importzeilen
    assert [i for i, _h in no_dwg.tag_join(["PV-330A"], None, JOIN_BOTH)] == [0, None, None, None]


def test_tag_table_join_and_filter_reset(app, tmp_path, monkeypatch):
    """Tag-Tabelle: Abgleich „beide“ zeigt Importzeilen ohne PDF-Tag mit n.a. (nicht bearbeitbar); PDF-Wechsel setzt
    die Filter der Tag-Tabelle zurueck."""
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path))
    from p3d_pdfreader import paths
    from p3d_pdfreader.core.data_link import JOIN_BOTH, JOIN_LIST, NA
    from p3d_pdfreader.core.extract import PdfResult, Tag
    from p3d_pdfreader.gui import main_window
    _table(tmp_path).save(paths.config_dir())
    w = main_window.MainWindow(app, "test")
    a = PdfResult(path=tmp_path / "a.pdf", drawing_no="SGOPS-P-DL1-PID-00-EQPM-124",
                  tags=[Tag(tag="XV-332", type="Instrument"), Tag(tag="XV-777", type="Instrument")])
    b = PdfResult(path=tmp_path / "b.pdf", drawing_no="SGOPS-P-DL1-PID-00-EQPM-122",
                  tags=[Tag(tag="XV-332", type="Instrument")])
    w.results = [a, b]
    w._refresh()
    w.links.set_field("files", "Zeichnungsnr.")
    w.links.set_field("tags", "Tag")
    page = w.page
    page.files.table.setCurrentIndex(page.files.proxy.index(0, 0))
    page.set_join_mode(JOIN_BOTH)
    headers, rows = page.tags.headers, page.tags.rows()
    service = headers.index("Service")
    assert [r[1] for r in rows] == ["XV-332", "XV-777", NA, NA]
    assert rows[1][service] == NA and rows[2][service] == "Inlet A4" and rows[2][2] == 0
    page.edit_button.setChecked(True)
    model = page.tags.proxy.sourceModel()
    assert not (model.flags(model.index(2, main_window.FIRST_FIELD)) & Qt.ItemIsEditable)
    assert model.flags(model.index(0, main_window.FIRST_FIELD)) & Qt.ItemIsEditable
    page.edit_button.setChecked(False)
    page.set_join_mode(JOIN_LIST)
    assert [r[1] for r in page.tags.rows()] == ["XV-332", NA, NA]
    # Filter setzen, PDF wechseln -> Standard
    page.tags.filter.setText("XV")
    page.dup_button.setChecked(True)
    page.files.table.setCurrentIndex(page.files.proxy.index(1, 0))
    assert page._store_result is b
    assert page.tags.filter.text() == "" and not page.dup_button.isChecked()
    assert page.tags.proxy.rowCount() == page.tags.proxy.sourceModel().rowCount()
    w.links.set_join_mode("pdf")
    w.close()


def test_link_columns_toggle_menu_and_fold(app, tmp_path, monkeypatch):
    """1.0.43: Importspalten ein/aus mit getrennten Layout-Schluesseln, Menue Importliste (Link aufheben),
    Dateiliste ein-/ausklappen (gemerkt)."""
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path))
    from p3d_pdfreader import paths
    from p3d_pdfreader.core.extract import PdfResult, Tag
    from p3d_pdfreader.gui import last_paths, main_window
    _table(tmp_path).save(paths.config_dir())
    w = main_window.MainWindow(app, "test")
    a = PdfResult(path=tmp_path / "a.pdf", drawing_no="SGOPS-P-DL1-PID-00-EQPM-124",
                  tags=[Tag(tag="XV-332", type="Instrument")])
    w.results = [a]
    w._refresh()
    page, view = w.page, w.page.tags.table
    page.files.table.setCurrentIndex(page.files.proxy.index(0, 0))
    assert not page.link_cols_button.isEnabled() and view.layout_key == "tags"
    w.links.set_field("files", "Zeichnungsnr.")
    w.links.set_field("tags", "Tag")
    assert page.link_cols_button.isEnabled() and page.link_cols_button.isChecked()
    assert len(page.tags.headers) > len(main_window.TAG_COLS) and view.layout_key == "tags_link"
    assert view._shared_layout_store[1] == "auto|tags_link"
    page.link_cols_button.setChecked(False)                   # Importspalten aus -> eigenes Layout, nur Tool-Spalten
    assert page.tags.headers == main_window.TAG_COLS and view.layout_key == "tags"
    assert view._shared_layout_store[1] == "auto|tags" and not page.join_button.isEnabled()
    assert last_paths.get_value("data_link_tags_shown") is False and w.links.fields.get("tags") == "Tag"
    page.link_cols_button.setChecked(True)
    assert view.layout_key == "tags_link"
    page._fill_link_menu()
    texts = [a.text() for a in page.link_menu.actions() if a.text()]
    assert any(t.startswith("Link aufheben") for t in texts) and "Liste neu einlesen …" in texts
    next(a for a in page.link_menu.actions() if a.text().startswith("Link aufheben")).trigger()
    assert "tags" not in w.links.fields and page.tags.headers == main_window.TAG_COLS
    assert not page.link_cols_button.isEnabled()
    # Dateiliste einklappen / aufklappen
    page.fold_button.setChecked(True)
    assert page.files.table.isHidden() and page.fold_button.text() == "Aufklappen"
    assert last_paths.get_value("files_collapsed") is True
    page.fold_button.setChecked(False)
    assert not page.files.table.isHidden() and page.fold_button.text() == "Einklappen"
    w.close()


def test_match_count_and_samples(tmp_path):
    link = DataLink(_table(tmp_path), {"files": "Zeichnungsnr.", "tags": "Tag"})
    assert link.match_count(1, ["SGOPS-P-DL1-PID-00-EQPM-124", "GIBT-ES-NICHT", "", None]) == (1, 2)
    assert link.match_count(2, ["NIX-1", "NIX-2"]) == (0, 2)
    assert link.samples(1) == ["SGOPS-P-DL1-PID-00-EQPM-122", "SGOPS-P-DL1-PID-00-EQPM-124"]


def test_relink_warns_without_common_values(app, tmp_path, monkeypatch):
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path))
    from p3d_pdfreader import paths
    from p3d_pdfreader.core.extract import PdfResult, Tag
    from p3d_pdfreader.gui import main_window
    _table(tmp_path).save(paths.config_dir())
    w = main_window.MainWindow(app, "test")
    shown = []
    monkeypatch.setattr(main_window.QMessageBox, "warning", lambda *a, **k: shown.append(a[2]))
    w.results = [PdfResult(path=tmp_path / "a.pdf", drawing_no="ANDERE-ZEICHNUNG",
                           tags=[Tag(tag="XX-1", type="Instrument")])]
    w.links.set_field("files", "Zeichnungsnr.")
    assert len(shown) == 1 and "Datenlink 1" in shown[0] and "ANDERE-ZEICHNUNG" in shown[0]
    w.links.set_field("tags", "Tag")
    assert "Datenlink 2" in shown[-1]
    w.results[0].drawing_no = "SGOPS-P-DL1-PID-00-EQPM-124"
    w.results[0].tags[0].tag = "XV-332"
    shown.clear()
    w._relink()
    assert shown == []
    w.close()


def test_table_profile_roundtrip(app, tmp_path, monkeypatch):
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path))
    from p3d_pdfreader.gui import table_profiles as tp
    stored = tp.stored_layouts({"auto|a": {"profiles": {"Default": {"column_order": ["x"]}}, "last_profile": "Default"},
                                "named|a": {"profiles": {"P": {"column_order": ["y"]}}}})
    assert stored == {"auto|a": {"column_order": ["x"]}}
    profile = tp.build_profile(stored, {"auto|b": {"column_order": ["z"]}}, "1.0.34")
    assert set(profile["tables"]) == {"auto|a", "auto|b"}
    path = tmp_path / "profil.json"
    import json
    path.write_text(json.dumps(profile), encoding="utf-8")
    assert tp.load_profile(path) == (2, 0)
    assert tp.table_views.store().load("auto|b", "Default") == {"column_order": ["z"]}
    assert tp.save_profile(tmp_path / "neu.json") >= 2       # plus offene Tabellen anderer Tests
    with pytest.raises(ValueError):
        tp.parse_profile({"format": "fremd"})


def test_review_rows_status(tmp_path):
    from p3d_pdfreader.core import data_link as dl
    table = _table(tmp_path)
    link = DataLink(table, {"files": "Zeichnungsnr.", "tags": "Tag"})
    pdfs = [("b.pdf", "SGOPS-P-DL1-PID-00-EQPM-124",
             [("Instrument", "XV-332", 1, "1", "203-17-339-XV-332"), ("Instrument", "XX-9", 1, "1", "XX-9")])]
    headers, rows = dl.review_rows(link, pdfs)
    assert headers[:len(dl.REVIEW_HEAD)] == dl.REVIEW_HEAD and "Service" in headers
    status = {(r[0], r[4] or r[7]) for r in rows}
    assert (dl.STATUS_OK, "XV-332") in status and (dl.STATUS_NOT_IN_LIST, "XX-9") in status
    counts = dl.review_summary(rows)
    assert counts[dl.STATUS_NOT_IN_PDF] == 2            # zwei weitere Zeilen der gescannten Zeichnung ...124
    assert counts[dl.STATUS_NO_PDF] == 1                # Zeichnung ...122 nicht gescannt
    assert dl.review_rows(DataLink(table, {"files": "Zeichnungsnr."}), pdfs)[1] == []   # ohne Datenlink 2


def test_main_window_link_review_sheet(app, tmp_path, monkeypatch):
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path))
    from p3d_pdfreader import paths
    from p3d_pdfreader.core import data_link as dl
    from p3d_pdfreader.core.extract import PdfResult, Tag
    from p3d_pdfreader.gui import main_window
    _table(tmp_path).save(paths.config_dir())
    w = main_window.MainWindow(app, "test")
    assert "link_review" in w.ribbon.buttons
    w.results = [PdfResult(path=tmp_path / "a.pdf", drawing_no="SGOPS-P-DL1-PID-00-EQPM-124",
                           tags=[Tag(tag="XV-332", type="Instrument")])]
    w.links.set_field("files", "Zeichnungsnr.")
    w.links.set_field("tags", "Tag")
    w.show_link_review()
    assert w.tabs.currentWidget() is w.review_page
    rows = w.review_page.tags.rows()
    assert rows[0][0] == dl.STATUS_OK and len(rows) == 4
    w.close()


def test_main_window_project_save_and_load(app, tmp_path, monkeypatch):
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path))
    from p3d_pdfreader import paths
    from p3d_pdfreader.gui import main_window
    _table(tmp_path).save(paths.config_dir())
    w = main_window.MainWindow(app, "test")
    monkeypatch.setattr(main_window.QMessageBox, "question", lambda *a, **k: main_window.QMessageBox.Yes)
    path = paths.projects_dir() / "Test.db"
    from p3d_pdfreader.core.project_defs import ProjectDB
    ProjectDB.create(path, "Test").close()
    w.activate_project(path)
    w.links.set_field("tags", "Tag")
    assert w.save_project()
    w.links.set_field("tags", "")
    w.links.remove()
    assert w.links.table is None
    assert w.load_project_settings(ask=False)
    assert w.links.table is not None and w.links.fields == {"tags": "Tag"}
    w.close()


def _two_tag_table() -> ImportTable:
    """Plant 3D: doppelt angelegte Tags mit „?“ - Kopie auf anderer PID (QI-001) bzw. gleicher PID (PI-002)."""
    rows = [["PID-A", "201-18-050-QI-001"], ["PID-B", "201-18-050-QI-001?"], ["PID-A", "201-18-050-PI-002"],
            ["PID-A", "201-18-050-PI-002?"], ["PID-A", "301-30-010-QI-001"], ["PID-A", "100-08-010-CKV?"]]
    return ImportTable(headers=["P&ID No.", "Tag"], rows=rows, link1="P&ID No.", link2="Tag")


def test_two_tag_matching_and_note():
    from p3d_pdfreader.core.data_link import MULTI_NOTE, review_rows
    fields = {"files": "Zeichnungsnr.", "tags": "Tag"}
    off = DataLink(_two_tag_table(), fields)
    assert off.tag_rows("QI-001", "PID-B") == [] and off.multi_note("QI-001", "PID-A") == ""
    on = DataLink(_two_tag_table(), fields, two_tag=True)
    assert on.tag_rows("QI-001", "PID-B") == [1]
    assert on.multi_note("QI-001", "PID-B") == f"{MULTI_NOTE} (auch in PID-A)"
    # Original auf PID-A wird ebenfalls gemeldet; das andere Gebiet 301-... mit gleicher Endung zaehlt nicht mit
    assert on.multi_note("201-18-050-QI-001", "PID-A") == f"{MULTI_NOTE} (auch in PID-B)"
    assert on.multi_note("301-30-010-QI-001", "PID-A") == ""
    assert on.tag_rows("PI-002", "PID-A") == [2, 3] and on.multi_note("PI-002", "PID-A") == MULTI_NOTE
    assert on.tag_rows("CKV", "PID-A") == []                       # „?“ = fehlende Nummer, kein Doppel-Kennzeichen
    head, rows = review_rows(on, [("b.pdf", "PID-B", [("Instrument", "QI-001", 1, "1", "QI-001")])])
    assert head[-1] == "2TAG-Hinweis" and all(len(r) == len(head) for r in rows)
    assert rows[0][0] == "OK" and rows[0][-1].startswith(MULTI_NOTE)


def test_two_tag_button_marks_tag_cell(app, tmp_path, monkeypatch):
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path))
    from p3d_pdfreader import paths
    from p3d_pdfreader.core.data_link import MULTI_NOTE
    from p3d_pdfreader.core.extract import PdfResult, Tag
    from p3d_pdfreader.gui import main_window
    _two_tag_table().save(paths.config_dir())
    w = main_window.MainWindow(app, "test")
    b = PdfResult(path=tmp_path / "b.pdf", drawing_no="PID-B", tags=[Tag(tag="QI-001", type="Instrument")])
    w.results = [b]
    w._refresh()
    page = w.page
    page.files.table.setCurrentIndex(page.files.proxy.index(0, 0))
    assert not page.two_tag_button.isEnabled()
    w.links.set_field("files", "Zeichnungsnr.")
    w.links.set_field("tags", "Tag")
    hits = page.tags.headers.index("Datenlink-Treffer")
    model = page.tags.proxy.sourceModel()
    assert page.two_tag_button.isEnabled() and not page.two_tag_button.isChecked()
    assert page.tags.rows()[0][hits] == 0 and model.data(model.index(0, 1), Qt.ToolTipRole) != MULTI_NOTE
    page.two_tag_button.setChecked(True)
    model = page.tags.proxy.sourceModel()
    assert page.tags.rows()[0][hits] == 1
    assert model.data(model.index(0, 1), Qt.ToolTipRole).startswith(MULTI_NOTE)
    assert model.data(model.index(0, 1), Qt.BackgroundRole) is not None
    page.two_tag_button.setChecked(False)
    assert page.tags.rows()[0][hits] == 0
    w.close()


def test_multitag_pdf(app, tmp_path, monkeypatch):
    """Kopie mit rotem Eintrag je Fundstelle: „?“-Tag und mehrfaches Tag, uebrige frei, Original unveraendert."""
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path))
    import pymupdf
    from p3d_pdfreader.core import multitag
    from p3d_pdfreader.core.extract import PdfResult, Tag
    src = tmp_path / "b.pdf"
    with pymupdf.open() as doc:
        doc.new_page(width=600, height=400)
        doc.save(src)
    before = src.read_bytes()

    def tag(name, *rects):
        return Tag(tag=name, type="Instrument", count=len(rects), rect=rects[0], hits=[(0, r) for r in rects])

    result = PdfResult(path=src, drawing_no="PID-B", tags=[
        tag("QI-001", (100, 100, 140, 110)), tag("XV-1", (200, 100, 230, 110), (200, 200, 230, 210)),
        tag("TI-9", (300, 300, 330, 310))])
    link = DataLink(_two_tag_table(), {"files": "Zeichnungsnr.", "tags": "Tag"}, two_tag=True)
    assert link.entries("QI-001", "PID-B") == ([("201-18-050-QI-001", "PID-A"), ("201-18-050-QI-001?", "PID-B")], True)
    out = tmp_path / "out.pdf"
    assert multitag.write_multitag_pdf(result, out, link, "PID-B", layer=True) == 3
    with pymupdf.open(out) as doc:
        texts = [a.info["content"] for a in doc[0].annots() if a.type[1] == "FreeText"
                 and a.info["subject"].startswith("Multi Tag")]
    assert len(texts) == 3
    assert "201-18-050-QI-001   PID-A\n201-18-050-QI-001?   PID-B" in [t.replace("\r", "\n") for t in texts]
    assert any("XV-1: 2× in dieser PDF" in t for t in texts) and src.read_bytes() == before
    result.tags = [result.tags[2]]
    assert multitag.write_multitag_pdf(result, tmp_path / "none.pdf", link, "PID-B") is None
    assert not (tmp_path / "none.pdf").exists()


def test_run_multitag_from_window(app, tmp_path, monkeypatch):
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path))
    import pymupdf
    from p3d_pdfreader import paths
    from p3d_pdfreader.core.extract import PdfResult, Tag
    from p3d_pdfreader.gui import main_window
    _two_tag_table().save(paths.config_dir())
    src = tmp_path / "b.pdf"
    with pymupdf.open() as doc:
        doc.new_page()
        doc.save(src)
    w = main_window.MainWindow(app, "test")
    result = PdfResult(path=src, drawing_no="PID-B",
                       tags=[Tag(tag="QI-001", type="Instrument", rect=(100, 100, 140, 110))])
    w.results = [result]
    w._refresh()
    w.links.set_field("files", "Zeichnungsnr.")
    w.links.set_field("tags", "Tag")
    assert not w.links.two_tag                                     # wirkt auch ohne den Knopf 2TAG
    assert w.run_multitag([(result, tmp_path / "x" / "b_MultiTag.pdf")]) == (1, 1, [])
    assert (tmp_path / "x" / "b_MultiTag.pdf").exists()
    w.close()


def test_note_positions_and_review_table(app, tmp_path, monkeypatch):
    """Verschobene Eintraege (Viewer -> PDF mit Linie) und angehaengte Reviewtabelle."""
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path))
    import pymupdf
    from p3d_pdfreader import paths
    from p3d_pdfreader.core.extract import PdfResult, Tag
    from p3d_pdfreader.gui import main_window
    _two_tag_table().save(paths.config_dir())
    src = tmp_path / "b.pdf"
    with pymupdf.open() as doc:
        doc.new_page()
        doc.save(src)
    w = main_window.MainWindow(app, "test")
    result = PdfResult(path=src, drawing_no="PID-B",
                       tags=[Tag(tag="QI-001", type="Instrument", rect=(100, 100, 140, 110))])
    w.results = [result]
    w._refresh()
    w.links.set_field("files", "Zeichnungsnr.")
    w.links.set_field("tags", "Tag")
    page = w.page
    page.files.table.setCurrentIndex(page.files.proxy.index(0, 0))
    page.viewer.notes_button.setChecked(True)
    note = page.preview._notes[0]
    assert not note.moved and note.rect[3] < 100
    page.note_moved(note.key, 300.0, 400.0)
    page.refresh_notes()
    moved = page.preview._notes[0]
    assert moved.moved and moved.rect[:2] == (300.0, 400.0) and page.preview._note_items
    page.review_table_button.setChecked(True)
    out = tmp_path / "m.pdf"
    assert w.run_multitag([(result, out)]) == (1, 1, [])
    with pymupdf.open(out) as doc:
        kinds = sorted(a.type[1] for a in doc[0].annots()
                       if a.type[1] != "Stamp" and not a.info["subject"].endswith("Schrift rot")
                       and not a.info["subject"].startswith("EMSR-TAG"))
        assert kinds == ["FreeText", "Square"] and doc.page_count == 2             # Linie steckt im Callout
        label = next(a for a in doc[0].annots() if a.type[1] == "FreeText"
                     and a.info["subject"].startswith("Multi Tag"))
        assert doc.xref_get_key(label.xref, "IT")[1] == "/FreeTextCallout"
        assert doc.xref_get_key(label.xref, "CL")[0] == "array"
        text = doc[1].get_text()
        assert "Reviewpunkte" in text and "QI-001" in text and "201-18-050-QI-001?" in text
    page.note_reset("")
    page.refresh_notes()
    assert not page.preview._notes[0].moved
    page.viewer.notes_button.setChecked(False)
    assert not page.preview._note_items
    w.close()


def test_monochrome_stream():
    from p3d_pdfreader.core.mono import recolor_stream
    data = b"1 0 0 RG 0 1 1 rg 1 1 1 rg 0 0 0 0 k (1 0 0 rg) Tj /CS0 cs 1 0 0 scn 0.4 scn BI /W 1 ID 1 0 0 rg EI Q"
    out = recolor_stream(data)
    assert out.startswith(b"0 0 0 RG 0 0 0 rg 1 1 1 rg 0 0 0 0 k (1 0 0 rg) Tj")
    assert b"/CS0 cs 0 0 0 scn 0.4 scn" in out and out.endswith(b"ID 1 0 0 rg EI Q")


def test_bulk_multitag_view_table_monochrome(app, tmp_path, monkeypatch):
    """Review-Bulk mit Multi-Tag-PDF; Reviewtabelle mit den Spalten der Tag-Tabelle; Zeichnung monochrom,
    Kommentare farbig."""
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path))
    import pymupdf
    from PySide6.QtWidgets import QMessageBox
    from p3d_pdfreader import paths
    from p3d_pdfreader.core.extract import PdfResult, Tag
    from p3d_pdfreader.gui import main_window
    from p3d_pdfreader.gui.review_dialog import ReviewOptions
    _two_tag_table().save(paths.config_dir())
    src = tmp_path / "b.pdf"
    with pymupdf.open() as doc:
        doc.new_page().draw_rect(pymupdf.Rect(300, 300, 400, 400), color=(0, 0, 1), fill=(0, 1, 1))
        doc.save(src)
    w = main_window.MainWindow(app, "test")
    result = PdfResult(path=src, drawing_no="PID-B",
                       tags=[Tag(tag="QI-001", type="Instrument", rect=(100, 100, 140, 110))])
    w.results = [result]
    w._refresh()
    w.links.set_field("files", "Zeichnungsnr.")
    w.links.set_field("tags", "Tag")
    page = w.page
    page.files.table.setCurrentIndex(page.files.proxy.index(0, 0))
    page.review_table_button.setChecked(True)
    page.viewer.mono_button.setChecked(True)
    page.tags.table.setColumnHidden(main_window.TAG_COLS.index("Anzahl"), True)
    view = w.table_option(result)
    assert "Anzahl" not in view.headers and "Tag" in view.headers and "Datenlink-Treffer" in view.headers
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.No)
    folder = w.run_review([result], ReviewOptions(multitag_in=("Projekt",), excel_total=False, subfolder=False,
                                                  folder=str(tmp_path / "out")))
    names = sorted(p.parent.relative_to(folder).as_posix() for p in folder.rglob("*.pdf"))
    assert names == ["Projekt/MultiTag", "Projekt/Redline"]
    with pymupdf.open(next(folder.rglob("*_MultiTag_*.pdf"))) as doc:
        pix = doc[0].get_pixmap(annots=False)
        assert pix.pixel(350, 350) == (0, 0, 0)                       # Cyan -> schwarz
        red = next(a for a in doc[0].annots() if a.type[1] == "Square").colors["stroke"]
        assert red[0] > red[1]                                       # Kommentar bleibt rot
        text = doc[1].get_text()
        assert "Datenlink-Treffer" in text and "Anzahl" not in text and "201-18-050-QI-001?" in text
    page.viewer.mono_button.setChecked(False)
    page.review_table_button.setChecked(False)
    # alle Ausgaben nur fuer PDFs mit Multi-Tags: die zweite Zeichnung (ohne) bekommt nichts
    other = tmp_path / "c.pdf"
    other.write_bytes(src.read_bytes())
    clean = PdfResult(path=other, drawing_no="PID-C", tags=[Tag(tag="TI-9", type="Instrument", rect=(1, 1, 9, 9))])
    folder = w.run_review([result, clean], ReviewOptions(excel_each=True, excel_total=False,
                                                         subfolder=False, folder=str(tmp_path / "only"),
                                                         only_multi_all=True))
    assert sorted(p.name.split("_")[0] for p in folder.rglob("*.*")) == ["b", "b"]
    told = []
    monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: told.append(a[2]))
    assert w.run_review([clean], ReviewOptions(folder=str(tmp_path / "none"), only_multi_all=True)) is None
    assert "keine mit Multi-Tags" in told[0] and not (tmp_path / "none").exists()
    w.close()


def test_compact_header_and_filter_rows(app, tmp_path, monkeypatch):
    """1.0.56: ohne Reiterzeile, Blattkopf einzeilig, Filter verschoben."""
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path))
    from PySide6.QtWidgets import QWidget
    from p3d_pdfreader.gui import main_window
    w = main_window.MainWindow(app, "test")
    w.resize(1800, 950)
    w.show()
    page = w.page
    assert w.ribbon.findChild(QWidget, "RibbonTabBar").isHidden()
    assert page.header.band.isHidden() and "PID-Tags" in page.header.text_box.itemAt(0).widget().text()
    strip = page.files.layout().itemAt(1).widget()
    assert page.files.filter.parentWidget() is strip
    app.processEvents()
    page.align_files_filter()
    assert page.files.filter.maximumWidth() >= 160
    assert page.tags.filter.parentWidget() is page.tag_filter_box
    page.fold_button.setChecked(True)
    assert page.tag_filter_box.isVisible() and not page.files.table.isVisible()
    page.fold_button.setChecked(False)
    w.close()


def test_hyphen_between_code_and_number():
    """1.0.57: Liste ``FV501`` passt zum PDF-Tag ``FV-501`` (auch mit „?“ und Volltag), Zeichnung bleibt streng."""
    rows = [["PID-A", "203-17-112-FV501"], ["PID-A", "203-17-145-LV110?"], ["PID-A", "203-17-112-BD-102"]]
    table = ImportTable(headers=["P&ID No.", "Tag"], rows=rows, link1="P&ID No.", link2="Tag")
    link = DataLink(table, {"files": "Zeichnungsnr.", "tags": "Tag"})
    assert link.tag_rows("FV-501", "PID-A") == [0] and link.tag_rows("203-17-112-FV-501", "PID-A") == [0]
    assert link.tag_rows("BD-102", "PID-A") == [2] and link.tag_rows("BD102", "PID-A") == [2]
    assert link.tag_rows("BDI-102", "PID-A") == [] and link.tag_rows("LV-110", "PID-A") == []
    two = DataLink(table, {"files": "Zeichnungsnr.", "tags": "Tag"}, two_tag=True)
    assert two.tag_rows("LV-110", "PID-A") == [1] and two.multi_note("LV-110", "PID-A")
    assert not two.multi_note("FV-501", "PID-A")


def test_excel_preview_dialog(app):
    from PySide6.QtGui import QStandardItem, QStandardItemModel
    from PySide6.QtWidgets import QTableView
    from p3d_pdfreader.gui.table_export import PreviewDialog
    model = QStandardItemModel(2, 2)
    model.setHorizontalHeaderLabels(["Tag", "Anzahl"])
    for r in range(2):
        model.setItem(r, 0, QStandardItem(f"XV-{r}"))
    view = QTableView()
    view.setModel(model)
    view.setColumnHidden(1, True)
    dlg = PreviewDialog(view, "Tags")
    assert dlg.view.columnCount() == 1 and dlg.view.rowCount() == 2 and dlg.view.item(1, 0).text() == "XV-1"


def test_check_types_prefilter(app, tmp_path, monkeypatch):
    """1.0.58: abgewaehlte Typen fehlen in Tabellen und Review; ihre Importzeilen gelten nicht als fehlend."""
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path))
    from p3d_pdfreader import paths
    from p3d_pdfreader.core import data_link, type_filter
    from p3d_pdfreader.core.extract import PdfResult, Tag
    from p3d_pdfreader.gui import last_paths, main_window
    from p3d_pdfreader.gui.type_dialog import TypeDialog
    _two_tag_table().save(paths.config_dir())
    w = main_window.MainWindow(app, "test")
    a = PdfResult(path=tmp_path / "a.pdf", drawing_no="PID-A",
                  tags=[Tag(tag="201-18-050-QI-001", type="Instrument"), Tag(tag="P-100", type="Equipment")])
    w.results = [a]
    w._refresh()
    w.links.set_field("files", "Zeichnungsnr.")
    w.links.set_field("tags", "Tag")
    page = w.page
    page.files.table.setCurrentIndex(page.files.proxy.index(0, 0))
    assert len(page.tags.rows()) == 2
    dlg = TypeDialog(w.results, [], w)
    dlg.only("Equipment")
    assert "Instrument" in dlg.excluded() and "Equipment" not in dlg.excluded()
    w.set_check_types(dlg.excluded())
    try:
        assert [r[1] for r in page.tags.rows()] == ["P-100"]
        assert [r[3] for r in w.all_page.tags.rows()] == ["P-100"]
        assert "Equipment" in page.header.text_box.itemAt(0).widget().text()
        assert last_paths.get_value("check_types_excluded")
        skip = w.dropped_link_rows(a)
        _h, rows = data_link.review_rows(w.links.link, w._review_input(), skip)
        assert skip == {0} and not any("QI-001" == str(r[4])[-6:] for r in rows)
        w.links.set_join_mode("both")
        page._only_duplicates()
        assert not any(str(r).count("201-18-050-QI-001'") for r in page.tags.rows())
        w.links.set_join_mode("pdf")
        w.set_check_types([])
        assert len(page.tags.rows()) == 2
    finally:
        type_filter.activate([])
    w.close()


def test_multi_review_viewer(app, tmp_path, monkeypatch):
    """1.0.60: rote Schrift und Doppelklick -> aktuelle PDF plus die anderen Zeichnungen mit diesem Tag."""
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path))
    import pymupdf
    from p3d_pdfreader import paths
    from p3d_pdfreader.core import multitag
    from p3d_pdfreader.core.extract import PdfResult, Tag
    from p3d_pdfreader.gui import main_window
    _two_tag_table().save(paths.config_dir())
    results = []
    for name in ("PID-A", "PID-B"):
        src = tmp_path / f"{name}.pdf"
        with pymupdf.open() as doc:
            doc.new_page()
            doc.save(src)
        results.append(PdfResult(path=src, drawing_no=name,
                                 tags=[Tag(tag="QI-001", type="Instrument", rect=(100, 100, 140, 110))]))
    w = main_window.MainWindow(app, "test")
    w.results = results
    w._refresh()
    w.links.set_field("files", "Zeichnungsnr.")
    w.links.set_field("tags", "Tag")
    page = w.page
    page.files.table.setCurrentIndex(page.files.proxy.index(1, 0))
    page.two_tag_button.setChecked(True)
    model = page.tags.proxy.sourceModel()
    assert model.data(model.index(0, 1), Qt.ForegroundRole) is not None
    link = w.multitag_input(results[1])[0]
    main, others = multitag.references(link, results[1], results[1].tags[0], results, w.file_link_value)
    assert main.drawing == "PID-B" and main.entries == ["201-18-050-QI-001?"]
    assert [(r.drawing, r.result is results[0], r.tag.tag) for r in others] == [("PID-A", True, "QI-001")]
    page._tag_double_clicked(page.tags.proxy.index(0, 1))
    viewer = page.multi_viewer
    assert viewer is not None and viewer.cells[0].tabText(0) == "PID-A"
    assert page.viewer.stack.currentWidget() is viewer and not viewer.isWindow()      # kein zweites Fenster
    app.processEvents()
    assert viewer.main_pane.loaded and viewer.panes[0].loaded
    page.close_multi_viewer()
    many = [multitag.Reference(f"PID-{i}", [f"t{i}"]) for i in range(8)]
    big = main_window.MultiReviewViewer("x", main, many)
    assert len(big.cells) == 6 and big.cells[0].count() == 2 and big.cells[5].count() == 1
    big.close()
    w.close()


def test_multi_viewer_fold_and_close(app):
    """1.0.61: einklappen (Reiter mit PDF-Name, zurueckholbar) und schliessen; Raster teilt sich neu auf."""
    from p3d_pdfreader.core import multitag
    from p3d_pdfreader.gui.multi_viewer import MultiReviewViewer
    refs = [multitag.Reference(f"PID-{i}", [f"t{i}"]) for i in range(3)]
    v = MultiReviewViewer("x", multitag.Reference("PID-MAIN", []), refs)
    v.show()
    first = v.panes[0]
    v.cells[0].cornerWidget().layout().itemAt(1).widget().click()          # einklappen
    assert first in v.folded and v.folded[first].text() == "PID-0" and len(v.cells) == 2
    assert v.folded_bar.isVisible()
    v.folded[first].click()
    assert not v.folded and len(v.cells) == 3 and v.cells[0].currentWidget() is first
    v.cells[0].cornerWidget().layout().itemAt(2).widget().click()          # schliessen
    assert first in v.closed and len(v.cells) == 2 and not v.folded
    v.fold(v.main_pane)
    assert v.main_tabs is None and not v.main_host.isVisible()
    v.unfold(v.main_pane)
    assert v.main_tabs is not None and v.main_host.isVisible()
    for pane in list(v.panes):
        v.close_pane(pane)
    assert not v.cells and v.empty.isVisible()
    v.close()


def test_multi_viewer_notes_move(app, tmp_path, monkeypatch):
    """1.0.61: Eintraege im Multi-Review-Viewer zeigen und verschieben; Position gilt je PDF."""
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path))
    import pymupdf
    from p3d_pdfreader import paths
    from p3d_pdfreader.core.extract import PdfResult, Tag
    from p3d_pdfreader.gui import main_window
    _two_tag_table().save(paths.config_dir())
    results = []
    for name in ("PID-A", "PID-B"):
        src = tmp_path / f"{name}.pdf"
        with pymupdf.open() as doc:
            doc.new_page()
            doc.save(src)
        results.append(PdfResult(path=src, drawing_no=name,
                                 tags=[Tag(tag="QI-001", type="Instrument", rect=(100, 100, 140, 110))]))
    w = main_window.MainWindow(app, "test")
    w.results = results
    w._refresh()
    w.links.set_field("files", "Zeichnungsnr.")
    w.links.set_field("tags", "Tag")
    page = w.page
    page.files.table.setCurrentIndex(page.files.proxy.index(1, 0))
    page.two_tag_button.setChecked(True)
    page.open_multi_viewer("Instrument", "QI-001")
    viewer = page.multi_viewer
    app.processEvents()
    page.viewer.notes_button.setChecked(True)
    other = viewer.panes[0]
    note = other.preview._notes[0]
    assert viewer.main_pane.preview._notes and not note.moved
    other.preview.note_moved.emit(note.key, 250.0, 300.0)
    app.processEvents()
    moved = other.preview._notes[0]
    assert moved.moved and moved.rect[:2] == (250.0, 300.0)
    assert w.note_positions(results[0]) == {note.key: [250.0, 300.0]} and not w.note_positions(results[1])
    other.preview.note_reset.emit("")
    app.processEvents()
    assert not other.preview._notes[0].moved
    page.viewer.notes_button.setChecked(False)
    assert not other.preview._notes
    page.close_multi_viewer()
    w.close()


def test_free_space_avoids_drawing(tmp_path):
    """1.0.62: Linien und Texte ueber dem Tag - der Eintrag weicht auf eine freie Flaeche aus."""
    import pymupdf
    from p3d_pdfreader.core import free_space
    src = tmp_path / "d.pdf"
    with pymupdf.open() as doc:
        page = doc.new_page(width=600, height=400)
        for y in range(120, 196, 4):                       # schraffierter Bereich oberhalb des Tags
            page.draw_line((150, y), (380, y))
        doc.save(src)
    with pymupdf.open(src) as doc:
        page = doc[0]
        ink = free_space.ink_map(page)
        assert free_space.ink_map(page) is ink                       # gemerkt
        assert ink.share(200, 130, 300, 190) > 0.2 and ink.share(450, 300, 500, 350) == 0
        box = pymupdf.Rect(240, 200, 290, 215)
        x, y, near = free_space.find_spot(ink, box, 120, 40, page.rect, [box])
        assert ink.share(x, y, x + 120, y + 40) == 0 and y >= box.y1 and near
        # ohne Hindernis steht er direkt ueber dem Tag
        free = pymupdf.Rect(440, 300, 490, 315)
        assert free_space.find_spot(ink, free, 80, 30, page.rect, [free])[:2] == (440, 269)


def test_view_pdf_and_maximize(app, tmp_path, monkeypatch):
    """1.0.63: gruener Review-Reiter, Vollbild, PDF wie angezeigt und ganze PDFs mit Kommentaren."""
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path))
    import pymupdf
    from p3d_pdfreader import paths
    from p3d_pdfreader.core import view_pdf
    from p3d_pdfreader.core.extract import PdfResult, Tag
    from p3d_pdfreader.gui import main_window, multi_viewer
    _two_tag_table().save(paths.config_dir())
    results = []
    for name in ("PID-A", "PID-B"):
        src = tmp_path / f"{name}.pdf"
        with pymupdf.open() as doc:
            page = doc.new_page(width=600, height=400)
            page.insert_text((110, 108), "QI-001")
            page.set_rotation(90 if name == "PID-A" else 0)
            doc.save(src)
        results.append(PdfResult(path=src, drawing_no=name,
                                 tags=[Tag(tag="QI-001", type="Instrument", rect=(100, 100, 140, 110))]))
    w = main_window.MainWindow(app, "test")
    w.results = results
    w._refresh()
    w.links.set_field("files", "Zeichnungsnr.")
    w.links.set_field("tags", "Tag")
    page = w.page
    page.files.table.setCurrentIndex(page.files.proxy.index(1, 0))
    page.two_tag_button.setChecked(True)
    page.open_multi_viewer("Instrument", "QI-001")
    v = page.multi_viewer
    app.processEvents()
    page.viewer.notes_button.setChecked(True)
    assert multi_viewer.REVIEW_COLOR in v.main_tabs.styleSheet() and not v.cells[0].styleSheet()
    app.processEvents()
    main_view = v.main_pane.preview
    seen = main_view.mapToScene(main_view.viewport().rect()).boundingRect()
    assert seen.width() < 0.6 * main_view.sceneRect().width() and main_view._marks   # auch links auf das Tag gezoomt
    assert main_view._marks[0].pen().color().name() == main_window.LIGHT.err.lower()
    v.cells[0].cornerWidget().layout().itemAt(0).widget().click()         # Vollbild der Vergleichs-PDF
    app.processEvents()
    assert v.main_tabs is None and len(v.cells) == 1 and v.main_pane in v.folded
    v.maximize(v.panes[0])
    assert v.main_tabs is not None and not v.folded
    app.processEvents()
    panels, aspect = v.view_panels()
    assert [p.title for p in panels] == ["PID-B", "PID-A"] and panels[0].texts and aspect > 0
    assert panels[0].tab_color == multi_viewer.REVIEW_COLOR and panels[1].tab_color != panels[0].tab_color
    assert any(fill and fill[0] > 0.95 and fill[2] < 0.9 for _r, _s, _w, fill, _o in panels[0].rects)   # hellgelb
    out = tmp_path / "view.pdf"
    assert view_pdf.write_view_pdf(out, panels, aspect, "Test") == 2
    with pymupdf.open(out) as doc:
        text = doc[0].get_text()
        assert doc.page_count == 1 and "PID-A" in text and "201-18-050-QI-001?" in text
    full = tmp_path / "full.pdf"
    page.write_full_pdf(results, full)
    with pymupdf.open(full) as doc:
        assert doc.page_count == 2 and all(list(p.annots()) for p in doc)
    page.close_multi_viewer()
    w.close()


def test_multi_viewer_follows_selection(app, tmp_path, monkeypatch):
    """1.0.64: ein Viewer - einfacher Klick Einzelansicht, Doppelklick auf Multi-Tag Multi-Ansicht."""
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path))
    import pymupdf
    from p3d_pdfreader import paths
    from p3d_pdfreader.core.extract import PdfResult, Tag
    from p3d_pdfreader.gui import main_window
    _two_tag_table().save(paths.config_dir())
    src = tmp_path / "a.pdf"
    with pymupdf.open() as doc:
        doc.new_page()
        doc.save(src)
    tags = [Tag(tag=n, type="Instrument", rect=(100, y, 140, y + 10), hits=[(0, (100, y, 140, y + 10))])
            for n, y in (("201-18-050-QI-001", 100), ("PI-002", 200), ("301-30-010-QI-001", 300))]
    w = main_window.MainWindow(app, "test")
    w.results = [PdfResult(path=src, drawing_no="PID-A", tags=tags)]
    w._refresh()
    w.links.set_field("files", "Zeichnungsnr.")
    w.links.set_field("tags", "Tag")
    page = w.page
    page.files.table.setCurrentIndex(page.files.proxy.index(0, 0))
    page.two_tag_button.setChecked(True)
    row = {page.tags.proxy.index(r, 1).data(): r for r in range(page.tags.proxy.rowCount())}
    select = lambda name: page.tags.table.setCurrentIndex(page.tags.proxy.index(row[name], 1))
    select("201-18-050-QI-001")
    w.show()
    page.open_multi_viewer("Instrument", "201-18-050-QI-001")
    assert page.viewer.stack.currentWidget() is page.multi_viewer and page.tags.isHidden()
    assert page.viewer.strip.isHidden() and not page.viewer.single_button.isHidden()
    page.viewer.single_button.click()                   # Knopf Einzelansicht
    assert page.multi_viewer is None and not page.tags.isHidden() and not page.viewer.strip.isHidden()
    page.open_multi_viewer("Instrument", "201-18-050-QI-001")
    select("PI-002")                                    # einfacher Klick, auch auf ein Multi-Tag: Einzelansicht
    assert page.multi_viewer is None and page.viewer.stack.currentWidget() is page.preview
    page.tags.table.doubleClicked.emit(page.tags.proxy.index(row["PI-002"], 1))
    assert page.multi_viewer is not None and page.multi_viewer.title == "PI-002"
    page.tags.table.clicked.emit(page.tags.proxy.index(row["PI-002"], 1))   # einfacher Klick auf dasselbe Tag
    assert page.multi_viewer is None
    page.tags.table.doubleClicked.emit(page.tags.proxy.index(row["301-30-010-QI-001"], 1))
    assert page.multi_viewer is None                     # kein Multi-Eintrag
    select("301-30-010-QI-001")
    assert page.preview._marks
    w.close()


def test_review_stamp(app, tmp_path, monkeypatch):
    """1.0.64: Stempel mit Bereich, Benutzer, Datum, Legende und „NUR ZUM REVIEW“ ueber dem Plankopf; abschaltbar."""
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path))
    import pymupdf
    from p3d_pdfreader.core import redline, stamp, type_filter
    from p3d_pdfreader.core.extract import PdfResult, Tag
    from p3d_pdfreader.gui import last_paths
    for rotation in (0, 90):
        src = tmp_path / f"s{rotation}.pdf"
        with pymupdf.open() as doc:
            page = doc.new_page(width=1191, height=842)
            back = page.derotation_matrix
            page.set_rotation(rotation)
            wide, high = page.rect.width, page.rect.height
            for text, at in (("DRAWING TITLE:", (wide * 0.67, high * 0.83)), ("SIZE:", (wide * 0.957, high * 0.95)),
                             ("NOTES:", (wide * 0.67, high * 0.05))):
                page.insert_text(pymupdf.Point(at) * page.derotation_matrix, text, fontsize=8, rotate=rotation)
            doc.save(src)
        _two_tag_table().__class__(source=str(tmp_path / "Liste.xlsx"), headers=["Tag"], rows=[["A"]]).save(
            __import__("p3d_pdfreader.paths", fromlist=["config_dir"]).config_dir())
        result = PdfResult(path=src, drawing_no="PID-77", revision="C",
                           tags=[Tag(tag="XV-1", type="Armatur", rect=(100, 100, 130, 110)),
                                           Tag(tag="TI-1", type="Instrument", rect=(100, 200, 130, 210))])
        type_filter.activate(["Armatur"])
        try:
            redline.write_redline(result, tmp_path / "r.pdf", layer=False)
        finally:
            type_filter.activate([])
        with pymupdf.open(tmp_path / "r.pdf") as doc:
            page = doc[0]
            # 1.0.76: der Stempel ist ein verschiebbarer Stempelkommentar; zum Lesen in den Seiteninhalt einbacken
            assert [a.type[1] for a in page.annots() if a.info["subject"] == "Review-Stempel"] == ["Stamp"]
            doc.bake()
            page = doc[0]
            text = page.get_text()
            assert "AUTOMATISCHER REVIEW" in text and "Bereich:  Instrument" in text and "Datum:" in text
            assert "doppelt auf dem Blatt" in text and stamp.WATERMARK in text
            assert "Zeichnung:  PID-77   Rev C" in text and "Importliste:  Liste.xlsx" in text and "Stand Liste:" in text
            assert all(field in text for field in stamp.SIGN_FIELDS)
            if rotation == 0:
                block, found = stamp.title_block(page)
                mark = page.search_for(stamp.WATERMARK, quads=True)[0]
                assert found and block.contains(mark.rect.tl + (mark.rect.br - mark.rect.tl) / 2)
                assert mark.ur.y < mark.ul.y                          # Schrift steigt nach rechts
                head = page.search_for("AUTOMATISCHER REVIEW")[0]
                assert head.x1 < 800 and head.y0 < 200                 # oben, links neben der Notizspalte
    last_paths.set_value(stamp.STAMP_KEY, False)
    redline.write_redline(result, tmp_path / "off.pdf", layer=False)
    with pymupdf.open(tmp_path / "off.pdf") as doc:
        doc.bake()
        assert "AUTOMATISCHER" not in doc[0].get_text()


def test_multitag_all_tags_and_selection(app, tmp_path, monkeypatch):
    """1.0.64: korrekte Tags gruen; PDFs ohne Multi-Tag nur mit „alle PDFs“."""
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path))
    import pymupdf
    from main_gui_kit.theme import LIGHT
    from p3d_pdfreader.core import multitag
    from p3d_pdfreader.core.extract import PdfResult, Tag
    from p3d_pdfreader.gui.review_dialog import MULTITAG_COL, ReviewDialog
    src = tmp_path / "b.pdf"
    with pymupdf.open() as doc:
        doc.new_page(width=600, height=400)
        doc.save(src)
    ok = Tag(tag="TI-9", type="Instrument", rect=(100, 100, 140, 110), hits=[(0, (100, 100, 140, 110))])
    result = PdfResult(path=src, drawing_no="PID-B", tags=[ok])
    link = DataLink(_two_tag_table(), {"files": "Zeichnungsnr.", "tags": "Tag"}, two_tag=True)
    assert multitag.write_multitag_pdf(result, tmp_path / "skip.pdf", link, "PID-B") is None
    assert multitag.write_multitag_pdf(result, tmp_path / "all.pdf", link, "PID-B", keep_all=True) == 0
    green = tuple(int(LIGHT.ok[i:i + 2], 16) / 255 for i in (1, 3, 5))
    with pymupdf.open(tmp_path / "all.pdf") as doc:
        colors = [a.colors["stroke"] for a in doc[0].annots() if a.type[1] == "Square"]
        assert len(colors) == 1 and all(abs(a - b) < 0.01 for a, b in zip(colors[0], green))
    dlg = ReviewDialog(0, 3, None, linked=True)
    dlg.set_checked("Projekt", MULTITAG_COL)
    assert dlg.cb_multi_only.isEnabled() and dlg.options().multi_only
    dlg.cb_multi_only.setChecked(False)
    assert not dlg.options().multi_only
    dlg.cb_only_multi_all.setChecked(True)
    assert dlg.options().only_multi_all and not dlg.cb_multi_only.isEnabled()
    dlg.cb_only_multi_all.setChecked(False)
    assert dlg.cb_multi_only.isEnabled()
    assert not ReviewDialog(0, 3, None, linked=False).options().only_multi_all
    assert not multitag.has_multi_tags(result, link, "PID-B")


def test_redline_and_excel_mark_database_multi_tags(app, tmp_path, monkeypatch):
    """1.0.69: Datenbank-Multi-Tags im Redline rot mit Eintrag, in der Review-Excel mit Review-Text; angenommen = gruen."""
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path))
    import pymupdf
    from openpyxl import load_workbook
    from main_gui_kit.theme import LIGHT
    from p3d_pdfreader.core import multitag, redline, review
    from p3d_pdfreader.core.extract import PdfResult, Tag
    from p3d_pdfreader.core.review_store import ReviewStore
    src = tmp_path / "b.pdf"
    with pymupdf.open() as doc:
        doc.new_page()
        doc.save(src)

    def tag(name, y):
        return Tag(tag=name, type="Instrument", rect=(100, y, 140, y + 10), hits=[(0, (100, y, 140, y + 10))])

    result = PdfResult(path=src, drawing_no="PID-B", tags=[tag("QI-001", 100), tag("TI-9", 300)])
    link = DataLink(_two_tag_table(), {"files": "Zeichnungsnr.", "tags": "Tag"}, two_tag=True)
    red = tuple(int(LIGHT.err[i:i + 2], 16) / 255 for i in (1, 3, 5))

    def frames(path):
        with pymupdf.open(path) as doc:
            page = doc[0]
            out = {a.info["subject"].split(" – ")[1]: (tuple(a.colors["stroke"]), a.info["content"])
                   for a in page.annots() if a.type[1] == "Square"}
            texts = [a.info["content"] for a in page.annots() if a.type[1] == "FreeText"]
        return out, texts

    def is_red(color):
        return all(abs(a - b) < 0.01 for a, b in zip(color, red))

    redline.write_redline(result, tmp_path / "plain.pdf", layer=False)
    assert not is_red(frames(tmp_path / "plain.pdf")[0]["QI-001"][0])            # ohne Importliste wie bisher
    redline.write_redline(result, tmp_path / "multi.pdf", layer=False, multi=(link, "PID-B", lambda t: t.tag))
    marks, texts = frames(tmp_path / "multi.pdf")
    assert is_red(marks["QI-001"][0]) and not is_red(marks["TI-9"][0])
    assert "Multi Tag Eintrag in Projekt" in marks["QI-001"][1] and "201-18-050-QI-001?" in marks["QI-001"][1]
    assert any("201-18-050-QI-001?" in t for t in texts)
    store = ReviewStore(src)
    store.set("Instrument", "QI-001", "Review", "OK")
    redline.write_redline(result, tmp_path / "ok.pdf", layer=False, store=store, multi=(link, "PID-B", lambda t: t.tag))
    assert not is_red(frames(tmp_path / "ok.pdf")[0]["QI-001"][0])               # vom Review angenommen
    review.write_review_xlsx(tmp_path / "r.xlsx", [result], multi=lambda r: multitag.comments(link, r, "PID-B"))
    sheet = load_workbook(tmp_path / "r.xlsx")["Review"]
    head = [c.value for c in sheet[1]]
    rows = {row[head.index("Tag")]: row for row in sheet.iter_rows(min_row=2, values_only=True)}
    text = rows["QI-001"][head.index("Review-Kommentar") if "Review-Kommentar" in head else head.index("Review") - 1]
    assert "Multi Tag Eintrag in Projekt" in str(rows["QI-001"]) and rows["QI-001"][head.index("Review")] == "Offen"
    assert "Multi Tag" not in str(rows["TI-9"]) and text


def test_name_filter_core():
    from p3d_pdfreader.core import name_filter as nf
    names = ["SGOPS-P-CU1-PID-00-UWWX-002.pdf", "SGOPS-P-DL1-PID-00-EQPM-001.pdf",
             "SGOPS-P-DL1-PID-00-EQPM-005 (2).pdf", "SGOPS-P-DL1-PID-00-EQPM-001_SHEET 2.pdf"]
    found = dict(nf.segments(names))
    assert sorted(found) == [2, 5, 6, 7]                       # SGOPS, P, PID, 00 haben nur einen Wert
    assert [v for v, _n in found[6]] == ["001", "002", "005"] and found[7][-1] == (nf.NONE, 3)
    assert nf.matches(names[1], {2: {"DL1"}, 5: {"EQPM"}}) and not nf.matches(names[0], {2: {"DL1"}})
    assert nf.prune({2: {"DL1", "XX"}, 5: {"YY"}}, names) == {2: {"DL1"}}


def test_file_selection_in_window(app, tmp_path, monkeypatch):
    """1.0.71: Haken und Namensfilter bestimmen, welche PDFs geprueft werden; Mausklick laedt erst beim Doppelklick."""
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path))
    from p3d_pdfreader.core.extract import PdfResult, Tag
    from p3d_pdfreader.gui import last_paths, main_window
    from p3d_pdfreader.gui.file_selection import NameFilterDialog
    w = main_window.MainWindow(app, "test")
    w.results = [PdfResult(path=tmp_path / f"SG-{area}-EQPM-{n}.pdf", tags=[Tag(tag=f"{area}-{n}", type="Equipment")])
                 for area, n in (("CU1", "002"), ("DL1", "001"), ("DL1", "002"))]
    w._refresh()
    app.processEvents()
    files = w.page.files
    active = files.headers.index("Aktiv")
    assert [r[active] for r in files.rows()] == ["ja"] * 3 and len(w.all_page.tags.rows()) == 3
    # Auswahl per Programm bzw. Pfeiltasten laedt auch, wenn die Zeile auf „Aktiv“ steht (1.0.84: nach dem Einlesen)
    files.table.selectRow(2)
    assert w.page._store_result is w.results[2]
    # Mausklick/Strg-Klick laedt nicht, Doppelklick laedt
    w.page.files.table.setCurrentIndex(files.proxy.index(0, 0))
    assert w.page._store_result is w.results[0]
    monkeypatch.setattr(QApplication, "keyboardModifiers", staticmethod(lambda: Qt.ControlModifier))
    files.table.setCurrentIndex(files.proxy.index(1, 0))
    assert w.page._store_result is w.results[0]
    files.table.doubleClicked.emit(files.proxy.index(1, 0))
    assert w.page._store_result is w.results[1] and files.proxy.sourceModel().loaded_row == 1
    monkeypatch.undo()
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path))
    model = files.proxy.sourceModel()
    assert model.setData(model.index(1, active), Qt.Unchecked, Qt.CheckStateRole)
    w._apply_selection()
    assert [r.name for r in w.active_results()] == ["SG-CU1-EQPM-002.pdf", "SG-DL1-EQPM-002.pdf"]
    assert len(w.all_page.tags.rows()) == 2 and last_paths.get_value("files_inactive") == ["SG-DL1-EQPM-001.pdf"]
    dlg = NameFilterDialog([r.name for r in w.results], {}, w)
    assert sorted(dlg.lists) == [1, 3] and dlg.selection() == {}
    dlg.lists[1].item(0).setCheckState(Qt.Unchecked)             # CU1 weg
    w.set_name_filter(dlg.selection())
    w._apply_selection()
    assert files.proxy.rowCount() == 2 and w.name_filter_button.property("filtered")
    assert [r.name for r in w.active_results()] == ["SG-DL1-EQPM-002.pdf"]
    assert "AUSWAHL" in w.page.header.text_box.itemAt(0).widget().text()
    w.set_shown_active(False)                                    # nur die angezeigten
    assert w.active_results() == [] and "SG-CU1-EQPM-002.pdf" not in w.selection.inactive
    w.set_shown_active(True)
    assert len(w.active_results()) == 2
    w.name_filter_button._clear()                                # Doppelklick: Filter loeschen
    assert files.proxy.rowCount() == 3 and not w.name_filter_button.property("filtered")
    w.close()
