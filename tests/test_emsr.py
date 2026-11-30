"""EMSR-TAG: blaue Callouts mit den markierten Spalten der Importliste (1.0.75)."""
import pymupdf
import pytest
from PySide6.QtWidgets import QApplication

from p3d_pdfreader.core import emsr, multitag, redline
from p3d_pdfreader.core.data_link import DataLink, ImportTable
from p3d_pdfreader.core.extract import PdfResult, Tag


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def _table() -> ImportTable:
    rows = [["PID-A", "203-08-076-XV301", "XV301", "203"], ["PID-A", "203-08-076-XV302", "XV302", "204"]]
    return ImportTable(headers=["P&ID No.", "Tag", "TAG PID", "Building"], rows=rows, link1="P&ID No.", link2="Tag")


def _result(tmp_path) -> PdfResult:
    src = tmp_path / "a.pdf"
    with pymupdf.open() as doc:
        page = doc.new_page(width=600, height=400)
        page.insert_text((102, 110), "XV301")
        page.insert_text((302, 210), "TI-9")
        doc.save(src)
    tags = [Tag(tag=name, type="Instrument", rect=rect, hits=[(0, rect)])
            for name, rect in (("XV301", (100, 100, 135, 112)), ("TI-9", (300, 200, 330, 212)))]
    return PdfResult(path=src, drawing_no="PID-A", tags=tags)


def _link() -> DataLink:
    return DataLink(_table(), {"files": "Zeichnungsnr.", "tags": "Tag"}, two_tag=True)


def test_selected_columns(tmp_path, monkeypatch):
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path / "home"))
    from p3d_pdfreader.gui import last_paths
    result, link = _result(tmp_path), _link()

    def lines():
        return [(t.tag, text) for t, text, _red in emsr.entries(result, link, result.tags, "PID-A")
                if t.tag != "TI-9"]

    assert emsr.selected(link) == ["imp:Tag"]                               # Standard: Gesamt-Tag der Liste
    assert lines() == [("XV301", ["203-08-076-XV301"])]
    assert [(t.tag, text, red) for t, text, red in emsr.entries(result, link, result.tags, "PID-A")
            if t.tag == "TI-9"] == [("TI-9", ["TI-9: nicht in Importliste"], True)]     # Bemerkung, rot
    last_paths.set_value(emsr.STATE_KEY, ["imp:Building", "Tag"])
    assert lines() == [("XV301", ["XV301\n203"])]                           # untereinander, Tool-Spalten zuerst
    note = next(n for n in multitag.notes_for(result, link, "PID-A", with_emsr=True) if n.tag == "XV301")
    assert note.lines == ["XV301", "203"] and note.content == "XV301\n203"
    last_paths.set_value(emsr.STATE_KEY, [])
    assert lines() == []                                                    # nichts markiert = aus


def test_redline_blue_callout_on_layer(tmp_path, monkeypatch):
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path / "home"))
    result, link = _result(tmp_path), _link()
    out = tmp_path / "r.pdf"
    redline.write_redline(result, out, layer=False, multi=(link, "PID-A", lambda t: t.tag))
    with pymupdf.open(out) as doc:
        assert [o["name"] for o in doc.get_ocgs().values()] == [emsr.LAYER]  # auch ohne Review-Ebene
        page = doc[0]                                      # Seite halten, solange die Kommentare gelesen werden
        annots = list(page.annots())
        callouts = [a for a in annots if a.info["subject"] == f"{emsr.LAYER} – XV301"]
        assert [a.info["content"] for a in callouts] == ["203-08-076-XV301"]
        frame = next(a for a in annots if a.type[1] == "Square" and a.info["subject"].endswith("TI-9"))
        assert not frame.get_oc()
        framed = next(a for a in annots if a.type[1] == "Square" and a.info["subject"].endswith("XV301"))
        assert framed.colors["stroke"] == pytest.approx(redline._rgb(multitag.LIGHT.ok), abs=0.01)   # OK = gruen
        assert callouts[0].get_oc()


