"""Admin-Dialog (wie P3D Tag Compliance, plus Reiter "Web-Server"), Sperren in der Oberflaeche und Startpruefung."""
from __future__ import annotations

import logging

from PySide6.QtCore import QEvent, QObject
from PySide6.QtWidgets import (QCheckBox, QHBoxLayout, QLabel, QMessageBox, QPushButton, QTabWidget,
                               QVBoxLayout, QWidget)

from ..admin import config, security
from . import msgbox, web_control
from .ribbon import Ribbon
from .ribbon_heads import apply_group_heads
from .toolstrip import ToolStrip

log = logging.getLogger(__name__)

# Bereich -> Knoepfe im Menueband und in den Leisten ueber den Tabellen
RIBBON = {
    "project": ("project_pick", "project_mode", "pipes", "project_defs"),
    "settings": ("paths", "patterns", "settings_menu"),
    "import": ("scan", "folder", "files"),
    "data_link": ("data_link", "link_review"),
    "profile": ("table_profile",),
    "monitor": ("monitor",),
    "check_types": ("check_types",),
    "edit": ("edit", "save"),
    "review": ("review",),
    "redline": ("redline",),
    "review_xlsx": ("review_xlsx",),
    "export": ("xlsx", "csv", "open_exports", "preview"),
    "wizard": ("wizard",),
}
STRIPS = {
    "data_link": ("link_cols", "link_menu", "join", "two_tag"),
    "edit": ("autofill", "edit", "save"),
    "review": ("review",),
    "redline": ("redline",),
    "multitag": ("multitag", "review_table"),
    "export": ("excel_files", "excel_tags", "preview_tags"),
}


class _KeepDisabled(QObject):
    """Der Code schaltet Knoepfe selbst wieder ein (z. B. "Speichern"): gesperrte bleiben aus."""

    def eventFilter(self, obj, event):  # noqa: N802
        if event.type() == QEvent.EnabledChange and obj.property("admin_locked") and obj.isEnabled():
            obj.setProperty("admin_was_enabled", True)
            obj.setEnabled(False)
        return False


def _set_locked(widget: QWidget, on: bool) -> None:
    if on == bool(widget.property("admin_locked")):
        return
    if on:
        if not hasattr(widget, "_admin_filter"):
            widget._admin_filter = _KeepDisabled(widget)
            widget.installEventFilter(widget._admin_filter)
        widget.setProperty("admin_was_enabled", widget.isEnabled())
        widget.setProperty("admin_locked", True)
        widget.setEnabled(False)
    else:
        widget.setProperty("admin_locked", False)
        widget.setEnabled(bool(widget.property("admin_was_enabled")))


def apply_locks(window) -> None:
    """Gesperrte Bereiche ausgrauen und inaktiv schalten (sofort, auch nach dem Entsperren)."""
    locks = config.locked_keys()
    buttons: dict[str, list[QWidget]] = {}
    for key, names in RIBBON.items():
        buttons.setdefault(key, []).extend(window.ribbon.buttons[n] for n in names if n in window.ribbon.buttons)
    strips = window.findChildren(ToolStrip)
    for key, names in STRIPS.items():
        buttons.setdefault(key, []).extend(s.buttons[n] for s in strips for n in names if n in s.buttons)
    for key, widgets in buttons.items():
        for widget in widgets:
            _set_locked(widget, key in locks)


def blocked(parent, key: str) -> bool:
    """Vor jeder gesperrbaren Aktion (auch Tastenkuerzel und Kontextmenues): True = nicht ausfuehren."""
    if not config.locked(key):
        return False
    state = config.status()
    text = ("Die Lizenz ist abgelaufen – Ausgaben sind gesperrt." if state.expired and key in config.OUTPUTS
            else "Diese Funktion wurde vom Administrator gesperrt.")
    QMessageBox.information(parent, "Gesperrt", text)
    return True


