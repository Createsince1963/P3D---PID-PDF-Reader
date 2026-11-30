"""Multi-Review-Viewer (1.0.60): die PDF der gewaehlten Zeile gross links, rechts im Raster (3 x 2) die PDFs der
anderen Zeichnungen, in denen dasselbe Tag in der Datenbank steht - je Feld ein Reiter mit der PID-Nummer, auf die
Fundstelle gezoomt. Mehr als sechs Zeichnungen liegen als weitere Reiter in den Feldern. Seit 1.0.64 eine Ansicht innerhalb des
PDF-Viewers (kein eigenes Fenster). PDFs werden erst beim Anzeigen ihres Reiters geladen und nur gelesen.

Je Feld: ▁ einklappen (die PDF bleibt als Reiter mit ihrem Namen in der Leiste oben und kommt per Klick zurueck) und
✕ schliessen (aus dem Viewer entfernen). Die sichtbaren Felder teilen sich den Platz neu. ⛶ Vollbild zeigt nur
dieses Feld, die anderen klappen ein (nochmal ⛶ = vorherige Anordnung). Der Reiter der Review-PDF ist gruen.
„PDF erstellen“ gibt die Anordnung wie angezeigt aus oder die ganzen PDFs mit Kommentaren.

„Kommentare bearbeiten“ zeigt in allen Feldern die roten Review-Eintraege; sie lassen sich auf freie Flaechen
ziehen. Die Positionen gelten je PDF - dieselben wie im Hauptviewer und in der Multi-Tag-PDF."""
from __future__ import annotations

from typing import Callable

from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtWidgets import (QGridLayout, QHBoxLayout, QLabel, QMenu, QSplitter, QTabWidget, QToolButton,
                               QVBoxLayout, QWidget)

from main_gui_kit.theme import LIGHT

from ..core.multitag import Reference
from . import appearance
from .design import NOTE_QSS
from .preview import PdfPreview
from .view_export import panel_of

COLUMNS, CELLS = 3, 6
REVIEW_COLOR = appearance.ACCENT_CHOICES[1]     # dunkelgruen: die PDF, die gerade im Review ist
PANE_CONTEXT = 0.045        # Umfeld je Seite beim Zoom auf das Tag (Anteil der Seitenbreite): die Felder sind schmal


class Pane(QWidget):
    """Eine PDF mit der Markierung des Tags; geladen wird beim ersten Anzeigen."""

    def __init__(self, reference: Reference, monochrome: bool, parent=None):
        super().__init__(parent)
        self.reference, self.loaded = reference, False
        self.center = None                      # Bildmitte, bleibt beim Neuverteilen der Felder
        self.notes_of: Callable | None = None   # (PdfResult) -> Eintraege, solange „Kommentare bearbeiten“ an ist
        lay = QVBoxLayout(self)
        lay.setContentsMargins(2, 2, 2, 2)
        lay.setSpacing(2)
        text = " · ".join(reference.entries) or "–"
        if reference.result is None:
            text += " – Zeichnung nicht gescannt"
        elif reference.tag is None:
            text += " – Tag in dieser PDF nicht gefunden"
        self.note = QLabel(text)
        self.note.setStyleSheet(f"color: {LIGHT.err}; font-weight: 600;")
        self.note.setWordWrap(True)
        lay.addWidget(self.note)
        self.preview = None
        if reference.result is not None:
            self.preview = PdfPreview()
            self.preview.mark_color = LIGHT.err                  # das gezeigte Tag rot ...
            self.preview.mark_yellow = True                      # ... und hellgelb hinterlegt (Multi-Tag)
            self.preview.set_monochrome(monochrome)
            lay.addWidget(self.preview, 1)
        else:
            empty = QLabel("Keine PDF zu dieser Zeichnung eingelesen.")
            empty.setAlignment(Qt.AlignCenter)
            empty.setStyleSheet(NOTE_QSS)
            lay.addWidget(empty, 1)

    def remember(self) -> None:
        if self.preview is not None and self.loaded and self.isVisible():
            self.center = self.preview.mapToScene(self.preview.viewport().rect().center())

    def restore(self) -> None:
        if self.preview is not None and self.center is not None:
            self.preview.centerOn(self.center)

    def load(self) -> None:
        if self.loaded or self.preview is None:
            return
        self.loaded = True
        self.preview.show_pdf(self.reference.result.path)
        self.show_notes()
        tag = self.reference.tag
        if tag is None:
            return
        hits = tag.hits or [(0, tag.rect)]
        # erst nach dem Anordnen zoomen, sonst kennt die Ansicht ihre Groesse noch nicht
        QTimer.singleShot(0, self, lambda: self._mark(hits, tag.tag))
        QTimer.singleShot(150, self, lambda: self._mark(hits, tag.tag))     # nach dem endgueltigen Aufteilen

    def show_notes(self) -> None:
        if self.preview is not None and self.loaded:
            self.preview.show_notes(self.notes_of(self.reference.result) if self.notes_of else [])

    def _mark(self, hits, label: str) -> None:
        """Auf die Fundstelle gezoomt, mit Umfeld (Doppelklick zeigt die ganze Seite)."""
        view = self.preview
        view.mark(hits, 0, label, context=PANE_CONTEXT)
        view.set_info("")                       # Tag und PID stehen ueber der Ansicht