def test_viewer_notes_and_full_pdf(tmp_path, monkeypatch):
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path / "home"))
    result, link = _result(tmp_path), _link()
    assert multitag.notes_for(result, link, "PID-A") == []
    notes = [n for n in multitag.notes_for(result, link, "PID-A", with_emsr=True) if n.tag != "TI-9"]
    assert [(n.emsr, n.lines) for n in notes] == [(True, ["203-08-076-XV301"])]
    assert notes[0].key.startswith(emsr.LAYER + "|")
    out = tmp_path / "full.pdf"
    assert multitag.write_multitag_pdf(result, out, link, "PID-A", keep_all=True) == 0   # auch Multi-Tag-PDF
    with pymupdf.open(out) as doc:
        assert any(a.info["content"] == "203-08-076-XV301" for a in doc[0].annots())


def test_header_menu_marks_column(app, tmp_path, monkeypatch):
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path))
    from p3d_pdfreader import paths
    from p3d_pdfreader.core.tables import TAG_COLS
    from p3d_pdfreader.gui import main_window
    _table().save(paths.config_dir())
    w = main_window.MainWindow(app, "test")
    w.results = [_result(tmp_path)]
    w._refresh()
    w.links.set_field("files", "Zeichnungsnr.")
    w.links.set_field("tags", "Tag")
    w.page.files.table.setCurrentIndex(w.page.files.proxy.index(0, 0))
    headers = w.page.tags.headers
    listed = headers.index("Tag (Liste)")
    assert w.links._emsr_columns(TAG_COLS, headers) == {listed}
    w.links._set_emsr("Tag", True, w.page.tags)
    assert w.links._emsr_columns(TAG_COLS, headers) == {listed, headers.index("Tag")}
    w.links._set_emsr("imp:Tag", False, w.page.tags)
    assert w.links._emsr_columns(TAG_COLS, headers) == {headers.index("Tag")}
    w.close()


def test_comments_never_overlap(tmp_path, monkeypatch):
    """1.0.76: auch viele grosse Eintraege dicht nebeneinander ueberdecken sich nicht."""
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path / "home"))
    src = tmp_path / "d.pdf"
    with pymupdf.open() as doc:
        doc.new_page(width=1191, height=842)
        doc.save(src)
    rows = [[f"PID-{n}", f"203-17-145-LIT-{i}" + ("?" if n else "")] for i in range(12) for n in range(6)]
    link = DataLink(ImportTable(headers=["P&ID No.", "Tag"], rows=rows, link1="P&ID No.", link2="Tag"),
                    {"tags": "Tag"}, two_tag=True)
    tags = []
    for i in range(12):
        rect = (420 + 45 * (i % 6), 300 + 40 * (i // 6), 450 + 45 * (i % 6), 320 + 40 * (i // 6))
        tags.append(Tag(tag=f"LIT-{i}", type="Instrument", rect=rect, hits=[(0, rect)]))
    result = PdfResult(path=src, drawing_no="PID-0", tags=tags)
    notes = multitag.notes_for(result, link, with_emsr=True)
    rects = [pymupdf.Rect(n.rect) for n in notes]
    assert len(rects) == 24
    assert not [(a, b) for a in range(24) for b in range(a + 1, 24) if rects[a].intersects(rects[b])]


def test_duplicate_tag_is_written_red(tmp_path, monkeypatch):
    """1.0.77: doppelte bzw. Multi-Tags stehen rot (Tabelle und EMSR-TAG), sonst blau."""
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path / "home"))
    result, link = _result(tmp_path), _link()
    tag = result.tags[0]
    assert [n.color for n in multitag.notes_for(result, link, "PID-A", with_emsr=True)
            if n.tag == "XV301"] == [multitag.LIGHT.accent]
    tag.count, tag.hits = 2, [tag.rect, tag.rect]
    tag.hits = [(0, tag.rect), (0, (100, 300, 135, 312))]
    emsr_notes = [n for n in multitag.notes_for(result, link, "PID-A", with_emsr=True) if n.tag == "XV301"]
    assert emsr_notes and all(n.color == multitag.LIGHT.err for n in emsr_notes)


