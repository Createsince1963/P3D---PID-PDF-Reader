"""Ausgaben und Aktionen des Web-Servers: duenne Huellen um ``core``. Dateien entstehen in einem Temp-Ordner und gehen
als Download an den Browser; die Original-PDFs werden nur gelesen. PyMuPDF ist nicht threadsicher - jeder Zugriff laeuft
ueber ``PDF_LOCK``. Geschrieben wird nur der Review-Speicher (wie "Review speichern")."""
from __future__ import annotations

import io
import re
import tempfile
import threading
import zipfile
from pathlib import Path

from ..core import data_link, list_check, tables, type_filter
from ..core.patterns import TAG_TYPES
from ..core.review_store import ReviewStore, key
from ..paths import file_timestamp
from . import context

PDF_LOCK = threading.RLock()
MAX_COLUMNS, MAX_ROWS, MAX_PANELS, MAX_ITEMS = 120, 100_000, 24, 5000
NO_LINK = "Dafür braucht der Server eine Importliste mit Datenlink 2 (in der Desktop-App am Server-PC einstellen)."


class HttpError(Exception):
    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status


def _stem(result) -> str:
    return re.sub(r"[^\w.\- ]", "_", result.path.stem)


def _select_tags(result, keys) -> list:
    """``keys`` = [[Typ, Tag], ...] (z. B. gefilterte Tabelle) oder None = alle Tags."""
    if keys is None:
        return result.tags
    wanted = {(str(k[0]), str(k[1])) for k in keys if isinstance(k, (list, tuple)) and len(k) == 2}
    return [t for t in result.tags if (t.type, t.tag) in wanted]


def _need_link(shared: context.Shared) -> None:
    if not shared.active(2):
        raise HttpError(400, NO_LINK)


def _remarks():
    """Bemerkungen aus der Importliste fuer die Review-Excel (wie in der Desktop-App)."""
    from ..core import multitag
    shared = context.Shared()
    if not shared.active(2):
        return None

    def of(result) -> dict:
        link, file_value, value_of = tables.multitag_input(result, shared.table, shared.fields)
        out = multitag.comments(link, result, file_value, value_of)
        for key_, remark in list_check.remarks(link, result.tags, file_value, value_of).items():
            out[key_] = "; ".join(v for v in (out.get(key_, ""), remark) if v)
        return out

    return of


# ---- Redline, Review-Excel, Export -------------------------------------------------------------------------------
def build_redline(result, keys=None, checker=None, monochrome: bool = False, table=False,
                  shared=None) -> tuple[str, bytes]:
    from ..core.redline import write_redline
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "redline.pdf"
        linked = (tables.multitag_input(result, shared.table, shared.fields)
                  if shared is not None and shared.active(2) else None)
        with PDF_LOCK:
            write_redline(result, out, _select_tags(result, keys), checker=checker, monochrome=monochrome, table=table,
                          emsr_input=linked)
        return f"{_stem(result)}_Redline_{file_timestamp()}.pdf", out.read_bytes()


def build_review(results: list, keys_by_id: dict | None = None, name: str = "", checker=None) -> tuple[str, bytes]:
    from ..core.review import write_review_xlsx
    tags_by_pdf = {r.path: _select_tags(r, keys_by_id[i]) for i, r in results if keys_by_id and i in keys_by_id}
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "review.xlsx"
        write_review_xlsx(out, [r for _i, r in results], tags_by_pdf, checker, _remarks())
        stem = name or (_stem(results[0][1]) if len(results) == 1 else "Review_gesamt")
        return f"{stem}_Review_{file_timestamp()}.xlsx", out.read_bytes()


def build_export_xlsx(results: list, checker=None) -> tuple[str, bytes]:
    from ..core.export import write_xlsx
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "export.xlsx"
        write_xlsx(out, results, checker, _remarks())
        return f"PDF_Reader_Export_{file_timestamp()}.xlsx", out.read_bytes()


def build_export_csv(results: list, checker=None) -> tuple[str, bytes]:
    """ZIP mit Tags-CSV und ``_Dateien.csv`` (``;``, UTF-8 mit BOM) wie in der Desktop-App."""
    from ..core.export import FILE_HEADERS, file_rows, tag_headers, tag_rows, write_csv
    stamp = file_timestamp()
    buf = io.BytesIO()
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, headers, rows in ((f"PDF_Reader_Tags_{stamp}.csv", tag_headers(False, checker),
                                     tag_rows(results, False, checker)),
                                    (f"PDF_Reader_Tags_{stamp}_Dateien.csv", FILE_HEADERS, file_rows(results))):
            zf.write(write_csv(Path(tmp) / name, headers, rows), name)
    return f"PDF_Reader_CSV_{stamp}.zip", buf.getvalue()


