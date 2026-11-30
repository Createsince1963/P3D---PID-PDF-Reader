r"""Gemeinsame Einstellungen und Tabellenzeilen fuer Web-Server und Offline-Bericht (1.0.67).

Projekt, Projektmodus, Importliste, Datenlink-Felder und Zeichen-Ersetzung kommen aus ``config\`` - so, wie sie in der
Desktop-App am Server-PC stehen. Der Web-Server liest sie nur, er schreibt sie nie. Die Ansicht (Prueftypen, 2TAG,
Abgleich, Importspalten) waehlt jeder Browser selbst (``View``)."""
from __future__ import annotations

import json
import logging
import threading
from dataclasses import dataclass, field

from ..core import data_link, list_check, project_store, tables, tag_edit, type_filter
from ..core.data_link import DataLink, ImportTable
from ..core.project_defs import ProjectDB, is_fault_status
from ..core.review_store import FIELDS, ReviewStore, is_faulty
from ..paths import config_dir

log = logging.getLogger("p3d_pdfreader.web")
_LOCK = threading.RLock()
_TABLES: dict = {}          # Datei -> (Stand, ImportTable)
_LINKS: dict = {}           # (Datei, Stand, Felder, 2TAG) -> DataLink
_CHECKERS: dict = {}        # (Datenbank, Stand, Ersetzungsregel) -> Checker | None


@dataclass
class View:
    """Ansichtswahl eines Browsers."""
    exclude: list = field(default_factory=list)     # abgewaehlte Prueftypen
    two_tag: bool = False
    join: str = data_link.JOIN_PDF
    link_cols: bool = True
    removed: bool = False                           # aus dem Review genommene Tags zeigen

    @classmethod
    def parse(cls, data) -> "View":
        data = data if isinstance(data, dict) else {}
        exclude = data.get("exclude")
        join = data.get("join")
        return cls([str(t)[:80] for t in exclude[:50]] if isinstance(exclude, list) else [],
                   bool(data.get("two_tag")), join if join in data_link.JOIN_MODES else data_link.JOIN_PDF,
                   bool(data.get("link_cols", True)), bool(data.get("removed")))