def test_duplicate_tag_text_turns_red_in_pdf(tmp_path, monkeypatch):
    """1.0.78: die Schrift doppelter Tags erscheint rot, einfache bleiben schwarz."""
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path / "home"))
    src, out = tmp_path / "t.pdf", tmp_path / "r.pdf"
    with pymupdf.open() as doc:
        page = doc.new_page(width=300, height=200)
        for y in (40, 100, 160):
            page.insert_text((40, y), "HHHH", fontsize=20, fontname="hebo")
        doc.save(src)
    rects = [(40, y - 16, 95, y + 1) for y in (40, 100, 160)]
    dup = Tag(tag="HHHH", type="Instrument", count=2, rect=rects[0], hits=[(0, rects[0]), (0, rects[1])])
    one = Tag(tag="JJJJ", type="Instrument", rect=rects[2], hits=[(0, rects[2])])
    redline.write_redline(PdfResult(path=src, tags=[dup, one]), out)
    with pymupdf.open(out) as doc:
        def colors(rect):
            pix = doc[0].get_pixmap(clip=pymupdf.Rect(rect), matrix=pymupdf.Matrix(4, 4), annots=False)
            return {pix.pixel(x, y) for x in range(pix.width) for y in range(pix.height)}

        red = tuple(round(v * 255) for v in redline._rgb(multitag.LIGHT.err))
        near = lambda a, b: all(abs(p - q) <= 3 for p, q in zip(a, b))  # noqa: E731
        assert any(near(c, red) for c in colors(rects[0])) and (0, 0, 0) not in colors(rects[0])
        assert (0, 0, 0) in colors(rects[2])


def test_question_mark_in_list_value_is_a_project_finding(tmp_path, monkeypatch):
    """1.0.79: „301-30-?-XV-100“ ist im Projektmodus ein Befund, das Doppel-Kennzeichen „?“ am Ende
    ist „mehrfach vorhanden“ (1.1.0)."""
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path / "home"))
    from p3d_pdfreader.core import list_check, review_store

    class Base:                                              # Projektpruefung: das PDF-Tag selbst ist in Ordnung
        def columns(self, _type, _tag, _count=1):
            return ["OK", "PDF_INSTRUMENT"]

    rows = [["PID-A", "301-30-?-XV-100"], ["PID-A", "301-30-010-XV-101?"]]
    link = DataLink(ImportTable(headers=["P&ID No.", "Tag"], rows=rows, link1="P&ID No.", link2="Tag"),
                    {"files": "Zeichnungsnr.", "tags": "Tag"}, two_tag=True)
    result = PdfResult(path=tmp_path / "x.pdf", drawing_no="PID-A")
    checker = list_check.bind(list_check.ListChecker(Base(), lambda: (link, link.fields)), result)
    status, hint = checker.columns("Instrument", "XV-100")
    assert status == list_check.INCOMPLETE and "301-30-?-XV-100" in hint
    assert checker.columns("Instrument", "XV-101") == ["mehrfach vorhanden", "PDF_INSTRUMENT"]
    assert checker.columns("Instrument", "XV-999") == ["OK", "PDF_INSTRUMENT; Nicht in Importliste"]
    assert review_store.is_faulty(Tag(tag="XV-100", type="Instrument"), None, checker)
    assert review_store.is_faulty(Tag(tag="XV-101", type="Instrument"), None, checker)
    assert not review_store.is_faulty(Tag(tag="XV-999", type="Instrument"), None, checker)
    # Doppelwert: Review leer/„OK“ erscheint als Korrektur, andere Werte bleiben
    for stored, shown in (("", "Korrektur erforderlich"), ("OK", "Korrektur erforderlich"), ("Klärung", "Klärung")):
        assert review_store.shown_review([stored], checker, "Instrument", "XV-101") == [shown]
        assert review_store.shown_review([stored], checker, "Instrument", "XV-999") == [stored]
    # Tabelle: der Multi-Tag-Hinweis steht nur in „Kommentar“
    from p3d_pdfreader.core import tables
    result.tags = [Tag(tag="XV-101", type="Instrument")]
    row = tables.base_rows(result, result.tags, None, list_check.ListChecker(Base(), lambda: (link, link.fields)),
                           False, link, link.fields)[0]
    assert row[tables.TAG_COLS.index(tables.COMMENT)] == "Multi Tag Eintrag in Projekt"
    assert row[tables.CHECK_COL:tables.CHECK_COL + 2] == ["mehrfach vorhanden", "PDF_INSTRUMENT"]


