"""Review / Audit einzeln oder im Bulk (1.1.1): welche PDFs, welche Ablage (Projekt komplett / je WPO / je Ersteller)
mit Redline- und Multi-Tag-PDF, zusaetzlich Review-Excel. Die Auswahl und der Zielordner werden gemerkt
(``config/state.json``). Aussehen im GUI-Standard: Auswahltabelle mit Akzentkopf, Abschnitte, Abbrechen · Start."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QButtonGroup, QCheckBox, QDialog, QFrame, QHBoxLayout, QHeaderView,
                               QLabel, QLineEdit, QMessageBox, QRadioButton, QTableWidget, QTableWidgetItem,
                               QVBoxLayout)

from main_gui_kit.buttons import ButtonKind, action_button, equalize_widths

from .. import i18n, paths
from ..core import bulk_layout
from . import appearance, last_paths
from .design import NOTE_QSS, SECTION_QSS

STATE_KEY = "review_options"
ROW_TEXT = {bulk_layout.PROJECT: "Projekt komplett", bulk_layout.WPO: "je WPO", bulk_layout.AUTHOR: "je Ersteller"}
REDLINE_COL, MULTITAG_COL = 1, 2
ROW_HEIGHT = 22


@dataclass
class ReviewOptions:
    only_marked: bool = True
    redline_in: tuple = (bulk_layout.PROJECT,)     # Ablagen mit Redline-PDF
    multitag_in: tuple = ()                        # Ablagen mit Multi-Tag-PDF
    excel_each: bool = False
    excel_total: bool = True
    subfolder: bool = True
    folder: str = ""
    multi_only: bool = True          # Multi-Tag-PDF nur fuer PDFs mit Multi-Tags
    only_multi_all: bool = False     # alle Ausgaben nur fuer PDFs mit Multi-Tags
    autofill: bool = False           # „Autofill OK“ anwenden und speichern

    def stores(self, multitag: bool = True) -> tuple:
        """Ablagen mit mindestens einem Haken - dorthin geht die Review-Excel je PDF (sonst „Projekt“)."""
        chosen = set(self.redline_in) | set(self.multitag_in if multitag else ())
        return tuple(s for s in bulk_layout.STORES if s in chosen) or (bulk_layout.PROJECT,)

    @classmethod
    def from_saved(cls, saved: dict) -> "ReviewOptions":
        """Gemerkte Auswahl; bis 1.1.0 waren es ``redline``/``multitag`` (ja/nein) und eine Ablage ``sort_by``."""
        data = {k: v for k, v in saved.items() if k in cls.__dataclass_fields__}
        old = saved.get("sort_by") or bulk_layout.PROJECT
        if "redline_in" not in saved and "redline" in saved:
            data["redline_in"] = (old,) if saved["redline"] else ()
        if "multitag_in" not in saved and saved.get("multitag"):
            data["multitag_in"] = (old,)
        for key in ("redline_in", "multitag_in"):
            if key in data:
                data[key] = tuple(s for s in bulk_layout.STORES if s in (data[key] or ()))
        return cls(**data)


class ReviewDialog(QDialog):
    def __init__(self, marked: int, total: int, parent=None, linked: bool = False,
                 group_names: Callable[[str, bool], set] | None = None):
        """``group_names(Ablage, nur_markierte)``: Ordnernamen fuer WPO bzw. Ersteller (nur fuer die Vorschau)."""
        super().__init__(parent)
        self.setWindowTitle("Review / Audit")
        self.setMinimumWidth(620)
        self.marked, self.total, self.linked = marked, total, linked
        self._group_names, self._names = group_names, {}
        opts = ReviewOptions.from_saved(last_paths.get_value(STATE_KEY, {}) or {})
        root = QVBoxLayout(self)
        root.setSpacing(4)

        self._section(root, "1  PDFs")
        self.rb_marked = QRadioButton(f"Markierte PDFs ({marked})")
        self.rb_all = QRadioButton(f"Alle gescannten PDFs ({total})")
        group = QButtonGroup(self)
        group.addButton(self.rb_marked)
        group.addButton(self.rb_all)
        (self.rb_marked if opts.only_marked and marked else self.rb_all).setChecked(True)
        self.rb_marked.setEnabled(marked > 0)
        root.addWidget(self.rb_marked)
        root.addWidget(self.rb_all)
        self._note(root, "Mehrere PDFs in der Dateiliste mit Strg- oder Umschalt-Klick markieren.")
        self.cb_only_multi_all = QCheckBox("Alle Ausgaben nur für PDFs mit Multi-Tags")
        self.cb_only_multi_all.setEnabled(linked)
        self.cb_only_multi_all.setToolTip("Redline-PDF, Multi-Tag-PDF und Review-Excel (auch gesamt) nur für Zeichnungen "
                                          "mit mindestens einem Multi-Tag." if linked
                                          else "Braucht eine Importliste mit Datenlink 2.")
        self.cb_only_multi_all.setChecked(bool(opts.only_multi_all) and linked)
        root.addWidget(self.cb_only_multi_all)

        self._section(root, "2  Ablage und Inhalt")
        self.matrix = self._matrix(opts)
        root.addWidget(self.matrix)
        self._note(root, "Jede Zeile ist ein eigener Ordner mit den Unterordnern „Redline“ und „MultiTag“. "
                         "Mehrere Zeilen sind möglich.")
        if not linked:
            self._note(root, "Multi-Tag-PDF braucht eine Importliste mit Datenlink 2.")
        self.cb_multi_only = QCheckBox("Multi-Tag-PDF nur für PDFs mit Multi-Tags (sonst alle)")
        self.cb_multi_only.setChecked(bool(opts.multi_only))
        root.addWidget(self.cb_multi_only)

        self._section(root, "3  Zusätzlich")
        self.cb_excel_each = QCheckBox("Review-Excel je PDF (Pos.-Nr., Review-Kommentar, Prüfstatus, Bemerkung)")
        self.cb_excel_total = QCheckBox("Review-Excel gesamt über alle gewählten PDFs")
        self.cb_autofill = QCheckBox("„Autofill OK“ anwenden und speichern (ändert die Reviews)")
        for cb, value in ((self.cb_excel_each, opts.excel_each), (self.cb_excel_total, opts.excel_total),
                          (self.cb_autofill, opts.autofill)):
            cb.setChecked(bool(value))
            root.addWidget(cb)

        self._section(root, "4  Zielordner")
        row = QHBoxLayout()
        self.folder = QLineEdit(opts.folder if opts.folder and Path(opts.folder).is_dir() else str(paths.exports_dir()))
        pick = action_button("…", ButtonKind.NEUTRAL)
        pick.setAutoDefault(False)
        pick.clicked.connect(self._pick)
        row.addWidget(self.folder, 1)
        row.addWidget(pick)
        root.addLayout(row)
        self.cb_subfolder = QCheckBox("Eigenen Unterordner „Review_<Zeitstempel>“ anlegen")
        self.cb_subfolder.setChecked(bool(opts.subfolder))
        root.addWidget(self.cb_subfolder)
        self.preview = QLabel()
        self.preview.setTextFormat(Qt.PlainText)
        self.preview.setStyleSheet(NOTE_QSS)
        root.addWidget(self.preview)
        root.addStretch(1)

        bottom = QHBoxLayout()                        # Reihenfolge wie im GUI-Standard: Abbrechen · Hauptaktion rechts
        cancel = action_button("Abbrechen", ButtonKind.NEUTRAL)
        self.start = action_button("Review starten", ButtonKind.PRIMARY)
        cancel.setAutoDefault(False)
        self.start.setDefault(True)
        cancel.clicked.connect(self.reject)
        self.start.clicked.connect(self._accept)
        equalize_widths([cancel, self.start])
        bottom.addStretch(1)
        bottom.addWidget(cancel)
        bottom.addWidget(self.start)
        root.addLayout(bottom)

        self.matrix.itemChanged.connect(lambda _item: self._update())
        for widget in (self.rb_marked, self.cb_only_multi_all, self.cb_multi_only, self.cb_excel_each,
                       self.cb_excel_total):
            widget.toggled.connect(lambda _on: self._update())
        self._update()

    def _section(self, layout: QVBoxLayout, text: str) -> None:
        label = QLabel(text)
        label.setStyleSheet(SECTION_QSS)
        if layout.count():
            layout.addSpacing(8)
        layout.addWidget(label)

    def _note(self, layout: QVBoxLayout, text: str) -> None:
        label = QLabel(text)
        label.setWordWrap(True)
        label.setStyleSheet(NOTE_QSS)
        layout.addWidget(label)

    def _matrix(self, opts: ReviewOptions) -> QTableWidget:
        """Zeilen = Ablage, Spalten = Ausgabe je PDF; Haken in den Zellen."""
        table = QTableWidget(len(bulk_layout.STORES), 3)
        table.setObjectName("BulkMatrix")     # Haken wie bei den Checkboxen: controls.indicator_qss
        table.setHorizontalHeaderLabels(["Ablage", "Redline-PDF", "Multi-Tag-PDF"])
        header = table.horizontalHeader()
        header.setStyleSheet(appearance.plain_header_qss())
        header.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        for column in (REDLINE_COL, MULTITAG_COL):
            header.setSectionResizeMode(column, QHeaderView.Fixed)
            table.setColumnWidth(column, 130)
        rows = table.verticalHeader()
        rows.hide()
        rows.setSectionResizeMode(QHeaderView.Fixed)
        rows.setDefaultSectionSize(ROW_HEIGHT)
        table.setAlternatingRowColors(True)
        table.setShowGrid(True)
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.setSelectionMode(QAbstractItemView.NoSelection)
        table.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        table.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        for row, store in enumerate(bulk_layout.STORES):
            name = QTableWidgetItem(i18n.tr(ROW_TEXT[store]))
            name.setFlags(Qt.ItemIsEnabled)
            table.setItem(row, 0, name)
            for column, chosen, usable in ((REDLINE_COL, opts.redline_in, True),
                                           (MULTITAG_COL, opts.multitag_in, self.linked)):
                item = QTableWidgetItem()
                item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsUserCheckable if usable else Qt.ItemIsUserCheckable)
                item.setCheckState(Qt.Checked if usable and store in chosen else Qt.Unchecked)
                table.setItem(row, column, item)
        table.setFixedHeight(header.sizeHint().height() + (ROW_HEIGHT + 1) * len(bulk_layout.STORES) + 2 * table.frameWidth() + 2)
        return table

    def set_checked(self, store: str, column: int, on: bool = True) -> None:
        self.matrix.item(bulk_layout.STORES.index(store), column).setCheckState(Qt.Checked if on else Qt.Unchecked)

    def _checked(self, column: int) -> tuple:
        if column == MULTITAG_COL and not self.linked:      # gesperrte Spalte zaehlt nie
            return ()
        return tuple(s for row, s in enumerate(bulk_layout.STORES)
                     if self.matrix.item(row, column).checkState() == Qt.Checked)

    def _update(self) -> None:
        """Unterpunkt der Multi-Tag-PDF, Startknopf und Vorschau an die Auswahl anpassen."""
        o = self.options()
        self.cb_multi_only.setEnabled(bool(o.multitag_in) and not o.only_multi_all)
        self.start.setEnabled(bool(o.redline_in or o.multitag_in or o.excel_each or o.excel_total))
        self.preview.setText("\n".join(self._preview_lines(o)))

    def _preview_lines(self, o: ReviewOptions) -> list[str]:
        count = self.marked if o.only_marked else self.total
        some_only = o.only_multi_all                     # wie viele PDFs Multi-Tags haben, zeigt erst der Lauf
        lines = []
        for store in bulk_layout.STORES:
            outputs = [(text, some) for text, chosen, some in (
                ("Redline-PDF", o.redline_in, some_only),
                ("Multi-Tag-PDF", o.multitag_in, some_only or o.multi_only)) if store in chosen]
            if o.excel_each and store in o.stores():
                outputs.append(("Review-Excel", some_only))
            if not outputs:
                continue
            parts = [i18n.tr(f"{text}: bis zu {count}") if some else f"{i18n.tr(text)}: {count}"
                     for text, some in outputs]
            if store != bulk_layout.PROJECT and self._group_names is not None:
                key = (store, o.only_marked)
                if key not in self._names:
                    self._names[key] = self._group_names(*key)
                parts.insert(0, i18n.tr(f"{len(self._names[key])} Ordner"))
            lines.append(f"{store}\\  " + " · ".join(parts))
        if o.excel_total:
            lines.append(i18n.tr("Review-Excel gesamt: 1 Datei"))
        return lines or [i18n.tr("Nichts ausgewählt.")]

    def _pick(self) -> None:
        folder = last_paths.open_dir(self, "Zielordner wählen", self.folder.text(), last_paths.EXPORT)
        if folder:
            self.folder.setText(str(Path(folder).resolve()))

    def options(self) -> ReviewOptions:
        return ReviewOptions(only_marked=self.rb_marked.isChecked(), redline_in=self._checked(REDLINE_COL),
                             multitag_in=self._checked(MULTITAG_COL), excel_each=self.cb_excel_each.isChecked(),
                             excel_total=self.cb_excel_total.isChecked(), subfolder=self.cb_subfolder.isChecked(),
                             folder=self.folder.text().strip(), multi_only=self.cb_multi_only.isChecked(),
                             only_multi_all=self.cb_only_multi_all.isChecked(), autofill=self.cb_autofill.isChecked())

    def _accept(self) -> None:
        o = self.options()
        if not (o.redline_in or o.multitag_in or o.excel_each or o.excel_total):
            return
        if not o.folder:
            self.folder.setFocus()
            return
        if o.autofill and QMessageBox.question(
                self, "Review / Audit", "„Autofill OK“ wird für alle gewählten PDFs angewendet und gespeichert "
                "(Review OK, WPO = Checked, User, Datum).\n\nFortfahren?") != QMessageBox.Yes:
            return
        last_paths.set_value(STATE_KEY, o.__dict__)
        self.accept()