def table_view(result, shared: context.Shared, view: context.View, spec):
    """Reviewtabelle an PDF-Kopien: ``False`` ohne, ``True`` mit Standardspalten, sonst die Spalten der Browser-Tabelle
    (``spec`` = [{"label", "width"}, ...]). Die Zellwerte kommen aus ``core``, nicht aus dem Browser."""
    from ..core import review_table
    if not spec:
        return False
    if not isinstance(spec, list):
        return True
    extra = ["Treffer", *shared.link.columns] if shared.linked() and view.link_cols else []
    heads = tables.TAG_COLS + extra
    columns, widths, headers = [], [], []
    for item in spec[:MAX_COLUMNS]:
        label = str(item.get("label", "")) if isinstance(item, dict) else ""
        if item.get("imp") and label in extra:
            columns.append(len(tables.TAG_COLS) + extra.index(label))
        elif not item.get("imp") and label in tables.TAG_COLS:
            columns.append(tables.TAG_COLS.index(label))
        else:
            continue
        headers.append(label)
        widths.append(max(30.0, min(float(item.get("width") or 100), 800.0)))
    if not columns:
        return True

    def cells() -> dict:
        store = ReviewStore(result.path)
        rows = tables.base_rows(result, store.visible(result.tags), store, shared.checker, True, shared.link,
                                shared.fields)
        if extra:
            rows = [row + [len(hits), *shared.link.values_or_na(hits)] for _i, row, hits
                    in tables.joined_rows(result, rows, shared.link, shared.fields, view.join)]
        out: dict = {}
        for row in rows:
            if tables.is_na_row(row):
                continue
            shown = [row[c] if c < len(row) else "" for c in columns]
            if 1 in columns:
                shown[columns.index(1)] = context.tag_edit.apply(str(row[1]))
            out.setdefault((row[0], row[1]), shown)
        return out

    return review_table.View(headers, widths, cells)


# ---- Multi-Tag ----------------------------------------------------------------------------------------------------
def _positions(shared: context.Shared, result, own) -> dict:
    """Positionen der Eintraege: die des Browsers, sonst die am Server-PC gespeicherten."""
    data = own if isinstance(own, dict) else shared.positions.get(result.name, {})
    out = {}
    for k, v in list(data.items())[:MAX_ITEMS] if isinstance(data, dict) else []:
        try:
            out[str(k)] = [float(v[0]), float(v[1])]
        except (TypeError, ValueError, IndexError, KeyError):
            continue
    return out


def write_multitag(result, target: Path, shared: context.Shared, placed=None, table=False, monochrome: bool = False,
                   keep_all: bool = False) -> int | None:
    from ..core import multitag
    link, file_value, value_of = tables.multitag_input(result, shared.table, shared.fields)
    with PDF_LOCK:
        return multitag.write_multitag_pdf(result, target, link, file_value, value_of, None,
                                           placed=_positions(shared, result, placed), table=table,
                                           monochrome=monochrome, checker=shared.checker, keep_all=keep_all)


def has_multi_tags(result, shared: context.Shared) -> bool:
    from ..core import multitag
    link, file_value, value_of = tables.multitag_input(result, shared.table, shared.fields)
    return multitag.has_multi_tags(result, link, file_value, value_of)