def test_valve_and_instrument_with_own_tag_and_not_relevant(tmp_path, monkeypatch):
    """1.1.0: Ventil und Instrument mit je eigenem Tag = nicht verbunden; nur „Nicht relevant“ nimmt den Befund weg."""
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path / "home"))
    from p3d_pdfreader.core import list_check, review_store, tables

    class Base:
        def columns(self, _type, _tag, _count=1):
            return ["OK", "PDF_INSTRUMENT"]

        def is_fault(self, _type, _tag):
            return False

    rows = [["PID-A", "203-17-331-XV524", "Control Valve"], ["PID-A", "203-17-331-XV-524", "Primary Accessible DCS"],
            ["PID-A", "203-17-331-XV-600", "Primary Accessible DCS"], ["PID-B", "203-17-331-XV600", "Control Valve"]]
    link = DataLink(ImportTable(headers=["P&ID No.", "Tag", "Class Name"], rows=rows, link1="P&ID No.", link2="Tag"),
                    {"files": "Zeichnungsnr.", "tags": "Tag"}, two_tag=True)
    tags = [Tag(tag="XV-524", type="Instrument", count=2), Tag(tag="XV-600", type="Instrument")]
    result = PdfResult(path=tmp_path / "x.pdf", drawing_no="PID-A", tags=tags)
    checker = list_check.ListChecker(Base(), lambda: (link, link.fields))
    row, other = tables.base_rows(result, tags, None, checker, False, link, link.fields)
    assert row[tables.CHECK_COL] == list_check.SPLIT_STATUS and list_check.SPLIT_NOTE in row[tables.TAG_COLS.index(tables.COMMENT)]
    assert other[tables.CHECK_COL] == "OK"                          # Ventil nur auf einer anderen Zeichnung
    bound = list_check.bind(checker, result)
    store = review_store.ReviewStore(result.path)
    assert not store.autofill_ok("Instrument", "XV-524", "", bound.columns("Instrument", "XV-524")[0])
    store.set("Instrument", "XV-524", "Review", "OK")
    assert review_store.is_faulty(tags[0], store, bound)
    assert review_store.shown_review(store.values("Instrument", "XV-524"), bound, "Instrument", "XV-524")[0] \
        == "Korrektur erforderlich"
    assert emsr.entries(result, link, tags, "PID-A", store=store)[0][2]
    store.set("Instrument", "XV-524", "Review", "Nicht relevant")
    assert not review_store.is_faulty(tags[0], store, bound) and review_store.open_tags(tags, store) == tags[1:]
    assert review_store.shown_review(store.values("Instrument", "XV-524"), bound, "Instrument", "XV-524")[0] \
        == "Nicht relevant"
    entry = emsr.entries(result, link, tags, "PID-A", store=store)[0]
    assert not entry[2] and list_check.SPLIT_NOTE not in entry[1]
    # nicht in den Exportlisten: Tag-Export, Review-Excel, Reviewtabelle der PDF
    from p3d_pdfreader.core import export, review, review_table
    for tag in tags:
        tag.hits = [(0, (0, 0, 10, 10))]
    store.set("Instrument", "XV-600", "Review", "OK")
    store.save()
    assert [r[3] for r in export.tag_rows([result])] == ["XV-600"]
    assert [r[5] for r in review.review_rows(result)] == ["XV-600"]
    assert [r[3] for r in review_table.build(result, tags, store).rows] == ["XV-600"]


