"""AUDIT: markierte Importspalten werden im Projektmodus geprueft (1.0.91). Ohne Qt.

Der Nutzer markiert Spalten per Rechtsklick auf den Spaltenkopf der Tag-Tabelle (Schluessel wie bei ``emsr``:
``imp:<Spalte der Importliste>``). Eine Abweichung macht das Tag fehlerhaft (rot), wenn der Wert

* fehlt (leer, „n.a.“, Tag nicht in der Importliste) oder „?“ an Stelle eines Codes enthaelt,
* auf „?“ endet: so kennzeichnet die P3D-Datenbank einen doppelten Wert (Nutzervorgabe, 1.0.92),
* in einer Tag-Spalte nicht auf das Tag der PDF endet (``XV-304`` gegen ``…-XV304``),
* je nach Importzeile verschieden ist,
* nicht zur Projektdefinition passt: Codeliste mit dem Namen der Spalte (Building, System, Pipeclass …) oder eine
  PDF-Pruefregel, deren ``pdf_type`` der Spaltenname ist (``tag_type`` = Tag-Struktur)."""
from __future__ import annotations

import json

from ..paths import config_dir
from . import tag_edit
from .data_link import NA, norm, strip_mark

STATE_KEY = "pdf_audit_columns"         # config/state.json (auch im Projekt gespeichert; der Web-Server liest nur)
IMPORT_PREFIX = "imp:"
STATUS = "Audit-Abweichung"


def selected() -> list[str]:
    """Markierte Spalten (Standard: keine)."""
    try:
        value = json.loads((config_dir() / "state.json").read_text(encoding="utf-8")).get(STATE_KEY)
    except (OSError, ValueError, AttributeError):
        value = None
    return [str(v) for v in value] if isinstance(value, list) else []


def columns(link, keys: list[str]) -> list[str]:
    """Markierte Spalten, die es in der Importliste gibt (in Listenreihenfolge)."""
    return [name for name in link.table.headers if IMPORT_PREFIX + name in keys]


def is_tag_column(link, name: str) -> bool:
    return name == link.table.link2 or "tag" in name.casefold()


def _matches(value: str, tag: str) -> bool:
    have, want = strip_mark(norm(value)), strip_mark(norm(tag))
    return have == want or have.endswith(("-" + want, "_" + want))


def findings(link, names: list[str], hits: list[int], tag: str, checker=None) -> list[str]:
    """Hinweise zu einem Tag. ``tag`` = angezeigtes Tag ("" = nicht vergleichen), ``hits`` = seine Importzeilen,
    ``checker`` = ``project_defs.Checker`` fuer Codelisten und Regeln."""
    if not names:
        return []
    if not hits:
        return [f"AUDIT: nicht in Importliste ({', '.join(names)})"]
    out = []
    for name in names:
        c = link.table.headers.index(name)
        values = [" ".join(str(link.table.rows[i][c] if c < len(link.table.rows[i]) else "").split()) for i in hits]
        found = list(dict.fromkeys(v for v in values if v and v.casefold() != NA))
        if len(found) < len(set(values)):
            out.append(f"AUDIT „{name}“: Wert fehlt")
        out += [f"AUDIT „{name}“: „{v}“ enthält „?“ (Code fehlt)" for v in found if "?" in strip_mark(norm(v))]
        out += [f"AUDIT „{name}“: „{v}“ ist in der P3D-Datenbank doppelt („?“)"
                for v in found if strip_mark(norm(v)) != norm(v)]
        if tag and is_tag_column(link, name):
            out += [f"AUDIT „{name}“: „{v}“ passt nicht zum PDF-Tag „{tag}“" for v in found if not _matches(v, tag)]
        if len({norm(v) for v in found}) > 1:
            out.append(f"AUDIT „{name}“: verschiedene Werte „{' | '.join(found)}“")
        if checker is not None:
            out += _definition(checker, name, found)
    return out


def duplicated(link, names: list[str], hits: list[int]) -> bool:
    """Hat eine gepruefte Spalte einen Wert mit „?“ am Ende (doppelt in der P3D-Datenbank)?"""
    for name in names:
        c = link.table.headers.index(name)
        for i in hits:
            value = norm(link.table.rows[i][c] if c < len(link.table.rows[i]) else "")
            if strip_mark(value) != value:
                return True
    return False


def _definition(checker, name: str, values: list[str]) -> list[str]:
    out = []
    codes = getattr(checker, "code_lists", {}).get(code_key(name))
    ruled = getattr(checker, "has_rule", None) is not None and checker.has_rule(name)
    for value in values:
        value = strip_mark(value)                           # Doppel-Kennzeichen ist ein eigener Befund
        if "?" in strip_mark(norm(value)):
            continue                                        # schon als „Code fehlt“ gemeldet
        if codes and value.casefold() not in codes:
            out.append(f"AUDIT „{name}“: „{value}“ fehlt in der Projektdefinition")
        if ruled:
            result = checker.check(name, value)
            if result.status not in ("", "OK"):
                out.append(f"AUDIT „{name}“: „{value}“ – {result.hint}")
    return out


def code_key(name: str) -> str:
    """Spaltenname bzw. Listentitel als Vergleichsschluessel (nur Buchstaben und Ziffern)."""
    return "".join(c for c in str(name).casefold() if c.isalnum())


def shown_tag(fields: dict, tag: str) -> str:
    """Tag fuer den Vergleich mit Tag-Spalten; beim Datenlink-Feld „Typ“ kein Vergleich."""
    return "" if fields.get("tags", "") == "Typ" else tag_edit.apply(tag)
