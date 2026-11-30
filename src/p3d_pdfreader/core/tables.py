"""Zeilen der Tool-Tabellen und ihr Abgleich mit der Importliste - gemeinsam fuer Desktop-App, Web-Server und
Offline-Bericht (1.0.67, aus ``gui.main_window`` herausgezogen). Ohne Qt.

``link`` = ``data_link.DataLink`` (oder ``None`` ohne Importtabelle), ``fields`` = Datenlink-Feld je Tool-Tabelle
(``{"files": Spaltenname, "tags": Spaltenname}``)."""
from __future__ import annotations

from . import data_link, export, list_check, tag_edit, type_filter
from .extract import PdfResult, Tag
from .project_defs import CHECK_HEADERS
from .review_store import FIELDS, shown_review

FILE_COLS = ["PDF", "Zeichnungsnr.", "Erstellt (PDF)", "Ersteller", "Checked", "Rev", "Rev-Datum", "Rev-Text",
             "Plot-Benutzer", "Anzahl Tags", "Fehler"]
# FIELDS: Review, Änderung, Neuer Wert, Bemerkung, WPO, Datum, User; CHECK_HEADERS: Projekt-Prüfung, Projekt-Hinweis
# (nur im Projektmodus sichtbar)
# SCAN_COLS: Schriftfeld-Werte der PDF, hinten angefuegt; nur sichtbar mit "Aus PDF-Scan übernehmen"
SCAN_COLS = ["Ersteller", "Checked", "Rev", "Rev-Datum", "Rev-Text"]
COMMENT = "Kommentar"      # automatischer Hinweis (1.0.80): doppelt, Multi Tag, nicht in Liste, „?“ im Listenwert
TAG_COLS = ["Typ", "Tag", "Anzahl", "Seiten", COMMENT, *CHECK_HEADERS, *FIELDS, *SCAN_COLS]
FIRST_FIELD = TAG_COLS.index(FIELDS[0])
CHECK_COL = TAG_COLS.index(CHECK_HEADERS[0])
SCAN_COL = len(TAG_COLS) - len(SCAN_COLS)


def file_row(r: list) -> list:
    """Zeile der Dateiliste (``FILE_COLS``) aus einer Zeile von ``export.file_rows``."""
    return [r[0], r[1], r[2], r[3], r[5], r[7], r[8], r[9], r[11], r[15], r[17]]


def na_tag_row() -> list:
    """Zeile der Tag-Tabelle fuer eine Importzeile ohne PDF-Tag: alle Tool-Spalten „n.a.“ (Anzahl 0)."""
    row: list = [data_link.NA] * len(TAG_COLS)
    row[2] = 0
    return row


def is_na_row(row: list) -> bool:
    return bool(row) and row[0] == data_link.NA


def scan_values(result: PdfResult) -> list[str]:
    """Schriftfeld-Werte der PDF in der Reihenfolge ``SCAN_COLS`` (wie in der Dateiliste)."""
    return [result.author_display, result.checked, result.revision, result.revision_date, result.revision_text]


def file_link_value(result: PdfResult, fields: dict):
    """Wert des Datenlink-Felds der Dateiliste fuer diese PDF (None ohne Feld)."""
    field = fields.get("files", "")
    if field not in FILE_COLS:
        return None
    return file_row(export.file_rows([result])[0])[FILE_COLS.index(field)]


def multi_note(link, fields: dict, row: list, result: PdfResult | None) -> str:
    """2TAG: „Multi Tag Eintrag in Projekt“ fuer eine Zeile der Tag-Tabelle, sonst ""."""
    field = fields.get("tags", "")
    if not (link is not None and link.two_tag and link.active(2) and field in TAG_COLS) or result is None \
            or is_na_row(row):
        return ""
    value = row[TAG_COLS.index(field)]
    if field == "Tag":
        value = tag_edit.apply(value)
    return link.multi_note(value, file_link_value(result, fields) if link.active(1) else None)


