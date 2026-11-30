"""Welche PDFs geprueft werden (1.0.71): Spalte „Aktiv“ (Haken je PDF) und PDF-Namensfilter am Kopf der Spalte „PDF“.

Geprueft wird eine PDF, wenn sie angehakt ist **und** der Namensfilter sie anzeigt. Gemerkt werden die abgehakten PDFs
und die Filterauswahl (``state.json``). Ein Klick auf das Filtersymbol oeffnet die Listen, ein Doppelklick loescht den
Filter."""
from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, Qt, QTimer
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QDialog, QHBoxLayout, QHeaderView, QLabel,
                               QTableWidget, QTableWidgetItem, QToolButton, QVBoxLayout)

from main_gui_kit.buttons import ButtonKind, action_button, equalize_widths
from main_gui_kit.theme import LIGHT

from ..core import name_filter
from . import appearance, last_paths
from .design import NOTE_QSS, SECTION_QSS
from .icons import filter_icon

COLUMN = "Aktiv"
INACTIVE_KEY = "files_inactive"          # config/state.json: abgehakte PDF-Namen
FILTER_KEY = "file_name_filter"          # config/state.json: {Position: [erlaubte Werte]}


class FileSelection:
    def __init__(self):
        self.inactive: set[str] = set()
        self.filter: dict[int, set] = {}
        self.load()

    def load(self) -> None:
        self.inactive = {str(n) for n in last_paths.get_value(INACTIVE_KEY, []) or []}
        stored = last_paths.get_value(FILTER_KEY, {}) or {}
        self.filter = {int(k): set(v) for k, v in stored.items() if v} if isinstance(stored, dict) else {}

    def save(self) -> None:
        last_paths.set_value(INACTIVE_KEY, sorted(self.inactive))
        last_paths.set_value(FILTER_KEY, {str(k): sorted(v) for k, v in self.filter.items()})

    def shown(self, name: str) -> bool:
        return name_filter.matches(name, self.filter)

    def active(self, result) -> bool:
        return result.name not in self.inactive and self.shown(result.name)

    def set_active(self, names, on: bool) -> bool:
        before = set(self.inactive)
        self.inactive = self.inactive - set(names) if on else self.inactive | set(names)
        if self.inactive != before:
            self.save()
        return self.inactive != before

    def set_filter(self, selection: dict) -> None:
        self.filter = {k: set(v) for k, v in selection.items() if v}
        self.save()


class NameList(QTableWidget):
    """Auswahltabelle eines Namensteils im Tabellenstandard: Akzentkopf, Gitter, wechselnde Zeilen, Haken je Wert."""

    def __init__(self, values: list[tuple[str, int]], allowed: set | None, parent=None):
        super().__init__(len(values), 2, parent)
        self.setHorizontalHeaderLabels(["Wert", "Anzahl"])
        header = self.horizontalHeader()
        header.setStyleSheet(appearance.plain_header_qss())
        header.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        rows = self.verticalHeader()
        rows.hide()
        rows.setSectionResizeMode(QHeaderView.Fixed)
        rows.setDefaultSectionSize(22)
        self.setAlternatingRowColors(True)
        self.setShowGrid(True)
        self.setWordWrap(False)
        self.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.setMinimumWidth(160)
        for row, (value, count) in enumerate(values):
            item = QTableWidgetItem(value)
            item.setData(Qt.UserRole, value)
            item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Checked if allowed is None or value in allowed else Qt.Unchecked)
            self.setItem(row, 0, item)
            number = QTableWidgetItem(str(count))
            number.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            number.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.setItem(row, 1, number)

    def item(self, row: int, column: int = 0):
        return super().item(row, column)

    def count(self) -> int:
        return self.rowCount()

    def set_all(self, state) -> None:
        for row in range(self.count()):
            self.item(row).setCheckState(state)

    def checked(self) -> set:
        return {self.item(r).data(Qt.UserRole) for r in range(self.count())
                if self.item(r).checkState() == Qt.Checked}

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if event.key() != Qt.Key_Space:
            return super().keyPressEvent(event)
        rows = sorted({i.row() for i in self.selectedIndexes()})   # Leertaste: alle markierten Zeilen umschalten
        if rows:
            state = Qt.Unchecked if self.item(rows[0]).checkState() == Qt.Checked else Qt.Checked
            for row in rows:
                self.item(row).setCheckState(state)


