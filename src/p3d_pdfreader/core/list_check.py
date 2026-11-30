"""Befunde aus der Importliste zu einem PDF-Tag (1.0.79). Ohne Qt.

* „Nicht in Importliste“: kein Treffer - Bemerkung in PDF, Tabellen und Review.
* „?“ im Listenwert (z. B. ``301-30-?-XV-100``): ein Code fehlt in der Datenbank. Im Projektmodus ist das ein Befund
  (``ListChecker``): das aus der PDF gelesene Tag allein (``XV-100``) kann das nicht zeigen. Das „?“ am Ende eines
  Tags mit Nummer ist dagegen die Doppel-Kennzeichnung aus Plant 3D und kein fehlender Code.
* Multi-Tag (1.1.0, mit 2TAG): das Tag steht in der Datenbank doppelt. Im Projektmodus „mehrfach vorhanden“, und das
  Review kann es nicht als „OK“ annehmen.
* Ventil und Instrument (1.1.0): trifft ein PDF-Tag auf einer Zeichnung eine Importzeile mit Ventilklasse („… Valve“)
  und eine ohne, sind es zwei Objekte mit eigenem Tag, also im CAD nicht verbunden. Befund wie Multi-Tag. Vom Nutzer markierte Spalten prueft zusaetzlich ``audit`` (AUDIT)."""
from __future__ import annotations

from . import audit, tag_edit
from .data_link import norm, strip_mark
from .project_defs import DUPLICATE, INCOMPLETE, OK, is_fault_status

MISSING = "Nicht in Importliste"
SKIP_TYPES = ("Zeichnungsverweis",)
SPLIT_STATUS = "nicht verbunden"                                      # Spalte „Projekt-Prüfung“
SPLIT_NOTE = "Ventil und Instrument nicht verbunden – im CAD prüfen und anpassen"
CLASS_HEADERS = ("classname", "class")                                # Klassenspalte der Importliste (ohne Leerzeichen)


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


def unconnected(link, hits: list[int]) -> bool:
    """Unter den Trefferzeilen derselben Zeichnung sind ein Ventil und ein Nicht-Ventil (Instrument)."""
    headers = link.table.headers
    cls = next((i for i, h in enumerate(headers) if norm(h) in CLASS_HEADERS), None)
    if cls is None:
        return False
    drawing = headers.index(link.table.link1) if link.table.link1 in headers else None
    kinds: dict[str, set[bool]] = {}
    for i in hits:
        row = link.table.rows[i]
        name = norm(row[cls]) if cls < len(row) else ""
        if name:
            where = norm(row[drawing]) if drawing is not None and drawing < len(row) else ""
            kinds.setdefault(where, set()).add("valve" in name)
    return any(len(found) == 2 for found in kinds.values())


def split(link, tag_type: str, value: str, file_value=None) -> bool:
    """``unconnected`` zu einem Wert der Tag-Tabelle."""
    if link is None or not link.active(2) or tag_type in SKIP_TYPES:
        return False
    return unconnected(link, link.tag_rows(value, file_value))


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
        parts = [MISSING] if missing else [placeholder_note(value)] if value else []
        if split(link, tag.type, value_of(tag), file_value):
            parts.append(SPLIT_NOTE)
        if parts:
            out[(tag.type, tag.tag)] = "; ".join(parts)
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
        if self.is_multi(pdf_type, tag) and DUPLICATE not in status:        # Hinweistext steht in „Kommentar“
            status = DUPLICATE if status in ("", OK) else f"{status} + {DUPLICATE}"
        if self.is_split(pdf_type, tag):
            status = SPLIT_STATUS if status in ("", OK) else f"{status} + {SPLIT_STATUS}"
        if self.audit and pdf_type not in SKIP_TYPES:
            hits = self.link.tag_rows(_value(self.fields, pdf_type, tag), self.file_value)
            found = audit.findings(self.link, self.audit, hits, audit.shown_tag(self.fields, tag), self.base)
            if found:
                status = audit.STATUS if status in ("", OK) else f"{status} + {audit.STATUS}"
                hint = "; ".join(v for v in (hint, *found) if v)
        return [status, hint]

    def is_multi(self, pdf_type: str, tag: str) -> bool:
        """2TAG: das Tag ist in der Datenbank doppelt angelegt (``DataLink.multi_note``)."""
        link = self.link
        if link is None or not link.two_tag or not link.active(2) or pdf_type in SKIP_TYPES:
            return False
        return bool(link.multi_note(_value(self.fields, pdf_type, tag), self.file_value))

    def is_split(self, pdf_type: str, tag: str) -> bool:
        """Ventil und Instrument mit eigenem Tag (``unconnected``)."""
        return split(self.link, pdf_type, _value(self.fields, pdf_type, tag), self.file_value)

    def is_forced(self, pdf_type: str, tag: str) -> bool:
        """Doppelwert (Multi-Tag oder AUDIT) bzw. Ventil/Instrument nicht verbunden: „OK“ gilt nicht, nur „Nicht
        relevant“ nimmt den Befund weg (1.0.93, 1.1.0)."""
        if self.is_multi(pdf_type, tag) or self.is_split(pdf_type, tag):
            return True
        if not self.audit or pdf_type in SKIP_TYPES:
            return False
        hits = self.link.tag_rows(_value(self.fields, pdf_type, tag), self.file_value)
        return audit.duplicated(self.link, self.audit, hits)

    def is_fault(self, pdf_type: str, tag: str) -> bool:
        return is_fault_status(self.columns(pdf_type, tag)[0])


def bind(checker, result):
    """Der Pruefer fuer diese PDF (``checker`` unveraendert, wenn er die Liste nicht kennt)."""
    return checker.for_result(result) if isinstance(checker, ListChecker) and result is not None else checker