def build_multitag(results: list, options: dict, view: context.View) -> tuple[str, bytes]:
    """Multi-Tag-PDF: eine PDF direkt, mehrere als ZIP; ``merge`` = alle Zeichnungen mit Kommentaren in einer Datei."""
    import pymupdf
    shared = context.Shared(view.two_tag)
    _need_link(shared)
    todo = [(fid, r) for fid, r in results if not r.error]
    if not todo:
        raise HttpError(400, "Keine PDFs")
    merge = bool(options.get("merge"))
    keep_all = merge or len(todo) == 1 or bool(options.get("keep_all"))
    placed = options.get("placed") if isinstance(options.get("placed"), dict) else {}
    stamp = file_timestamp()
    with tempfile.TemporaryDirectory() as tmp:
        written: list[tuple[str, Path]] = []
        for fid, r in todo:
            target = Path(tmp) / f"{fid}.pdf"
            count = write_multitag(r, target, shared, placed.get(str(fid)), table_view(r, shared, view,
                                   options.get("table")), bool(options.get("mono")), keep_all)
            name = f"{_stem(r)}_MultiTag_{stamp}.pdf"
            if count is not None:
                written.append((name, target))
            elif merge:
                written.append((name, r.path))
        if not written:
            raise HttpError(400, "Keine doppelten Tags gefunden – keine Datei erzeugt.")
        if merge and len(written) > 1:
            with PDF_LOCK, pymupdf.open() as out:
                for _name, path in written:
                    with pymupdf.open(path) as doc:
                        out.insert_pdf(doc)
                return f"MultiReview_Kommentare_{stamp}.pdf", out.tobytes(garbage=3, deflate=True)
        if len(written) == 1:
            return written[0][0], written[0][1].read_bytes()
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for name, path in written:
                zf.writestr(f"MultiTag_{stamp}/{name}", path.read_bytes())
        return f"MultiTag_{stamp}.zip", buf.getvalue()


def build_bulk(results: list, data: dict, view: context.View) -> tuple[str, bytes]:
    """Review Auswahl/Bulk als ZIP: Redline-PDF, Multi-Tag-PDF und Review-Excel je PDF, Review-Excel gesamt."""
    options = data.get("options") if isinstance(data.get("options"), dict) else {}
    keys_by_id = data.get("tags") if isinstance(data.get("tags"), dict) else {}
    keys_by_id = {int(k): v for k, v in keys_by_id.items()}
    shared = context.Shared(view.two_tag)
    multi = bool(options.get("multitag"))
    only_multi = bool(options.get("only_multi_all"))
    if multi or only_multi:
        _need_link(shared)
    if only_multi:
        results = [(fid, r) for fid, r in results if not r.error and has_multi_tags(r, shared)]
        if not results:
            raise HttpError(400, "Keine PDFs mit Multi-Tags – keine Datei erzeugt.")
    mono = bool(data.get("mono"))
    stamp = file_timestamp()
    folder = f"Review_{stamp}/"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf, tempfile.TemporaryDirectory() as tmp:
        for fid, r in results:
            table = table_view(r, shared, view, data.get("table"))
            if options.get("redline"):
                name, content = build_redline(r, keys_by_id.get(fid), shared.checker, mono, table, shared)
                zf.writestr(folder + name, content)
            if multi and not r.error:
                target = Path(tmp) / f"{fid}.pdf"
                placed = (data.get("placed") or {}).get(str(fid)) if isinstance(data.get("placed"), dict) else None
                if write_multitag(r, target, shared, placed, table, mono, not options.get("multi_only", True)) \
                        is not None:
                    zf.writestr(f"{folder}{_stem(r)}_MultiTag_{stamp}.pdf", target.read_bytes())
            if options.get("review_each"):
                name, content = build_review([(fid, r)], keys_by_id, checker=shared.checker)
                zf.writestr(folder + name, content)
        if options.get("review_total") and results:
            name, content = build_review(results, keys_by_id, "Review_gesamt", shared.checker)
            zf.writestr(folder + name, content)
    return f"Review_{stamp}.zip", buf.getvalue()


# ---- Importliste ---------------------------------------------------------------------------------------------------
def link_review(results: list, shared: context.Shared) -> tuple[list, list, dict]:
    """Blatt "Review Importliste" wie in der Desktop-App."""
    _need_link(shared)
    todo = [r for _i, r in results]
    pdfs = tables.link_review_pdfs(todo, shared.fields, lambda r: ReviewStore(r.path).visible(r.tags))
    skip = set().union(*(tables.dropped_link_rows(r, shared.link, shared.fields) for r in todo))
    headers, rows = data_link.review_rows(shared.link, pdfs, skip)
    return headers, rows, data_link.review_summary(rows)


def link_review_xlsx(results: list, shared: context.Shared) -> tuple[str, bytes]:
    headers, rows, _summary = link_review(results, shared)
    with tempfile.TemporaryDirectory() as tmp:
        out = data_link.write_excel(Path(tmp) / "review.xlsx", headers, rows, "Review Importliste")
        return f"Review_Importliste_{file_timestamp()}.xlsx", out.read_bytes()