class AdminDialog(security.AdminDialog):
    """Reiter "Licence", "Access" und "Tabs" (hier: Bereiche / Funktionen) aus ``security.py``, dazu "Web-Server"."""

    def __init__(self, window, con):
        self.window_ = window
        super().__init__(config.SEC, con, window, log=lambda msg, level="WARN": log.warning(msg),
                         on_change=lambda: apply_locks(window), tab_choices=config.FUNCTIONS)
        tabs = self.findChild(QTabWidget)
        tabs.setTabText(2, "Bereiche / Funktionen")
        tabs.addTab(self._web_tab(), "Web-Server")
        self.resize(860, 640)                            # vier Reiter ohne Blaetterpfeile

    def _load_lic(self) -> None:
        super()._load_lic()
        if not self.sec.load_raw(self.con):              # noch nie gespeichert = Vollversion
            self.r_all.setChecked(True)

    def _lock_tab(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        hint = QLabel("Angehakte Bereiche und Funktionen sind für Anwender ausgegraut und inaktiv. "
                      "Hilfe und Admin bleiben immer erreichbar.")
        hint.setWordWrap(True)
        lay.addWidget(hint)
        chosen = self.sec.load_locked_tabs(self.con)
        self._lock_boxes = {}
        for key, title in self._tab_choices:
            box = QCheckBox(title)
            box.setChecked(key in chosen)
            self._lock_boxes[key] = box
            lay.addWidget(box)
        lay.addStretch(1)
        save = QPushButton("Bereiche speichern")
        save.clicked.connect(self._save_locks)
        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(save)
        lay.addLayout(row)
        return page

    def _web_tab(self) -> QWidget:
        """Die bisherige Menueband-Gruppe "Web" wie im Menueband: Kopfleiste und grosse Symbolknoepfe."""
        window = self.window_
        page = QWidget()
        lay = QVBoxLayout(page)
        ribbon = Ribbon("Web")
        ribbon.findChild(QWidget, "RibbonTabBar").hide()
        group = ribbon.group("Web")
        for key, text, icon, slot, checkable, tip in (
                ("web_server", "Web-Server\naus", "connect", window.toggle_web_server, True, web_control.WEB_TIP),
                ("web_https", "HTTPS\naus", "connect", window.toggle_https, True,
                 "Web-Server verschlüsselt starten (https://). Ohne eigenes Zertifikat wird ein selbstsigniertes "
                 "erzeugt; die Browser warnen dann, bis ihm vertraut wird."),
                ("web_open", "Im Browser\nöffnen", "other", window.open_web_version, False,
                 "Web-Version auf diesem PC im Browser öffnen (startet den Server bei Bedarf)"),
                ("web_report", "Offline-\nBericht …", "report", window.create_offline_report, False,
                 "Offline-HTML-Bericht (markierte oder alle PDFs): eine HTML-Datei mit Tabellen, Viewer, Audit-Spalten, "
                 "Redline-PDF und Review-Excel – ohne Server, zum Weitergeben per Mail, Freigabe oder SharePoint")):
            button = group.large(key, text, icon, slot)
            button.setCheckable(checkable)
            button.setToolTip(tip)
        apply_group_heads(ribbon)
        self.web_buttons = ribbon.buttons
        row = QHBoxLayout()
        row.addWidget(ribbon)
        row.addStretch(1)
        lay.addLayout(row)
        hint = QLabel(web_control.WEB_TIP)
        hint.setWordWrap(True)
        lay.addWidget(hint)
        lay.addStretch(1)
        window.web_dialog_buttons = self.web_buttons
        window.refresh_web_buttons()
        self.finished.connect(lambda _result: setattr(window, "web_dialog_buttons", {}))
        return page


def open_admin(window) -> None:
    """Menueband "Admin": Passwortabfrage, dann der Dialog."""
    if not security.AdminDialog.ask(config.SEC, window):
        return
    con = config.connect()
    try:
        AdminDialog(window, con).exec()
    finally:
        con.close()
    apply_locks(window)


def guard_startup() -> bool:
    """Netzwerk- / Rechnerbindung beim Start pruefen und den Start zaehlen (Zeitlimit).

    Wie ``security.guard_startup``, aber mit ``msgbox.clicked`` (der uebersetzte Dialog macht ``is``-Vergleiche
    ungueltig)."""
    con = config.connect()
    try:
        while True:
            result = config.SEC.enforce(con)
            if result.ok:
                config.SEC.register_start(con)
                return True
            log.error("ACCESS DENIED: %s", result.reason)
            box = QMessageBox(QMessageBox.Critical, f"{config.APP} - not permitted", result.reason)
            admin = box.addButton("Admin ...", QMessageBox.ActionRole)
            box.addButton("Close", QMessageBox.RejectRole)
            box.exec()
            if msgbox.clicked(box, admin) is None:
                return False
            if security.AdminDialog.ask(config.SEC, None):
                security.AdminDialog(config.SEC, con).exec()
    finally:
        con.close()