def test_review_column_shows_nok_red_and_bold(app):
    """1.1.0: statt „Korrektur erforderlich“ steht „NOK“ rot und fett; gespeichert bleibt der Wert."""
    from PySide6.QtCore import Qt
    from p3d_pdfreader.core.tables import FIRST_FIELD, TAG_COLS
    from p3d_pdfreader.gui.main_window import ReviewModel
    row = ["Instrument", "XV-1", 1] + [""] * (len(TAG_COLS) - 3)
    row[FIRST_FIELD] = "Korrektur erforderlich"
    model = ReviewModel(list(TAG_COLS), [row], 2, first_field=FIRST_FIELD)
    cell = model.index(0, FIRST_FIELD)
    assert model.data(cell, Qt.DisplayRole) == "NOK" and model.data(cell, Qt.EditRole) == "Korrektur erforderlich"
    assert model.data(cell, Qt.FontRole).bold() and model.data(cell, Qt.ForegroundRole) is not None
    assert ReviewModel._stored("NOK") == "Korrektur erforderlich"


def test_excel_export_like_the_tag_table(app, tmp_path, monkeypatch):
    """1.1.0: „Export Excel“ = Tag-Tabelle wie eingestellt; ausgeblendete Spalten fehlen und bleiben ausgeblendet."""
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path / "home"))
    from openpyxl import load_workbook
    from p3d_pdfreader.core.tables import SCAN_COL, TAG_COLS
    from p3d_pdfreader.gui import main_window
    w = main_window.MainWindow(app, "test")
    w.results = [_result(tmp_path)]
    w._refresh()
    w.page.files.table.setCurrentIndex(w.page.files.proxy.index(0, 0))
    w.page.scan_button.setChecked(True)
    view = w.page.tags.table
    view.setColumnHidden(TAG_COLS.index("Seiten"), True)
    view.setColumnHidden(SCAN_COL, True)                       # Schriftfeld-Spalte selbst ausgeblendet
    w.page._only_duplicates()
    for _ in range(5):
        app.processEvents()
    assert view.isColumnHidden(SCAN_COL) and view.isColumnHidden(TAG_COLS.index("Seiten"))
    out = tmp_path / "e.xlsx"
    w.write_export_xlsx(out, w.results)
    book = load_workbook(out)
    head = [c.value for c in book["Tags"][1]]
    assert head[:2] == ["PDF", "Zeichnungsnr."] and "Tag" in head
    assert "Seiten" not in head and TAG_COLS[SCAN_COL] not in head and book["Tags"].max_row == 3
    w.close()


def test_comment_column_stamp_preview_and_sorted_bulk(app, tmp_path, monkeypatch):
    """1.0.80: Spalte „Kommentar“, Stempel im Viewer, Bulk-Ausgabe in Ordner nach Ersteller."""
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path / "home"))
    from p3d_pdfreader import paths
    from p3d_pdfreader.core.tables import COMMENT, TAG_COLS
    from p3d_pdfreader.gui import main_window
    from p3d_pdfreader.gui.review_dialog import ReviewOptions
    _table().save(paths.config_dir())
    w = main_window.MainWindow(app, "test")
    result = _result(tmp_path)
    result.checked = "R.CORNA"
    w.results = [result]
    w._refresh()
    w.links.set_field("files", "Zeichnungsnr.")
    w.links.set_field("tags", "Tag")
    w.page.files.table.setCurrentIndex(w.page.files.proxy.index(0, 0))
    comments = {r[1]: r[TAG_COLS.index(COMMENT)] for r in w.page.tags.rows()}
    assert comments == {"XV301": "", "TI-9": "Nicht in Importliste"}
    w.page.refresh_notes()
    assert w.page.preview._stamp_item is not None
    monkeypatch.setattr(main_window.QMessageBox, "question", lambda *a, **k: main_window.QMessageBox.No)
    folder = w.run_review([result], ReviewOptions(redline_in=("Ersteller",), excel_total=False, subfolder=False,
                                                  folder=str(tmp_path / "out")))
    assert [p.parent.relative_to(folder).as_posix() for p in folder.rglob("*_Redline_*.pdf")] == [
        "Ersteller/ohne_Ersteller/Redline"]
    # alle drei Ablagen in einem Lauf; ohne Autofill bleiben die Reviews unveraendert
    stored = dict(w.page.store.entries) if hasattr(w.page.store, "entries") else None
    dirty = w.page.store.dirty
    folder = w.run_review([result], ReviewOptions(redline_in=("Projekt", "WPO", "Ersteller"), excel_each=True,
                                                  subfolder=False, folder=str(tmp_path / "all")))
    tree = sorted(p.parent.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file())
    assert tree == [".", "Ersteller/ohne_Ersteller/Excel", "Ersteller/ohne_Ersteller/Redline", "Projekt/Excel",
                    "Projekt/Redline", "WPO/R.CORNA/Excel", "WPO/R.CORNA/Redline"]
    assert w.page.store.dirty == dirty and (stored is None or dict(w.page.store.entries) == stored)
    w.page.store.dirty = False
    w.close()