def table_xlsx(data: dict) -> tuple[str, bytes]:
    """Excel "wie angezeigt": Spalten, Reihenfolge und Breiten aus der Browser-Tabelle, markierte Zellen hellgelb."""
    from openpyxl import Workbook
    from openpyxl.styles import PatternFill
    from openpyxl.utils import get_column_letter

    from ..core.redline import DIRTY
    from ..core.xlsx import write_table
    headers = [str(h)[:200] for h in list(data.get("headers") or [])[:MAX_COLUMNS]]
    if not headers:
        raise HttpError(400, "Keine Spalten")

    def cell(value):
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return value
        text = "" if value is None else str(value)[:4000]
        return "'" + text if text.startswith("=") else text          # nie als Formel ausfuehren

    rows = [[cell(v) for v in list(r)[:len(headers)]] for r in list(data.get("rows") or [])[:MAX_ROWS]
            if isinstance(r, list)]
    title = re.sub(r"[^\w\- ]", "_", str(data.get("title") or "Tabelle"))[:31]
    wb = Workbook()
    ws = wb.active
    ws.title = title
    write_table(ws, headers, rows, title)
    fill = PatternFill("solid", fgColor=DIRTY.lstrip("#"))
    for mark in list(data.get("marks") or [])[:MAX_ROWS]:
        row, col = int(mark[0]), int(mark[1])
        if 0 <= row < len(rows) and 0 <= col < len(headers):
            ws.cell(row + 2, col + 1).fill = fill
    for col, width in enumerate(list(data.get("widths") or [])[:len(headers)], start=1):
        ws.column_dimensions[get_column_letter(col)].width = max(6.0, min(float(width) / 7.0, 80.0))
    out = io.BytesIO()
    wb.save(out)
    return f"{title}_{file_timestamp()}.xlsx", out.getvalue()


# ---- Viewer ---------------------------------------------------------------------------------------------------------
def references(results: list, result, fid: int, tag_type: str, tag_name: str, shared: context.Shared) -> list[dict]:
    """Multi-Ansicht: erst die aktuelle PDF, dann die anderen Zeichnungen, auf denen das Tag laut Liste steht."""
    from ..core import multitag
    _need_link(shared)
    tag = next((t for t in result.tags if t.type == tag_type and t.tag == tag_name), None)
    if tag is None:
        raise HttpError(404, "Tag nicht gefunden")
    link, _value, value_of = tables.multitag_input(result, shared.table, shared.fields)
    current, others = multitag.references(
        link, result, tag, [r for _i, r in results],
        lambda r: tables.file_link_value(r, shared.fields) if link.active(1) else None, value_of)
    ids = {id(r): i for i, r in results}
    ids[id(result)] = fid
    return [{"drawing": ref.drawing, "entries": ref.entries,
             "file": ids.get(id(ref.result)) if ref.result is not None else None,
             "name": ref.result.name if ref.result is not None else "",
             "hits": [[p, list(rect)] for p, rect in ref.tag.hits] if ref.tag is not None else []}
            for ref in [current, *others]]


def notes(result, shared: context.Shared, placed=None) -> dict:
    """Rote Eintraege fuer "Kommentare bearbeiten" (Lage wie in der Multi-Tag-PDF)."""
    from ..core import multitag
    _need_link(shared)
    link, file_value, value_of = tables.multitag_input(result, shared.table, shared.fields)
    placed = _positions(shared, result, placed)
    with PDF_LOCK:
        found = multitag.notes_for(result, link, file_value, value_of, None, placed, True, shared.checker)
    return {"font": multitag.FONT_SIZE, "line_height": multitag.LINE, "placed": placed,
            "notes": [{"key": n.key, "page": n.page, "tag": n.tag, "box": list(n.box), "rect": list(n.rect),
                       "lines": n.lines, "line": n.line, "emsr": n.emsr, "alert": n.alert, "leader": [list(p) for p in multitag.leader(n)]}
                      for n in found]}


def _numbers(values, n: int) -> tuple:
    out = tuple(float(v) for v in values)
    if len(out) != n or not all(-1e6 < v < 1e6 for v in out):
        raise HttpError(400, "Ungültige Koordinaten")
    return out