class MultiReviewViewer(QWidget):
    def __init__(self, title: str, main: Reference, others: list[Reference], monochrome: bool = False,
                 notes_of: Callable | None = None, on_moved: Callable | None = None, on_reset: Callable | None = None,
                 export_full: Callable | None = None, export_view: Callable | None = None):
        """``notes_of(result)`` liefert die Eintraege einer PDF; ``on_moved(result, key, x, y)`` und
        ``on_reset(result, key)`` speichern verschobene Positionen."""
        super().__init__()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)
        self._notes_of, self._on_moved, self._on_reset = notes_of, on_moved, on_reset
        top = QHBoxLayout()
        self.notes_button = QToolButton()
        self.notes_button.setText("✥ Kommentare bearbeiten")
        self.notes_button.setCheckable(True)
        self.notes_button.setToolTip("Rote Review-Einträge zeigen und mit der Maus auf freie Flächen ziehen\n"
                                     "(Rechtsklick: Position zurücksetzen). Gilt auch für die Multi-Tag-PDF.")
        self.notes_button.setStyleSheet(f"QToolButton {{ padding: 3px 10px; border: 1px solid {LIGHT.border}; "
                                        f"border-radius: 3px; background: {LIGHT.card}; }} QToolButton:checked "
                                        f"{{ background: {appearance.accent()}; color: white; }}")
        self.notes_button.setVisible(notes_of is not None)
        top.addWidget(self.notes_button)
        self.title = title
        self._export_full, self._export_view = export_full, export_view
        self.pdf_button = QToolButton()
        self.pdf_button.setText("⎙ PDF erstellen")
        self.pdf_button.setPopupMode(QToolButton.InstantPopup)
        self.pdf_button.setToolTip("PDF aus dem Viewer erstellen")
        self.pdf_button.setStyleSheet(f"QToolButton {{ padding: 3px 18px 3px 10px; border: 1px solid {LIGHT.border}; "
                                      f"border-radius: 3px; background: {LIGHT.card}; }}")
        menu = QMenu(self.pdf_button)
        self.view_action = menu.addAction("Anordnung wie angezeigt (Ausschnitte, Rahmen, Einträge)",
                                          lambda: self._export_view and self._export_view(self))
        self.full_action = menu.addAction("Ganze PDFs der sichtbaren Felder mit Kommentaren",
                                          lambda: self._export_full and self._export_full(
                                              [p.reference.result for p in self.visible_panes() if p.reference.result]))
        self.pdf_button.setMenu(menu)
        self.pdf_button.setVisible(export_view is not None)
        top.addWidget(self.pdf_button)
        self._maximized: Pane | None = None
        self._before: list = []
        self._saved = None                   # (Ansicht, Vergroesserung, Mitte) vor dem Vollbild
        self._pending = False                # Wiederherstellen der Bildmitte steht noch aus
        # Leiste der eingeklappten PDFs (je ein Reiter mit dem PDF-Namen)
        self.folded_bar = QWidget()
        self._bar = QHBoxLayout(self.folded_bar)
        self._bar.setContentsMargins(0, 0, 0, 0)
        self._bar.setSpacing(4)
        caption = QLabel("Eingeklappt:")
        caption.setStyleSheet(NOTE_QSS)
        self._bar.addWidget(caption)
        self._bar.addStretch(1)
        top.addWidget(self.folded_bar, 1)
        lay.addLayout(top)
        self.main_pane = Pane(main, monochrome)
        self.panes = [Pane(ref, monochrome) for ref in others]
        for pane in [self.main_pane, *self.panes]:
            if pane.preview is not None:
                pane.preview.note_moved.connect(lambda key, x, y, p=pane: self._moved(p, key, x, y))
                pane.preview.note_reset.connect(lambda key, p=pane: self._reset(p, key))
        self.notes_button.toggled.connect(self.set_notes)
        self.folded: dict[Pane, QToolButton] = {}
        self.closed: set[Pane] = set()
        self.cells: list[QTabWidget] = []
        self.main_tabs: QTabWidget | None = None
        self.splitter = QSplitter(Qt.Horizontal)
        lay.addWidget(self.splitter, 1)
        self.main_host = QWidget()
        QVBoxLayout(self.main_host).setContentsMargins(0, 0, 0, 0)
        grid_host = QWidget()
        self.grid = QGridLayout(grid_host)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(6)
        self.empty = QLabel("Alle Vergleichs-PDFs sind eingeklappt oder geschlossen." if others
                            else "Das Tag steht in der Datenbank nur auf dieser Zeichnung.")
        self.empty.setAlignment(Qt.AlignCenter)
        self.empty.setStyleSheet(NOTE_QSS)
        self.splitter.addWidget(self.main_host)
        self.splitter.addWidget(grid_host)
        self.splitter.setStretchFactor(0, 1)
        self.splitter.setStretchFactor(1, 2)
        self._rebuild()
        self.splitter.setSizes([600, 1300])

    # --- Review-Eintraege verschieben ------------------------------------------------------------------------------
    def set_notes(self, on: bool) -> None:
        for pane in [self.main_pane, *self.panes]:
            pane.notes_of = self._notes_of if on else None
            pane.show_notes()

    def _moved(self, pane: Pane, key: str, x: float, y: float) -> None:
        if self._on_moved is not None:
            self._on_moved(pane.reference.result, key, x, y)
            QTimer.singleShot(0, pane.show_notes)       # erst nach dem Mausereignis neu zeichnen

    def _reset(self, pane: Pane, key: str) -> None:
        if self._on_reset is not None:
            self._on_reset(pane.reference.result, key)
            QTimer.singleShot(0, pane.show_notes)

    def _shown(self, pane: Pane) -> bool:
        return pane not in self.folded and pane not in self.closed

    def _tabs(self, panes: list[Pane]) -> QTabWidget:
        tabs = QTabWidget()
        tabs.setElideMode(Qt.ElideNone)
        tabs.setUsesScrollButtons(True)
        for pane in panes:
            index = tabs.addTab(pane, pane.reference.drawing or "–")
            tabs.setTabToolTip(index, "\n".join(pane.reference.entries))
        corner = QWidget()
        row = QHBoxLayout(corner)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(2)
        if self.main_pane in panes:                      # die PDF im Review: gruener Reiter
            tabs.setStyleSheet(f"QTabBar::tab {{ background: {REVIEW_COLOR}; color: white; font-weight: 600; "
                               f"padding: 4px 12px; border-radius: 3px; }}")
        for symbol, tip, action in (("⛶", "Vollbild: nur dieses Feld, die anderen klappen ein (nochmal = zurück)",
                                     self.maximize),
                                    ("▁", "Einklappen – bleibt als Reiter in der Leiste oben", self.fold),
                                    ("✕", "Schließen", self.close_pane)):
            button = QToolButton()
            button.setText(symbol)
            button.setToolTip(tip)
            button.clicked.connect(lambda _c=False, t=tabs, run=action: run(t.currentWidget()))
            row.addWidget(button)
        tabs.setCornerWidget(corner, Qt.TopRightCorner)
        tabs.currentChanged.connect(lambda i, t=tabs: t.widget(i) and t.widget(i).load())
        return tabs

    def _active(self) -> list[QTabWidget]:
        return [t for t in [self.main_tabs, *self.cells] if t is not None]

    def _rebuild(self, current: Pane | None = None) -> None:
        """Sichtbare Felder neu verteilen; die geladenen PDFs behalten Zoom und Lage."""
        if not self._pending:                            # sonst noch nicht angeordnet: alte Mitte behalten
            for pane in [self.main_pane, *self.panes]:
                pane.remember()
        old = self._active()
        front = {t.currentWidget() for t in old} | ({current} if current else set())
        for tabs in old:
            while tabs.count():                          # PDFs erhalten, nur die Reiterfelder neu bauen
                pane = tabs.widget(0)
                tabs.removeTab(0)
                pane.setParent(self)
                pane.hide()
            tabs.hide()
            tabs.deleteLater()          # bleibt bis dahin beim Eltern-Widget: sein Knopf kann gerade klicken
            if self.grid.indexOf(tabs) >= 0:
                self.grid.removeWidget(tabs)
            elif self.main_host.layout().indexOf(tabs) >= 0:
                self.main_host.layout().removeWidget(tabs)
        self.main_tabs, self.cells = None, []
        if self._shown(self.main_pane):
            self.main_tabs = self._tabs([self.main_pane])
            self.main_host.layout().addWidget(self.main_tabs)
        self.main_host.setVisible(self.main_tabs is not None)
        shown = [p for p in self.panes if self._shown(p)]
        self.grid.removeWidget(self.empty)
        self.empty.hide()
        for row in range(2):
            self.grid.setRowStretch(row, 0)
        for column in range(COLUMNS):
            self.grid.setColumnStretch(column, 0)
        if not shown:
            self.grid.addWidget(self.empty, 0, 0)        # erst einhaengen, dann zeigen (sonst eigenes Fenster)
            self.empty.show()
        for i in range(min(CELLS, len(shown))):
            cell = self._tabs(shown[i::CELLS])           # ab der 7. Zeichnung als weitere Reiter
            for pane in shown[i::CELLS]:
                if pane in front:
                    cell.setCurrentWidget(pane)
            self.cells.append(cell)
            self.grid.addWidget(cell, i // COLUMNS, i % COLUMNS)
            self.grid.setRowStretch(i // COLUMNS, 1)
            self.grid.setColumnStretch(i % COLUMNS, 1)
        self.folded_bar.setVisible(bool(self.folded))
        if self.isVisible():
            self._load_visible()
            self._pending = True
            QTimer.singleShot(150, self._restore)       # nach dem Anordnen: gleiche Stelle wie vorher

    def _restore(self) -> None:
        self._pending = False
        for tabs in self._active():
            if tabs.currentWidget() is not None:
                tabs.currentWidget().restore()

    def _load_visible(self) -> None:
        for tabs in self._active():
            if tabs.currentWidget() is not None:
                tabs.currentWidget().load()

    def fold(self, pane: Pane) -> None:
        if pane is None or not self._shown(pane):
            return
        button = QToolButton()
        button.setText(pane.reference.drawing or "–")
        button.setToolTip("Wieder anzeigen\n" + "\n".join(pane.reference.entries))
        button.clicked.connect(lambda _c=False, p=pane: self.unfold(p))
        if pane is self.main_pane:
            button.setStyleSheet(f"background: {REVIEW_COLOR}; color: white; font-weight: 600; padding: 3px 12px; "
                                 "border-radius: 3px;")
        self._bar.insertWidget(self._bar.count() - 1, button)
        self.folded[pane] = button
        self._rebuild()

    def unfold(self, pane: Pane) -> None:
        button = self.folded.pop(pane, None)
        if button is None:
            return
        self._bar.removeWidget(button)
        button.hide()
        button.deleteLater()
        self._rebuild(pane)

    def close_pane(self, pane: Pane) -> None:
        if pane is not None:
            self.closed.add(pane)
            self._rebuild()

    # --- Vollbild ---------------------------------------------------------------------------------------------------
    def visible_panes(self) -> list[Pane]:
        """Die gerade angezeigten Felder (je Reiterfeld der vordere Reiter)."""
        return [t.currentWidget() for t in self._active() if t.currentWidget() is not None]

    def maximize(self, pane: Pane) -> None:
        if pane is None:
            return
        if self._maximized is pane:                          # zurueck zur vorherigen Anordnung
            self._maximized = None
            for other in self._before:
                self.unfold(other)
            self._before = []
            if self._saved is not None:                      # Vergroesserung wie vor dem Vollbild
                view, transform, center = self._saved
                self._saved = None
                QTimer.singleShot(200, lambda: (view.setTransform(transform), view.centerOn(center)))
            return
        view = pane.preview
        region = view.mapToScene(view.viewport().rect()).boundingRect() if view is not None and pane.loaded else None
        if region is not None and self._maximized is None:
            self._saved = (view, view.transform(), region.center())
        self.unfold(pane)
        others = [p for p in [self.main_pane, *self.panes] if p is not pane and self._shown(p)]
        for other in others:
            self.fold(other)
        self._maximized, self._before = pane, self._before + others
        if region is not None:                               # denselben Ausschnitt gross zeigen
            QTimer.singleShot(80, lambda: view.fitInView(region, Qt.KeepAspectRatio))

    # --- Ausgabe „wie angezeigt“ ------------------------------------------------------------------------------------
    def view_panels(self) -> tuple[list, float]:
        """(Felder fuer ``view_pdf``, Seitenverhaeltnis der angezeigten Flaeche)."""
        area = self.splitter
        width, height = max(1, area.width()), max(1, area.height())
        panels = []
        for pane in self.visible_panes():
            origin = pane.mapTo(area, QPoint(0, 0))
            slot = (origin.x() / width, origin.y() / height, (origin.x() + pane.width()) / width,
                    (origin.y() + pane.height()) / height)
            if pane.preview is None:
                continue
            color = REVIEW_COLOR if pane is self.main_pane else appearance.accent()      # Reiterfarben wie im Viewer
            panel = panel_of(pane.preview, slot=slot, title=pane.reference.drawing,
                             subtitle=" · ".join(pane.reference.entries), tab_color=color)
            if panel is not None:
                panels.append(panel)
        return panels, width / height

    def activate(self) -> None:
        """Nach dem Einhaengen in den Viewer: sichtbare PDFs laden."""
        self._load_visible()

    def embed(self) -> None:
        """Im Viewer: „Kommentare bearbeiten“ und „PDF erstellen“ stehen nur einmal, in der Leiste des Viewers."""
        self.notes_button.hide()
        self.pdf_button.hide()
