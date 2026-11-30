"""EMSR-TAG: blaue Callouts mit den Angaben der Importliste an jedem getroffenen Tag (1.0.75). Ohne Qt.

Welche Spalten der Tag-Tabelle ins PDF geschrieben werden, markiert der Nutzer per Rechtsklick auf den Spaltenkopf.
Schluessel: Tool-Spalte = ihr Name, Importspalte = ``imp:<Spalte der Importliste>`` (unabhaengig vom Zusatz „(Liste)“).
Ohne eigene Markierung gilt die Listenspalte von Datenlink 2 (das Gesamt-Tag); eine leere Auswahl schaltet ab."""
from __future__ import annotations

import json

from ..paths import config_dir
from . import list_check, tables, tag_edit
from .data_link import DataLink
from .extract import PdfResult, Tag
from .review_store import is_dismissed

STATE_KEY = "pdf_emsr_columns"          # config/state.json (auch im Projekt gespeichert; der Web-Server liest nur)
LAYER = "EMSR-TAG"
IMPORT_PREFIX = "imp:"
SKIP_TYPES = ("Zeichnungsverweis",)     # Verweise auf andere Zeichnungen sind keine Tags


def selected(link: DataLink) -> list[str]:
    """Markierte Spalten; ohne eigene Auswahl die Listenspalte von Datenlink 2."""
    try:
        value = json.loads((config_dir() / "state.json").read_text(encoding="utf-8")).get(STATE_KEY)
    except (OSError, ValueError, AttributeError):
        value = None
    if isinstance(value, list):
        return [str(v) for v in value]
    return [IMPORT_PREFIX + link.table.link2] if link.table.link2 else []


def entries(result: PdfResult, link: DataLink, tags: list[Tag], file_value=None, value_of=lambda t: t.tag,
            store=None, checker=None) -> list[tuple[Tag, list[str], bool]]:
    """``[(Tag, Eintraege, rot)]``: je Importzeile die Werte der markierten Spalten (Tool-Spalten zuerst)
    untereinander (durch Zeilenumbruch getrennt), gleiche Eintraege nur einmal.
    Tags ohne Treffer bekommen die Bemerkung „nicht in Importliste“ (rot), ebenso rot sind Listenwerte mit
    „?“ an Stelle eines Codes, doppelte Tags und Ventil/Instrument nicht verbunden (mit Hinweiszeile). Review „Nicht
    relevant“: nie rot. ``link`` = Datenlink wie fuer Multi-Tags."""
    keys = selected(link)
    if not keys or not link.active(2):
        return []
    tool = [c for c, name in enumerate(tables.TAG_COLS) if name in keys]
    headers = link.table.headers
    imported = [c for c, name in enumerate(headers) if IMPORT_PREFIX + name in keys]
    if not tool and not imported:
        return []
    rows = {}
    if tool:
        for row in tables.base_rows(result, tags, store, checker, True):
            row[1] = tag_edit.apply(str(row[1]))                    # wie in der Tabelle angezeigt
            rows[(row[0], row[1])] = row
    out = []
    for tag in tags:
        if tag.type in SKIP_TYPES:
            continue
        hits = link.tag_rows(value_of(tag), file_value)
        dismissed = is_dismissed(store, tag)
        if not hits:
            out.append((tag, [f"{tag_edit.apply(tag.tag)}: {list_check.MISSING.casefold().replace('importliste', 'Importliste')}"],
                        not dismissed))
            continue
        shown = rows.get((tag.type, tag_edit.apply(tag.tag)), [])
        fixed = [shown[c] for c in tool if c < len(shown)]
        lines: list[str] = []
        for i in hits:
            row = link.table.rows[i]
            values = fixed + [row[c] for c in imported if c < len(row)]
            text = "\n".join(" ".join(str(v).split()) for v in values if str(v).strip())
            if text and text not in lines:
                lines.append(text)
        split = not dismissed and list_check.unconnected(link, hits)
        if split:
            lines.append(list_check.SPLIT_NOTE)
        if lines:
            red = split or (not dismissed and (tag.duplicate or bool(list_check.placeholder(link, hits))))
            out.append((tag, lines, red))
    return out