def build_view_pdf(session, data: dict) -> tuple[str, bytes]:
    """PDF "wie angezeigt". Der Browser nennt nur IDs eingelesener PDFs, Ausschnitte und die Art jeder Markierung -
    Pfade und Farben bestimmt der Server."""
    from main_gui_kit.theme import LIGHT

    from ..core.redline import BORDER, DIRTY, _rgb
    from ..core.view_pdf import Panel, write_view_pdf
    red, green, dirty = _rgb(LIGHT.err), _rgb(LIGHT.ok), _rgb(DIRTY)
    blue = _rgb(LIGHT.accent)
    styles = {"ok": (green, BORDER, None, 1.0), "bad": (red, BORDER, None, 1.0), "dup": (None, 0, dirty, 0.45),
              "mark": (red, 2 * BORDER, None, 1.0), "note": (None, 0, (1, 1, 1), 0.85)}
    items = list(data.get("panels") or [])[:MAX_PANELS]
    if not items:
        raise HttpError(400, "Keine Felder")
    panels = []
    for item in items:
        result = session.get(int(item["id"]))
        page = int(item.get("page", 0))
        if not 0 <= page < max(result.pages, 1):
            raise HttpError(400, "Seite gibt es nicht")
        panel = Panel(result.path, page, _numbers(item["clip"], 4),
                      slot=_numbers(item.get("slot") or (0, 0, 1, 1), 4),
                      title=str(item.get("title", ""))[:200], subtitle=str(item.get("subtitle", ""))[:300],
                      monochrome=bool(item.get("mono")), rotation=int(item.get("rotation", 0)) % 360 // 90 * 90,
                      tab_color={"review": LIGHT.ok, "other": LIGHT.accent}.get(item.get("tab"), ""))
        for kind, rect in list(item.get("rects") or [])[:MAX_ITEMS]:
            if kind in styles:
                panel.rects.append((_numbers(rect, 4), *styles[kind]))
        for line in list(item.get("lines") or [])[:MAX_ITEMS]:
            panel.lines.append((_numbers(line[0], 2), _numbers(line[1], 2),
                                blue if len(line) > 2 and line[2] else red, 1.0))
        for x, y, rows, *kind in list(item.get("texts") or [])[:MAX_ITEMS]:
            panel.texts.append((*_numbers((x, y), 2), [str(t)[:200] for t in rows[:30]],
                                blue if kind and kind[0] else red))
        panels.append(panel)
    title = str(data.get("title", ""))[:200]
    aspect = max(0.2, min(float(data.get("aspect") or 1.4), 5.0))
    name = re.sub(r"[^\w.\- ]", "_", str(data.get("name") or "Ansicht"))[:80]
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "ansicht.pdf"
        with PDF_LOCK:
            write_view_pdf(out, panels, aspect, title)
        return f"{name}_Ansicht_{file_timestamp()}.pdf", out.read_bytes()


# ---- Review-Speicher --------------------------------------------------------------------------------------------------
def autofill_ok(result, shared: context.Shared, user: str, apply: bool) -> int:
    """Autofill OK wie in der Desktop-App. Ohne ``apply`` wird nur gezaehlt, nichts gespeichert."""
    store = ReviewStore(result.path)
    checker = list_check.bind(shared.checker, result)
    n = 0
    for t in store.visible(result.tags):
        status = checker.columns(t.type, t.tag, t.count)[0] if checker else ""
        if store.autofill_ok(t.type, t.tag, result.checked, status):
            n += 1
            if user:
                store.entries[key(t.type, t.tag)]["User"] = user[:80]
    if apply and n:
        store.save()
    return n


def set_removed(result, pairs, removed: bool) -> int:
    known = {(t.type, t.tag) for t in result.tags}
    wanted = [(str(p[0]), str(p[1])) for p in pairs or [] if isinstance(p, list) and len(p) == 2]
    store = ReviewStore(result.path)
    n = store.set_removed([p for p in wanted if p in known], removed)
    if n:
        store.save()
    return n


def type_counts(results: list) -> list[dict]:
    """Prueftypen: Anzahl Tags und PDFs je Typ, ohne Vorfilter."""
    counts: dict[str, list[int]] = {t: [0, 0] for t in TAG_TYPES}
    for result in results:
        seen = set()
        for tag in result.tags:
            entry = counts.setdefault(tag.type, [0, 0])
            entry[0] += 1
            entry[1] += tag.type not in seen
            seen.add(tag.type)
    for name in type_filter.excluded():
        counts.setdefault(name, [0, 0])
    return [{"type": t, "tags": n[0], "pdfs": n[1]} for t, n in counts.items()]