def base_rows(result: PdfResult, tags: list[Tag], store=None, checker=None, scan: bool = False,
              link=None, fields: dict | None = None) -> list[list]:
    """Zeilen der Tag-Tabelle (Spalten ``TAG_COLS``) zu ``tags``, noch ohne Importspalten."""
    values = scan_values(result) if scan else [""] * len(SCAN_COLS)
    checker = list_check.bind(checker, result)
    rows = [[t.type, t.tag, t.count, t.pages_text, "",
             *(checker.columns(t.type, t.tag, t.count) if checker else ["", ""]),
             *(shown_review(store.values(t.type, t.tag), checker, t.type, t.tag) if store else [""] * len(FIELDS)),
             *values]
            for t in tags]
    _fill_comments(rows, result, tags, link, fields or {})
    if checker:                                    # jeder Hinweis nur einmal: was in „Kommentar“ steht, nicht nochmal
        column = TAG_COLS.index(COMMENT)
        for row in rows:
            noted = row[column].split("; ")
            row[CHECK_COL + 1] = "; ".join(p for p in row[CHECK_COL + 1].split("; ") if p not in noted)
    return rows


def _fill_comments(rows: list[list], result: PdfResult, tags: list[Tag], link, fields: dict) -> None:
    """Spalte „Kommentar“: was auch im PDF als Hinweis steht."""
    field = fields.get("tags", "")
    remarks = {}
    if link is not None and link.active(2) and field in ("Tag", "Typ"):
        remarks = list_check.remarks(link, tags, file_link_value(result, fields) if link.active(1) else None,
                                     lambda t: t.type if field == "Typ" else tag_edit.apply(t.tag))
    column = TAG_COLS.index(COMMENT)
    for row, tag in zip(rows, tags):
        parts = [f"Doppelter Tag ({tag.count}×)" if tag.count > 1 else "",
                 multi_note(link, fields, row, result), remarks.get((tag.type, tag.tag), "")]
        row[column] = "; ".join(p for p in parts if p)


def dropped_link_rows(result: PdfResult, link, fields: dict) -> set:
    """Importzeilen, die zu Tags abgewaehlter Prueftypen gehoeren (gelten nicht als fehlend)."""
    dropped = type_filter.dropped(result.tags)
    if not dropped or link is None or not link.active(2):
        return set()
    value = file_link_value(result, fields) if link.active(1) else None
    typed = fields.get("tags", "") == "Typ"
    return {i for t in dropped for i in link.tag_rows(t.type if typed else tag_edit.apply(t.tag), value)}


def joined_rows(result: PdfResult, rows: list[list], link, fields: dict, mode: str) -> list[tuple]:
    """Abgleich Tag-Tabelle <-> Importliste: ``(Index in rows oder None, Zeile, Importzeilen)`` in Anzeigereihenfolge.
    Nur bei aktivem Datenlink 2 mit einem Feld aus ``TAG_COLS``."""
    field = fields.get("tags", "")
    c = TAG_COLS.index(field)
    file_value = file_link_value(result, fields)
    values = [tag_edit.apply(r[c]) if field == "Tag" else r[c] for r in rows]
    pairs = link.tag_join(values, file_value if link.active(1) else None, mode,
                          dropped_link_rows(result, link, fields))
    return [(i, rows[i] if i is not None else na_tag_row(), hits) for i, hits in pairs]


def multitag_input(result: PdfResult, table, fields: dict) -> tuple:
    """(Datenlink mit „?“, Dateiwert, Wert je Tag) fuer Multi-Tag-Eintraege - unabhaengig vom Knopf 2TAG."""
    link = data_link.DataLink(table, fields, two_tag=True)
    field = fields.get("tags", "")

    def value_of(tag) -> str:
        return tag.type if field == "Typ" else tag_edit.apply(tag.tag)

    return link, file_link_value(result, fields) if link.active(1) else None, value_of


def link_review_pdfs(results: list[PdfResult], fields: dict, tags_of) -> list[tuple]:
    """Eingabe fuer ``data_link.review_rows``. ``tags_of(result)`` = gepruefte Tags der PDF."""
    field = fields.get("tags", "")
    attr = {"Typ": "type"}.get(field, "tag")
    shown = tag_edit.apply if attr == "tag" else (lambda v: v)       # Zeichen-Ersetzung gilt fuer das Tag-Feld
    return [(r.name, file_link_value(r, fields),
             [(t.type, tag_edit.apply(t.tag), t.count, t.pages_text, shown(getattr(t, attr))) for t in tags_of(r)])
            for r in results]