def state() -> dict:
    try:
        data = json.loads((config_dir() / "state.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _stamp(path) -> tuple | None:
    try:
        st = path.stat()
    except OSError:
        return None
    return st.st_mtime_ns, st.st_size


def apply_tag_edit(data: dict | None = None) -> None:
    """Zeichen-Ersetzung der Desktop-App uebernehmen (wirkt in ``core`` auf Anzeige, Pruefung und Export)."""
    rule = (state() if data is None else data).get("tag_edit")
    rule = rule if isinstance(rule, dict) else {}
    find, to = str(rule.get("find", "")), str(rule.get("to", ""))
    if not find or tag_edit.TagEdit.problem(find, to):
        find, to = "", ""
    if (tag_edit.RULE.find, tag_edit.RULE.to) != (find, to):
        tag_edit.RULE.set(find, to)


class Shared:
    """Stand der gemeinsamen Einstellungen fuer eine Anfrage."""

    def __init__(self, two_tag: bool = False) -> None:
        data = state()
        apply_tag_edit(data)
        fields = data.get("data_link_fields")
        self.fields = {str(k): str(v) for k, v in fields.items()} if isinstance(fields, dict) else {}
        self.positions = data.get("multitag_positions") if isinstance(data.get("multitag_positions"), dict) else {}
        self.table, self.link = self._link(two_tag)
        self.project_mode = bool(data.get("project_mode"))
        self.db = project_store.active()
        base = self._checker(self.db) if self.project_mode and self.db is not None else None
        self.checker = (list_check.ListChecker(base, lambda: (self.link, self.fields)) if base is not None else None)

    def _link(self, two_tag: bool):
        with _LOCK:
            path = ImportTable.file(config_dir())
            stamp = _stamp(path)
            if stamp is None:
                return None, None
            hit = _TABLES.get(path)
            if hit is None or hit[0] != stamp:
                hit = _TABLES[path] = (stamp, ImportTable.load(config_dir()))
                _LINKS.clear()
            table = hit[1]
            if table is None:
                return None, None
            key = (path, stamp, tuple(sorted(self.fields.items())), bool(two_tag))
            link = _LINKS.get(key)
            if link is None:
                link = _LINKS[key] = DataLink(table, self.fields, two_tag)
            return table, link

    @staticmethod
    def _checker(db_path):
        with _LOCK:
            key = (db_path, _stamp(db_path), tag_edit.RULE.find, tag_edit.RULE.to)
            if key not in _CHECKERS:
                _CHECKERS.clear()
                try:
                    with ProjectDB.readonly(db_path) as db:
                        _CHECKERS[key] = db.checker()
                except Exception:  # noqa: BLE001 - defekte oder alte Datenbank: ohne Projektpruefung
                    log.exception("Projekt-Datenbank %s", db_path)
                    _CHECKERS[key] = None
            return _CHECKERS[key]

    def active(self, n: int) -> bool:
        return self.link is not None and self.link.active(n)

    def linked(self) -> bool:
        """Tag-Tabelle kann Importspalten zeigen."""
        return self.active(2) and self.fields.get("tags", "") in tables.TAG_COLS

    def info(self) -> dict:
        project = self.checker.project if self.checker is not None else (self.db.stem if self.db else "")
        table = self.table
        return {"project": project, "project_mode": self.checker is not None,
                "tag_edit": tag_edit.RULE.describe(),
                "link": {"source": table.source if table else "", "rows": len(table.rows) if table else 0,
                         "link1": self.active(1), "link2": self.active(2), "linked": self.linked(),
                         "columns": ["Treffer", *self.link.columns] if self.linked() else [],
                         "field_files": self.fields.get("files", ""), "field_tags": self.fields.get("tags", "")},
                "join_modes": data_link.JOIN_MODES}


def tag_rows(result, shared: Shared, view: View, tag_json) -> list[dict]:
    """Zeilen der Tag-Tabelle einer PDF als JSON - dieselben wie in der Desktop-App (``core.tables``)."""
    store = ReviewStore(result.path)
    tags = type_filter.apply(result.tags)
    if not view.removed:
        tags = [t for t in tags if not store.is_removed(t.type, t.tag)]
    checker = list_check.bind(shared.checker, result)
    rows = tables.base_rows(result, tags, store, checker, False, shared.link, shared.fields)
    if shared.linked() and view.link_cols:
        joined = tables.joined_rows(result, rows, shared.link, shared.fields, view.join)
    else:
        joined = [(i, row, None) for i, row in enumerate(rows)]
    scan = tables.scan_values(result)
    out = []
    for index, row, hits in joined:
        imp = None if hits is None else [len(hits), *shared.link.values_or_na(hits)]
        if index is None:                           # Importzeile ohne PDF-Tag
            item = {"na": True, "type": data_link.NA, "tag": data_link.NA, "count": 0, "pages": data_link.NA,
                    "page": 0, "duplicate": False, "hits": [], "audit": dict.fromkeys(FIELDS, ""), "n": len(out)}
        else:
            tag = tags[index]
            item = tag_json(tag, store)
            item["scan"] = scan
            item["comment"] = row[tables.TAG_COLS.index(tables.COMMENT)]
            shown = tag_edit.apply(tag.tag)
            if shown != tag.tag:
                item["shown"] = shown
            first = tables.FIRST_FIELD                            # Review wie angezeigt (Doppelwert: kein „OK“)
            item["audit"] = dict(zip(FIELDS, row[first:first + len(FIELDS)]))
            if checker is not None:
                item["check"] = row[tables.CHECK_COL:tables.CHECK_COL + 2]
                item["rule_fault"] = is_fault_status(item["check"][0])
                item["fault"] = is_faulty(tag, store, checker)
            note = tables.multi_note(shared.link, shared.fields, row, result)
            if note:
                item["multi"] = note
            if store.is_removed(tag.type, tag.tag):
                item["removed"] = True
        if imp is not None:
            item["imp"] = imp
        out.append(item)
    return out
