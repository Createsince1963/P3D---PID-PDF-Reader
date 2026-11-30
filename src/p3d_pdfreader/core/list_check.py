"""Befunde aus der Importliste zu einem PDF-Tag (1.0.79). Ohne Qt.

* „Nicht in Importliste“: kein Treffer - Bemerkung in PDF, Tabellen und Review.
* „?“ im Listenwert (z. B. ``301-30-?-XV-100``): ein Code fehlt in der Datenbank. Im Projektmodus ist das ein Befund
  (``ListChecker``): das aus der PDF gelesene Tag allein (``XV-100``) kann das nicht zeigen. Das „?“ am Ende eines
  Tags mit Nummer ist dagegen die Doppel-Kennzeichnung aus Plant 3D und kein Fehler. Vom Nutzer markierte
Spalten prueft im Projektmodus zusaetzlich ``audit`` (AUDIT)."""
from __future__ import annotations

from . import audit, tag_edit
from .data_link import norm, strip_mark
from .project_defs import INCOMPLETE, OK, is_fault_status

MISSING = "Nicht in Importliste"
SKIP_TYPES = ("Zeichnungsverweis",)


def _value(fields: dict, tag_type: str, tag: str) -> str:
    return tag_type if fields.get("tags", "") == "Typ" else tag_edit.apply(tag)


def placeholder(link, hits: list[int]) -> str:
    """Erster Listenwert (Datenlink 2) der Trefferzeilen mit „?“ an Stelle eines Codes, sonst ""."""
    c = link.table.headers.index(link.table.link2)
    for i in hits:
        row = link.table.rows[i]
        value = str(row[c]) if c < len(row) else ""
        if "?" in strip_mark(norm(value)):
            return value
    return ""


def findings(link, tag_type: str, value: str, file_value=None) -> tuple[bool, str]:
    """``(nicht in der Liste, Listenwert mit „?“)`` zu einem Wert der Tag-Tabelle."""
    if link is None or not link.active(2) or tag_type in SKIP_TYPES:
        return False, ""
    hits = link.tag_rows(value, file_value)
    return (False, placeholder(link, hits)) if hits else (True, "")


def placeholder_note(value: str) -> str:
    return f"Importliste: „{value}“ enthält „?“ (Code fehlt)"


def remarks(link, tags, file_value=None, value_of=lambda t: t.tag) -> dict[tuple, str]:
    """``{(Typ, Tag): Bemerkung}`` fuer Review-Excel und Review-Tabelle."""
    out = {}
    for tag in tags:
        missing, value = findings(link, tag.type, value_of(tag), file_value)
        if missing or value:
            out[(tag.type, tag.tag)] = MISSING if missing else placeholder_note(value)
    return out


class ListChecker:
    """Projektpruefung plus Importliste: wie ``project_defs.Checker``; je PDF ``bind(checker, result)`` benutzen."""

    def __init__(self, base, source):
        self.base, self.source = base, source          # source() -> (Datenlink oder None, Datenlink-Felder)

    def __getattr__(self, name):                       # project, missing, check, columns, is_fault ...
        return getattr(self.base, name)

    def for_result(self, result) -> "_Bound":
        link, fields = self.source()
        return _Bound(self.base, link, fields, result)


class _Bound:
    def __init__(self, base, link, fields: dict, result):
        from . import tables                            # erst hier: tables benutzt dieses Modul
        self.base, self.link, self.fields = base, link, fields or {}
        self.file_value = (tables.file_link_value(result, self.fields)
                           if link is not None and link.active(1) else None)
        self.audit = audit.columns(link, audit.selected()) if link is not None and link.active(2) else []

    def __getattr__(self, name):
        return getattr(self.base, name)

    def columns(self, pdf_type: str, tag: str, count: int = 1) -> list[str]:
        status, hint = self.base.columns(pdf_type, tag, count)
        missing, value = findings(self.link, pdf_type, _value(self.fields, pdf_type, tag), self.file_value)
        if value:
            if INCOMPLETE not in status:
                status = INCOMPLETE if status in ("", OK) else f"{INCOMPLETE} + {status}"
            hint = "; ".join(v for v in (hint, placeholder_note(value)) if v)
        elif missing:
            hint = "; ".join(v for v in (hint, MISSING) if v)
        if self.audit and pdf_type not in SKIP_TYPES:
            hits = self.link.tag_rows(_value(self.fields, pdf_type, tag), self.file_value)
            found = audit.findings(self.link, self.audit, hits, audit.shown_tag(self.fields, tag), self.base)
            if found:
                status = audit.STATUS if status in ("", OK) else f"{status} + {audit.STATUS}"
                hint = "; ".join(v for v in (hint, *found) if v)
        return [status, hint]

    def is_forced(self, pdf_type: str, tag: str) -> bool:
        """AUDIT-Doppelwert: bleibt auch bei angenommenem Review fehlerhaft (Nutzervorgabe, 1.0.93)."""
        if not self.audit or pdf_type in SKIP_TYPES:
            return False
        hits = self.link.tag_rows(_value(self.fields, pdf_type, tag), self.file_value)
        return audit.duplicated(self.link, self.audit, hits)

    def is_fault(self, pdf_type: str, tag: str) -> bool:
        return is_fault_status(self.columns(pdf_type, tag)[0])


def bind(checker, result):
    """Der Pruefer fuer diese PDF (``checker`` unveraendert, wenn er die Liste nicht kennt)."""
    return checker.for_result(result) if isinstance(checker, ListChecker) and result is not None else checker
