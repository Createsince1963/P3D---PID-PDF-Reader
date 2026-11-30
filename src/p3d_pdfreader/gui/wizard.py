"""Assistent (1.0.76): fuehrt Schritt fuer Schritt durch den Arbeitsablauf. Je Schritt Erklaerung, Stand, Bild aus dem
Handbuch (``assets/help``, Markierungen anklickbar), „Im Programm zeigen“ und „Ja, ausfuehren“ - ausgefuehrt wird nur
auf Klick. Das Fenster ist nicht modal; alle Eingaben macht der Nutzer in den gewohnten Dialogen."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from PySide6.QtCore import QRect, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (QCheckBox, QDialog, QFrame, QHBoxLayout, QLabel, QListWidget, QScrollArea, QVBoxLayout, QWidget)

from .. import i18n
from main_gui_kit.buttons import ButtonKind, action_button
from main_gui_kit.theme import LIGHT

from .. import paths
from ..core import emsr, type_filter
from .design import NOTE_QSS

HELP = Path(__file__).resolve().parent.parent / "assets" / "help"
IMAGE_WIDTH = 620                      # Mindestbreite der Bildanzeige


def help_sections() -> dict:
    """Abschnitte des Handbuch-Ablaufs (``workflow.js``) nach ``id``; leer, wenn die Datei fehlt."""
    try:
        text = (HELP / "workflow.js").read_text(encoding="utf-8")
        data = json.loads(text[text.index("const WF =") + len("const WF ="):].strip().rstrip(";"))
    except (OSError, ValueError):
        return {}
    return {s["id"]: s for s in data}


@dataclass
class Step:
    title: str
    text: str
    section: str = ""                       # Abschnitt im Handbuch (Bild und Markierungen)
    button: str = ""                        # Menueband-Knopf, den „Im Programm zeigen“ umrahmt
    target: Callable | None = None          # (Fenster) -> anderes Element zum Umrahmen
    run: Callable | None = None             # (Fenster) -> Aktion fuer „Ja, ausführen“
    run_label: str = "Ja, ausführen"
    state: Callable | None = None           # (Fenster) -> (erledigt, Text)


def _menu(key: str) -> Callable:
    return lambda w: w.ribbon.buttons[key].showMenu()


def _tags_header(w):
    w.tabs.setCurrentWidget(w.page)
    return w.page.tags.table.horizontalHeader()


def _project_state(w):
    name = getattr(w.project, "name", "") if w.project is not None else ""
    return (True, f"Projekt: {name}") if name else (False, "Kein Projekt gewählt (Standardmodus, auch möglich).")


def _paths_state(w):
    n = len(paths.PathSettings.load().existing_sources())
    return bool(n), f"{n} aktive(r) Quellordner." if n else "Noch kein aktiver Quellordner."


def _types_state(_w):
    off = type_filter.excluded()
    return True, f"{len(off)} Typ(en) abgewählt." if off else "Alle Typen werden geprüft."


def _scan_state(w):
    return bool(w.results), f"{len(w.results)} PDF(s) eingelesen." if w.results else "Noch keine PDF eingelesen."


def _list_state(w):
    table = w.links.table
    return table is not None, f"Importliste mit {len(table.rows)} Zeilen." if table else "Keine Importliste."


def _link_state(w):
    one, two = w.links.active(1), w.links.active(2)
    return two, f"Datenlink 1 (Dateien): {'aktiv' if one else 'inaktiv'} · Datenlink 2 (Tags): " \
                f"{'aktiv' if two else 'inaktiv'}"


def _emsr_state(w):
    if not w.links.active(2):
        return False, "Braucht Datenlink 2."
    chosen = [c.removeprefix(emsr.IMPORT_PREFIX) for c in emsr.selected(w.links.link)]
    return bool(chosen), "Ins PDF: " + ", ".join(chosen) if chosen else "Keine Spalte markiert."


def steps() -> list[Step]:
    return [
        Step("Projekt wählen", "Projekt anlegen, öffnen oder aus P3D Tag Compliance übernehmen. Ein Projekt speichert "
             "alle Einstellungen. Dieser Schritt ist freiwillig.", "project", "project_pick",
             run=_menu("project_pick"), run_label="Ja, Projektmenü öffnen", state=_project_state),
        Step("Quellordner festlegen", "Unter „Pfade“ die Ordner mit den PDF-Plots hinzufügen. Nur angehakte Ordner "
             "werden gescannt.", "paths", "paths", run=lambda w: w.edit_paths(), state=_paths_state),
        Step("Prüftypen wählen", "Vorfilter für die gesamte Prüfung, z. B. nur Instrument oder nur Equipment.",
             "types", "check_types", run=lambda w: w.choose_check_types(), state=_types_state),
        Step("PDFs einlesen", "Alle PDFs der Quellordner einlesen (Taste F5). Einzelne Ordner oder Dateien geht über "
             "„Ordner öffnen“ und „Dateien öffnen“.", "read", "scan", run=lambda w: w.scan(None), state=_scan_state),
        Step("Importliste laden", "Excel-Liste (z. B. Instrumenten-Gesamtliste) importieren. Sie wird mit den Tags "
             "verglichen.", "import", "data_link", run=_menu("data_link"), run_label="Ja, Listenmenü öffnen",
             state=_list_state),
        Step("Datenlinks setzen", "Rechtsklick auf einen Spaltenkopf: in der Dateiliste „Datenlink 1“ (z. B. "
             "Zeichnungsnr.), in der Tag-Tabelle „Datenlink 2“ (Tag). Die Spalte wird grün.", "link",
             target=_tags_header, state=_link_state),
        Step("Spalten fürs PDF markieren", "Rechtsklick auf einen Spaltenkopf der Tag-Tabelle › „ins PDF schreiben "
             "(EMSR-TAG)“. Markierte Spalten zeigen „PDF“. Die blauen Einträge erscheinen mit „Kommentare "
             "bearbeiten“ im Viewer und in der Redline-PDF.", target=_tags_header,
             run=lambda w: w.page.viewer.notes_button.setChecked(True), run_label="Ja, Einträge im Viewer zeigen",
             state=_emsr_state),
        Step("Gegen die Liste prüfen", "„Review Importliste“ zeigt: OK, Nicht in Liste, Fehlt im PDF, Zeichnung nicht "
             "gescannt.", "listcheck", "link_review", run=lambda w: w.show_link_review()),
        Step("Tags im Viewer prüfen", "PDF in der Dateiliste doppelklicken, Tag anklicken, mit F3 durch die "
             "Fundstellen. Review-Spalten ausfüllen (Knopf „Tabelle bearbeiten“) und mit Strg+S speichern.",
             "check", "edit", run=lambda w: w.tabs.setCurrentWidget(w.page), run_label="Ja, zur Tag-Tabelle"),
        Step("Review und Redline erzeugen", "Für markierte oder alle PDFs: Redline-PDF, Multi-Tag-PDF und "
             "Review-Excel.", "review", "review", run=lambda w: w.review()),
        Step("Ergebnis exportieren", "Dateien und Tags aller PDFs als Excel. Die Ausgaben liegen im Exportordner.",
             "export", "xlsx", run=lambda w: w.export("xlsx")),
    ]


class MarkedImage(QWidget):
    """Handbuch-Bild; die gewaehlte Markierung ist umrahmt, ein Klick ins Bild waehlt sie."""

    def __init__(self, on_pick: Callable[[int], None]):
        super().__init__()
        self.on_pick, self.pixmap, self.marks, self.current = on_pick, QPixmap(), [], -1

    def show_figure(self, figure: dict | None, width: int = IMAGE_WIDTH) -> None:
        """Bild in Anzeigebreite ``width`` (nie groesser als die Originalansicht). Die Dateien haben die doppelte
        Aufloesung; verkleinert wird auf die echten Bildschirmpixel, damit nichts unscharf wird."""
        source = QPixmap(str(HELP / figure["img"])) if figure else QPixmap()
        self.pixmap, size = source, source.size()
        if not source.isNull():
            ratio = self.devicePixelRatioF()
            shown = min(width, int(figure.get("w") or source.width()))
            self.pixmap = source.scaledToWidth(round(shown * ratio), Qt.SmoothTransformation)
            self.pixmap.setDevicePixelRatio(ratio)
            size = self.pixmap.deviceIndependentSize().toSize()
        self.marks, self.current = (figure or {}).get("marks", []), -1
        self.setFixedSize(size)
        self.update()

    def rect_of(self, mark: dict) -> QRectF:
        x, y, w, h = mark["rect"]                                  # Prozent des Bildes
        return QRectF(x * self.width() / 100, y * self.height() / 100, w * self.width() / 100,
                      h * self.height() / 100)

    def paintEvent(self, _event):  # noqa: N802
        painter = QPainter(self)
        painter.drawPixmap(0, 0, self.pixmap)
        for n, mark in enumerate(self.marks):
            painter.setPen(QPen(QColor(LIGHT.err if n == self.current else LIGHT.accent), 3 if n == self.current else 1))
            painter.drawRect(self.rect_of(mark))
        painter.end()

    def mousePressEvent(self, event):  # noqa: N802
        hits = [(self.rect_of(m).width() * self.rect_of(m).height(), n) for n, m in enumerate(self.marks)
                if self.rect_of(m).contains(event.position())]
        if hits:
            self.on_pick(min(hits)[1])


class Wizard(QDialog):
    def __init__(self, window):
        super().__init__(window, Qt.Tool)
        self.win, self.steps, self.sections = window, steps(), help_sections()
        self.index = 0
        self._frame: QFrame | None = None
        self.setWindowTitle("Assistent – Arbeitsablauf")
        self.setWindowFlag(Qt.WindowMaximizeButtonHint, True)
        screen = window.screen().availableGeometry()
        self.resize(min(1280, screen.width() - 80), min(860, screen.height() - 80))
        self._figure: dict | None = None
        root = QHBoxLayout(self)
        self.list = QListWidget()
        self.list.setFixedWidth(230)
        self.list.currentRowChanged.connect(self.show_step)
        root.addWidget(self.list)
        right = QVBoxLayout()
        root.addLayout(right, 1)
        self.title = QLabel()
        font = self.title.font()
        font.setPointSizeF(font.pointSizeF() * 1.35)
        font.setBold(True)
        self.title.setFont(font)
        self.text, self.state, self.hint = QLabel(), QLabel(), QLabel()
        for label in (self.title, self.text, self.state, self.hint):
            label.setWordWrap(True)
            right.addWidget(label)
        self.hint.setStyleSheet(NOTE_QSS)
        self.image = MarkedImage(lambda n: self.marks.setCurrentRow(n))
        self.fit_image = QCheckBox("Ganzes Bild einpassen")       # aus = Originalgroesse, gut lesbar
        self.fit_image.toggled.connect(lambda _on: self._draw_figure())
        right.addWidget(self.fit_image)
        area = self.area = QScrollArea()
        area.setWidget(self.image)
        right.addWidget(area, 3)
        self.marks = QListWidget()
        self.marks.currentRowChanged.connect(self._pick_mark)
        right.addWidget(self.marks, 1)
        row = QHBoxLayout()
        right.addLayout(row)
        self.back = action_button("Zurück", ButtonKind.NEUTRAL)
        self.show_button = action_button("Im Programm zeigen", ButtonKind.NEUTRAL)
        self.run_button = action_button("Ja, ausführen", ButtonKind.SECONDARY)
        self.next = action_button("Weiter", ButtonKind.NEUTRAL)
        for button, slot in ((self.back, lambda: self.go(-1)), (self.show_button, self.highlight),
                             (self.run_button, self.run), (self.next, lambda: self.go(1))):
            button.clicked.connect(slot)
        row.addWidget(self.back)
        row.addStretch(1)
        for button in (self.show_button, self.run_button, self.next):
            row.addWidget(button)
        for n, step in enumerate(self.steps, start=1):
            self.list.addItem(f"{n}. {i18n.tr(step.title)}")
        self._timer = QTimer(self)                      # Stand nachfuehren, waehrend der Nutzer im Programm arbeitet
        self._timer.timeout.connect(self.refresh_state)
        self._timer.start(1500)
        self.list.setCurrentRow(0)

    @property
    def step(self) -> Step:
        return self.steps[self.index]

    def go(self, delta: int) -> None:
        self.list.setCurrentRow(max(0, min(self.index + delta, len(self.steps) - 1)))

    def show_step(self, index: int) -> None:
        if index < 0:
            return
        self.index = index
        step = self.step
        self.title.setText(i18n.tr(f"Schritt {index + 1} von {len(self.steps)}: {step.title}"))
        self.text.setText(i18n.tr(step.text))
        figures = self.sections.get(step.section, {}).get("figs", [])
        figure = figures[0] if figures else None
        self._figure = figure
        self._draw_figure()
        self.marks.clear()
        for n, mark in enumerate(self.image.marks, start=1):
            self.marks.addItem(f"{n}. {i18n.tr(mark.get('title', ''))} – {i18n.tr(mark.get('text', ''))}")
        for widget in (self.area, self.fit_image, self.marks):
            widget.setVisible(figure is not None)
        self.hint.setText(i18n.tr("Beispielbild aus dem Handbuch: Eintrag oder Rahmen anklicken.") if figure else "")
        self.show_button.setVisible(bool(step.button or step.target))
        self.run_button.setVisible(step.run is not None)
        self.run_button.setText(i18n.tr(step.run_label))
        self.back.setEnabled(index > 0)
        self.next.setEnabled(index < len(self.steps) - 1)
        self.refresh_state()

    def _draw_figure(self) -> None:
        width = max(IMAGE_WIDTH, self.area.viewport().width() - 4)
        if not self.fit_image.isChecked() and self._figure:
            width = int(self._figure.get("w") or width)
        current = self.image.current
        self.image.show_figure(self._figure, width)
        self.image.current = current

    def resizeEvent(self, event):  # noqa: N802
        super().resizeEvent(event)
        self._draw_figure()

    def showEvent(self, event):  # noqa: N802
        super().showEvent(event)
        QTimer.singleShot(0, self, self._draw_figure)       # erst jetzt ist die Breite bekannt

    def refresh_state(self) -> None:
        for n, step in enumerate(self.steps):
            done = step.state is not None and step.state(self.win)[0]
            self.list.item(n).setText(f"{'✓ ' if done else ''}{n + 1}. {i18n.tr(step.title)}")
        step = self.step
        self.state.setText((i18n.tr("Stand: ") + i18n.tr(step.state(self.win)[1])) if step.state else "")

    def _pick_mark(self, row: int) -> None:
        self.image.current = row
        self.image.update()
        if row >= 0:
            center = self.image.rect_of(self.image.marks[row]).center()
            self.image.parentWidget().parentWidget().ensureVisible(int(center.x()), int(center.y()))

    def _widget(self):
        step = self.step
        if step.target is not None:
            return step.target(self.win)
        button = self.win.ribbon.buttons.get(step.button)
        if button is not None:                          # eingeklappte Gruppe erst aufklappen
            for group in self.win.ribbon_fold.groups:
                if group.isAncestorOf(button):
                    self.win.ribbon_fold.set_collapsed(group, False)
        return button

    def highlight(self) -> None:
        self._widget()
        QTimer.singleShot(120, self, self._draw_frame)  # erst nach dem Aufklappen ist die Lage bekannt

    def _draw_frame(self) -> None:
        widget = self._widget()
        self.clear_frame()
        if widget is None:
            return
        host = widget.window()
        origin = widget.mapTo(host, widget.rect().topLeft())
        frame = QFrame(host)
        frame.setAttribute(Qt.WA_TransparentForMouseEvents)
        frame.setObjectName("WizardFrame")
        frame.setStyleSheet(f"#WizardFrame {{ border: 3px solid {LIGHT.err}; background: transparent; }}")
        frame.setGeometry(QRect(origin, widget.size()).adjusted(-3, -3, 3, 3))
        frame.show()
        frame.raise_()
        self._frame = frame
        QTimer.singleShot(4000, self, self.clear_frame)

    def clear_frame(self) -> None:
        if self._frame is not None:
            self._frame.hide()
            self._frame.deleteLater()
            self._frame = None

    def run(self) -> None:
        button = self.win.ribbon.buttons.get(self.step.button)
        if button is not None and not button.isEnabled():
            self.state.setText(i18n.tr("Stand: noch nicht verfügbar – zuerst die vorherigen Schritte ausführen."))
            return
        if button is not None:
            self._widget()                              # Menues oeffnen sich an einem sichtbaren Knopf
        self.step.run(self.win)
        self.refresh_state()

    def done(self, result: int) -> None:
        self.clear_frame()
        super().done(result)
