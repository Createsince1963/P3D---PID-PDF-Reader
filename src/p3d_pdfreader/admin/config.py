"""Admin-Einstellungen des P3D PDF Reader auf Basis von ``security.py``.

Anders als in Tag Compliance gilt ohne Admin-Eintrag die **Vollversion** (nichts wird begrenzt, bis der Admin etwas
speichert). Sperren und Lizenz wirken ueber ``locked`` / ``output_blocked`` / ``cut_results``. Ohne Qt-Aufrufe."""
from __future__ import annotations

import dataclasses
import sqlite3

from ..paths import config_dir
from . import security

APP = "P3D PDF Reader"
CONFIG = security.SecurityConfig(app_name=APP, pw_salt="a851aef200135232",
                                 pw_hash="be16cfc48e7220453bfc9e6e0e4dc87ff76f3e2c8d6822ba0a5e4f67944c66fd",
                                 key=bytes.fromhex("bfb1bde85310bb35e48e3509b1a8b769"), unit="positions")

# sperrbare Bereiche / Funktionen: (Schluessel, Titel im Admin-Dialog)
FUNCTIONS = [
    ("project", "Projekt wählen, Projektmodus, Rohrleitungen, Projektdefinitionen"),
    ("settings", "Pfade, Tag-Muster, Einstellungen"),
    ("import", "Einlesen (Quellordner, Ordner, Dateien)"),
    ("data_link", "Importliste, Datenlink, Review Importliste, 2TAG"),
    ("profile", "Tabellenprofil speichern / laden"),
    ("monitor", "Viewer 2. Monitor"),
    ("check_types", "Prüftypen"),
    ("edit", "Review bearbeiten und speichern, Autofill OK"),
    ("review", "Review Auswahl/Bulk"),
    ("redline", "Redline-PDF"),
    ("multitag", "Multi-Tag-PDF und Reviewtabelle"),
    ("review_xlsx", "Review-Excel"),
    ("export", "Export Excel / CSV, Tabellen-Vorschau, Exportordner"),
    ("wizard", "Assistent"),
    ("web", "Web-Server und Offline-Bericht"),
    ("audit", "AUDIT-Spalten (Projektmodus)"),
]
OUTPUTS = ("review", "redline", "multitag", "review_xlsx", "export", "web")   # bei abgelaufener Lizenz gesperrt


class _Security(security.Security):
    def evaluate(self, raw, now=None):
        if not any(k in (raw or {}) for k in security._LIC_FIELDS + ("lic_sig",)):
            return security.Status("FULL", None, False, "FULL", "Full version: all positions")
        return super().evaluate(raw, now)


SEC = _Security(CONFIG)


def connect() -> sqlite3.Connection:
    con = sqlite3.connect(config_dir() / "admin.db", timeout=5)
    con.execute("create table if not exists meta(key text primary key, value text)")
    return con


def _read(function, default):
    try:
        con = connect()
        try:
            return function(con)
        finally:
            con.close()
    except sqlite3.Error:
        return default


def status() -> security.Status:
    return _read(lambda con: SEC.evaluate(SEC.load_raw(con)), SEC.evaluate(None))


def locked_keys() -> set[str]:
    """Vom Admin gesperrte Bereiche; bei abgelaufener Lizenz zusaetzlich alle Ausgaben."""
    keys = _read(SEC.load_locked_tabs, set())
    return keys | set(OUTPUTS) if status().expired else keys


def locked(key: str) -> bool:
    return key in locked_keys()


def cut_results(results: list) -> list:
    """Lizenzgrenze "Positionen je Ausgabelauf": die ersten n Tags ueber alle PDFs. Ohne Grenze dieselbe Liste."""
    limit = status().limit
    if limit is None:
        return results
    out, left = [], limit
    for result in results:
        out.append(dataclasses.replace(result, tags=result.tags[:left]))
        left = max(0, left - len(result.tags))
    return out


def cut_tags(tags: list) -> list:
    limit = status().limit
    return tags if limit is None else tags[:limit]