class NameFilterDialog(QDialog):
    """Je Namensteil mit mehreren Werten eine Auswahltabelle mit Haken."""

    def __init__(self, names: list[str], selection: dict[int, set], parent=None):
        super().__init__(parent)
        self.setWindowTitle("PDF-Namensfilter")
        self.cleared = False
        lay = QVBoxLayout(self)
        note = QLabel("Teile des PDF-Namens (getrennt an „-“ und „_“). Nur angehakte Werte werden angezeigt und geprüft.")
        note.setStyleSheet(NOTE_QSS)
        lay.addWidget(note)
        row = QHBoxLayout()
        row.setSpacing(8)
        self.lists: dict[int, NameList] = {}
        segments = name_filter.segments(names)
        for position, values in segments:
            column = QVBoxLayout()
            column.setSpacing(4)
            title = QLabel(f"Teil {position + 1}  ({len(values)})")
            title.setStyleSheet(SECTION_QSS)
            column.addWidget(title)
            box = NameList(values, selection.get(position))
            column.addWidget(box, 1)
            pair = []
            buttons = QHBoxLayout()
            for text, state in (("alle", Qt.Checked), ("keine", Qt.Unchecked)):
                button = action_button(text, ButtonKind.NEUTRAL)
                button.clicked.connect(lambda _c=False, b=box, s=state: b.set_all(s))
                button.setAutoDefault(False)
                buttons.addWidget(button)
                pair.append(button)
            equalize_widths(pair)
            buttons.addStretch(1)
            column.addLayout(buttons)
            row.addLayout(column)
            self.lists[position] = box
        if not segments:
            row.addWidget(QLabel("Die PDF-Namen unterscheiden sich in keinem Teil."))
        lay.addLayout(row, 1)
        bottom = QHBoxLayout()                        # Reihenfolge wie im GUI-Standard: Abbrechen · OK rechts
        reset = action_button("Filter löschen", ButtonKind.NEUTRAL)
        cancel = action_button("Abbrechen", ButtonKind.NEUTRAL)
        ok = action_button("OK", ButtonKind.PRIMARY)
        reset.setAutoDefault(False)
        cancel.setAutoDefault(False)
        ok.setDefault(True)
        reset.clicked.connect(self._clear)
        cancel.clicked.connect(self.reject)
        ok.clicked.connect(self.accept)
        equalize_widths([cancel, ok])
        bottom.addWidget(reset)
        bottom.addStretch(1)
        bottom.addWidget(cancel)
        bottom.addWidget(ok)
        lay.addLayout(bottom)
        self.resize(min(1300, 210 * max(2, len(segments))), 560)

    def _clear(self) -> None:
        self.cleared = True
        self.accept()

    def selection(self) -> dict[int, set]:
        """``{Position: Werte}`` - nur Listen, in denen etwas abgewaehlt ist."""
        if self.cleared:
            return {}
        out = {}
        for position, box in self.lists.items():
            checked = box.checked()
            if checked and len(checked) < box.count():
                out[position] = checked
        return out


class HeaderFilterButton(QToolButton):
    """Filtersymbol im Kopf einer Spalte: Klick = ``on_open``, Doppelklick = ``on_clear``."""

    def __init__(self, table, column: int, on_open, on_clear):
        header = table.horizontalHeader()
        super().__init__(header.viewport())
        self.table, self.column = table, column
        self._open, self._clear = on_open, on_clear
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(lambda: self._open())
        self.setCursor(Qt.PointingHandCursor)
        self.set_active(False)
        for signal in (header.sectionResized, header.sectionMoved, header.geometriesChanged,
                       table.horizontalScrollBar().valueChanged):
            signal.connect(lambda *_a: self.place())
        self._watch = _Placer(self, header)
        self.place()

    def set_active(self, on: bool) -> None:
        self.setIcon(filter_icon(appearance.accent() if on else QColor("white").name()))
        self.setToolTip("PDF-Namensfilter aktiv – Klick: ändern, Doppelklick: Filter löschen" if on
                        else "PDF-Namensfilter – Klick: Listen öffnen")
        style = f"background: white; border: 1px solid {LIGHT.err};" if on else "background: transparent; border: none;"
        self.setStyleSheet(f"QToolButton {{ {style} border-radius: 3px; padding: 1px; }}")
        self.setProperty("filtered", on)

    def place(self) -> None:
        header = self.table.horizontalHeader()
        if header.isSectionHidden(self.column) or self.column >= header.count():
            self.hide()
            return
        right = header.sectionViewportPosition(self.column) + header.sectionSize(self.column)
        self.setGeometry(max(0, right - 24), 4, 20, 20)
        self.show()
        self.raise_()

    def mousePressEvent(self, event) -> None:  # noqa: N802
        self._timer.start(QApplication.doubleClickInterval())      # erst warten, ob es ein Doppelklick wird
        event.accept()

    def mouseDoubleClickEvent(self, event) -> None:  # noqa: N802
        self._timer.stop()
        self._clear()
        event.accept()

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        event.accept()


class _Placer(QObject):
    def __init__(self, button: HeaderFilterButton, header):
        super().__init__(button)
        self.button = button
        header.installEventFilter(self)

    def eventFilter(self, obj, event):  # noqa: N802
        if event.type() in (QEvent.Resize, QEvent.Show):
            self.button.place()
        return False
