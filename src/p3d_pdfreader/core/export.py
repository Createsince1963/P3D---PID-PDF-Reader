"""Export der Scan-Ergebnisse: Excel (Blaetter "Dateien" und "Tags") und CSV (``;``, UTF-8 mit BOM fuer Excel)."""
from __future__ import annotations

import csv
from pathlib import Path

from . import list_check
from . import tag_edit
from .extract import PdfResult
from .project_defs import CHECK_HEADERS
from .review_store import FIELDS, ReviewStore, is_dismissed, shown_review

FILE_HEADERS = ["PDF", "Zeichnungsnr.", "Erstellt (PDF)", "Ersteller", "Drawn", "Checked", "Datum Schriftfeld", "Rev",
                "Rev-Datum", "Rev-Text", "Rev-Kuerzel", "Plot-Benutzer", "Creator", "Seiten", "Groesse KB",
                "Anzahl Tags", "Ordner", "Fehler"]
TAG_HEADERS = ["PDF", "Zeichnungsnr.", "Typ", "Tag", "Anzahl", "Seiten"]   # ohne X/Y seit 1.0.42 (Nutzervorgabe)


def file_rows(results: list[PdfResult]) -> list[list]:
    return [[r.name, r.drawing_no, r.created.strftime("%Y-%m-%d %H:%M") if r.created else "", r.author_display,
             r.drawn, r.checked, r.title_date, r.revision, r.revision_date, r.revision_text, r.revision_by,
             r.plot_user, r.creator, r.pages, r.size_kb, len(r.tags), str(r.path.parent), r.error] for r in results]


def tag_rows(results: list[PdfResult], review: bool = False, checker=None, comments=None) -> list[list]:
    """Eine Zeile je Tag; mit ``review`` zusaetzlich die gespeicherten Review-Spalten (``review_store.FIELDS``), mit
    ``checker`` (Projektmodus, ``project_defs.Checker``) am Ende die Spalten ``CHECK_HEADERS``. Tags mit Review
    „Nicht relevant“ stehen nicht in der Liste."""
    rows = []
    for r in results:
        store = ReviewStore(r.path)
        bound = list_check.bind(checker, r)
        noted = (comments(r) or {}) if comments is not None else {}
        for t in store.visible(r.tags):                # ohne aus dem Review genommene Tags (1.0.43)
            if is_dismissed(store, t):
                continue
            row = [r.name, r.drawing_no, t.type, tag_edit.apply(t.tag), t.count, t.pages_text]
            if comments is not None:                    # Spalte „Kommentar“
                parts = [f"Doppelter Tag ({t.count}×)" if t.count > 1 else "", noted.get((t.type, t.tag), "")]
                row.append("; ".join(p for p in parts if p))
            if review:
                row += shown_review(store.values(t.type, t.tag), bound, t.type, t.tag)
            if checker is not None:
                row += bound.columns(t.type, t.tag, t.count)
            rows.append(row)
    return rows


def tag_headers(review: bool = False, checker=None, comments=None) -> list[str]:
    return TAG_HEADERS + (["Kommentar"] if comments is not None else []) + (FIELDS if review else []) + (CHECK_HEADERS if checker is not None else [])


def write_xlsx(path: str | Path, results: list[PdfResult], checker=None, comments=None) -> Path:
    """Blaetter "Dateien" und "Tags" (mit gespeicherten Review-Spalten, im Projektmodus mit Projekt-Pruefung) als
    Excel-Datentabellen, Spaltenbreite autofit."""
    from openpyxl import Workbook

    from .xlsx import write_table

    wb, used = Workbook(), set()
    for i, (title, headers, rows) in enumerate((("Dateien", FILE_HEADERS, file_rows(results)),
                                               ("Tags", tag_headers(True, checker, comments),
                                                tag_rows(results, True, checker, comments)))):
        ws = wb.active if i == 0 else wb.create_sheet()
        ws.title = title
        write_table(ws, headers, rows, title, used)
    path = Path(path)
    wb.save(path)
    return path


def write_csv(path: str | Path, headers: list[str], rows: list[list]) -> Path:
    path = Path(path)
    with path.open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.writer(fh, delimiter=";")
        writer.writerow(headers)
        writer.writerows(rows)
    return path