def test_stamp_can_be_moved_and_keeps_position(app, tmp_path, monkeypatch):
    """1.0.81: Stempel im Viewer verschiebbar; die Lage gilt auch in der erzeugten PDF."""
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path / "home"))
    from PySide6.QtWidgets import QGraphicsItem
    from p3d_pdfreader.gui import main_window
    w = main_window.MainWindow(app, "test")
    result = _result(tmp_path)
    w.results = [result]
    w._refresh()
    w.page.files.table.setCurrentIndex(w.page.files.proxy.index(0, 0))
    w.page.refresh_notes()
    item = w.page.preview._stamp_item
    assert item.flags() & QGraphicsItem.ItemIsMovable
    w.page.preview.note_moved.emit(item.key, 40.0, 250.0)
    for _ in range(5):
        app.processEvents()
    scale = w.page.preview._scale
    pos = w.page.preview._stamp_item.pos()
    assert abs(pos.x() / scale - 40) < 1
    out = tmp_path / "s.pdf"
    redline.write_redline(result, out, **w.redline_multi(result))
    with pymupdf.open(out) as doc:
        page = doc[0]
        annot = next(a for a in page.annots() if a.type[1] == "Stamp")
        assert abs(annot.rect.x0 - pos.x() / scale) < 2 and abs(annot.rect.y0 - pos.y() / scale) < 3
    w.close()


def test_bulk_dialog_matrix_preview_and_saved_choice(app, tmp_path, monkeypatch):
    """1.1.1: Ablage x Ausgabe als Haken-Tabelle, Vorschau, Uebernahme der alten Auswahl."""
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path / "home"))
    from p3d_pdfreader.gui.review_dialog import MULTITAG_COL, REDLINE_COL, ReviewDialog, ReviewOptions
    box = ReviewDialog(1, 3, group_names=lambda by, only: {"A", "B"})
    assert box.options().redline_in == ("Projekt",) and not box.options().autofill
    box.set_checked("WPO", REDLINE_COL)
    box.set_checked("WPO", MULTITAG_COL)                     # ohne Datenlink 2 gesperrt
    assert box.options().redline_in == ("Projekt", "WPO")
    assert "WPO\\" in box.preview.text() and "2 " in box.preview.text()
    box.set_checked("Projekt", REDLINE_COL, False)
    box.set_checked("WPO", REDLINE_COL, False)
    box.cb_excel_total.setChecked(False)
    assert not box.start.isEnabled()
    old = ReviewOptions.from_saved({"redline": True, "multitag": True, "sort_by": "WPO"})
    assert old.redline_in == old.multitag_in == ("WPO",)
    assert ReviewOptions.from_saved({"redline": False, "sort_by": ""}).redline_in == ()


def test_bulk_layout_folders_copies_and_no_empty_dirs(tmp_path):
    """1.1.1: je Ablage Unterordner je Art, eine Erzeugung plus Kopien, keine leeren Ordner."""
    from pathlib import Path
    from p3d_pdfreader.core import bulk_layout as bl
    places = bl.folders(("WPO", "Projekt"), {"WPO": "R.CORNA"}, bl.REDLINE)
    assert [p.as_posix() for _s, p in places] == ["Projekt/Redline", "WPO/R.CORNA/Redline"]
    calls = []
    targets = [tmp_path / p / "a.pdf" for _s, p in places]
    _value, files = bl.deliver(lambda t: calls.append(t.write_text("x")), targets, tmp_path)
    assert len(calls) == 1 and files == targets and all(f.read_text() == "x" for f in files)
    empty = tmp_path / "Ersteller" / "T" / "MultiTag" / "a.pdf"
    assert bl.deliver(lambda t: None, [empty], tmp_path)[1] == [] and not (tmp_path / "Ersteller").exists()
    stems = bl.unique_stems([Path("x/A.pdf"), Path("y/a.pdf"), Path("z/a_2.pdf")])
    assert list(stems.values()) == ["A", "a_2", "a_2_2"]
    assert bl.wpo_name(["", "", "K"], "R") == "R" and bl.wpo_name([], "R") == "R"
    assert bl.safe_name("a/b. ", "x") == "a_b" and bl.safe_name("", "ohne_WPO") == "ohne_WPO"


def test_faulty_tag_text_turns_red_without_comment(tmp_path, monkeypatch):
    """1.0.83: Fehler (hier „?“ im Listenwert) faerbt die Tag-Schrift im Seiteninhalt rot, auch ohne Kommentare."""
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path / "home"))
    src, out = tmp_path / "q.pdf", tmp_path / "o.pdf"
    with pymupdf.open() as doc:
        page = doc.new_page(width=600, height=400)
        page.insert_text((100, 110), "XV-100", fontsize=20, fontname="hebo")
        page.insert_text((300, 110), "XV-101", fontsize=20, fontname="hebo")
        doc.save(src)
    rows = [["PID-A", "301-30-?-XV-100"], ["PID-A", "301-30-010-XV-101"]]
    link = DataLink(ImportTable(headers=["P&ID No.", "Tag"], rows=rows, link1="P&ID No.", link2="Tag"),
                    {"files": "Zeichnungsnr.", "tags": "Tag"}, two_tag=True)
    rects = [(100, 94, 175, 111), (300, 94, 375, 111)]
    tags = [Tag(tag=f"XV-10{i}", type="Instrument", rect=rect, hits=[(0, rect)]) for i, rect in enumerate(rects)]
    result = PdfResult(path=src, drawing_no="PID-A", tags=tags)
    for write in (lambda: redline.write_redline(result, out, multi=(link, "PID-A", lambda t: t.tag)),
                  lambda: multitag.write_multitag_pdf(result, out, link, "PID-A", keep_all=True)):
        write()
        with pymupdf.open(out) as doc:
            def black(rect):
                pix = doc[0].get_pixmap(clip=pymupdf.Rect(rect), matrix=pymupdf.Matrix(4, 4), annots=False)
                return any(pix.pixel(x, y) == (0, 0, 0) for x in range(pix.width) for y in range(pix.height))

            assert not black(rects[0]) and black(rects[1])


def test_multi_viewer_zooms_to_the_tag(app, tmp_path, monkeypatch):
    """1.0.85: jedes Feld der Multi-Ansicht zeigt das Umfeld des Tags, nicht die ganze Zeichnung."""
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path / "home"))
    import time
    from PySide6.QtCore import QPointF
    from p3d_pdfreader.gui.multi_viewer import MultiReviewViewer
    src = tmp_path / "a1.pdf"
    with pymupdf.open() as doc:
        doc.new_page(width=2384, height=1684)
        doc.save(src)
    rect = (1500, 1200, 1530, 1220)
    tag = Tag(tag="XV740", type="Instrument", rect=rect, hits=[(0, rect)])
    result = PdfResult(path=src, tags=[tag])
    refs = [multitag.Reference(f"PID-{i}", ["x"], result, tag) for i in range(3)]
    viewer = MultiReviewViewer("XV740", refs[0], refs[1:])
    viewer.resize(1600, 900)
    viewer.show()
    viewer.activate()                                       # wie im Hauptfenster: laedt die sichtbaren Felder
    end = time.time() + 0.8
    while time.time() < end:
        app.processEvents()
    for pane in viewer.visible_panes():
        view = pane.preview
        seen = view.mapToScene(view.viewport().rect()).boundingRect()
        assert seen.width() / view.sceneRect().width() < 0.2
        center = QPointF((rect[0] + rect[2]) / 2 * view._scale, (rect[1] + rect[3]) / 2 * view._scale)
        assert seen.contains(center)
    viewer.close()
