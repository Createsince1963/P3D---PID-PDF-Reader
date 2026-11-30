"""Hauptfenster im Aufbau von P3D XCHANGE: Kopfband, Menueband (Ribbon) mit Gruppen, Blaetter als schliessbare Reiter,
je Blatt ein Blattkopf (Titel, Untertitel, Band mit Beschriftung/Wert, Akzentlinie) und ein Fortschrittsdialog beim Scan.

Blatt "PID-Tags": oben Dateien (eine Zeile je PDF), links unten Tags der gewaehlten PDF, rechts Seitenvorschau.
Blatt "Alle Tags": Tags aller gescannten PDFs. Jede Tabelle: Kit-Standard (Spaltenfilter, Sortierung, Zoom, gemerkte
Ansicht), dunkelblauer Tabellenkopf wie in XCHANGE, TableAdminBar fuer benannte Ansichten, Excel-Symbol in der Ecke."""
from __future__ import annotations

import html

import os
import tempfile
from contextlib import nullcontext
from pathlib import Path

import pymupdf
from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QModelIndex, QPoint, Qt, QThread, QTimer
from PySide6.QtGui import QBrush, QColor, QFont, QKeySequence, QShortcut
from PySide6.QtWidgets import (QSizePolicy, QStyle,QAbstractItemView, QApplication, QComboBox, QHBoxLayout, QLabel, QLineEdit, QMainWindow, QMenu,
                               QMessageBox, QSplitter, QStatusBar, QStyledItemDelegate, QTabBar, QTableView,
                               QTabWidget, QToolButton, QVBoxLayout, QWidget)

from main_gui_kit.branding import HeaderBanner
from main_gui_kit.buttons import ButtonKind, action_button
from main_gui_kit.tables import (MultiColumnFilterProxy, TableAdminBar, TableDataModel, apply_table_layout,
                                 bind_layout_persistence, configure_table_view, table_zoom_slider)
from main_gui_kit.theme import LIGHT, ThemeManager

from .. import i18n, paths
from ..admin import config as admin_config
from ..constants import APP_NAME
from ..core import list_check
from ..core import bulk_layout, data_link, export, name_filter, multitag, project_settings, project_store, redline, review, review_table, stamp, type_filter, view_pdf
from ..core.extract import PdfResult
from ..core import tables
from ..core.tables import (CHECK_COL, FILE_COLS, FIRST_FIELD, SCAN_COL, SCAN_COLS, TAG_COLS,
                           file_row, is_na_row, na_tag_row, scan_values)
from ..core import tag_edit
from ..core.project_defs import CHECK_HEADERS, ProjectDB, is_fault_status
from ..core.review_store import (CHANGE_VALUES, EDIT_FIELDS, FIELDS, REVIEW_DISMISSED, REVIEW_FAULTY, REVIEW_NOK, REVIEW_VALUES, ReviewStore, marked_tags, open_tags, shown_review, status_hits,
                                 visible_tags)
from main_gui_kit.tables import AlignmentDelegate

from . import admin_ui
from . import appearance, icons, last_paths, table_views, tag_edit_ui
from .fast_proxy import FastSortProxy
from .design import DISABLED, NOTE_QSS
from .paths_dialog import PathsDialog, open_excel_file, open_in_explorer
from . import msgbox, project_dialog, table_profiles, web_control
from .controls import indicator_qss
from .data_link_ui import LinkController
from .file_selection import COLUMN as ACTIVE_COLUMN, FileSelection, HeaderFilterButton, NameFilterDialog
from .icons import excel_icon
from .multi_viewer import MultiReviewViewer
from .sheet import label_value_html
from .progress import ProgressDialog, progress_task
from .review_dialog import ReviewDialog
from .type_dialog import TypeDialog
from .ribbon import Ribbon
from .ribbon_compact import RibbonCompact
from .ribbon_fold import RibbonFold
from .ribbon_heads import apply_group_heads
from .sheet import SheetHeader, configure_subtabs, mark_active_filters, table_header_qss
from .table_export import SKIP_ROLE, apply_style, ask_open, export_table_view, install_excel_corner, preview_table_view
from .table_menu import install_table_menus
from .toolstrip import ToolStrip
from .view_export import panel_of
from .viewer_panel import ViewerPanel
from .worker import ScanWorker

PIPES_KEY = "read_pipe_lines"       # config/state.json
LAYER_TIP = ("Redline-PDF: Rahmen, Pos.-Nr. und Kommentare auf eine eigene PDF-Ebene „Review_TT.MM.JJJJ“ (Datum der "
             "Erstellung) legen – in Acrobat, PDF-XChange oder Bluebeam unter „Ebenen“ ein- und ausblendbar. "
             "Gilt auch für Bulk, Web-Server und Offline-Bericht.")
PIPES_TIP = ("Rohrleitungsnummern (z. B. TFHR_SS01_001_1\") als Typ „Rohrleitung“ in die Tag-Liste übernehmen – "
             "waagerecht und senkrecht beschriftet. Umschalten liest die PDFs neu ein.")

SCAN_KEY = "tags_scan_fields"       # config/state.json
FOLD_KEY = "ribbon_folded"          # config/state.json: eingeklappte Menueband-Gruppen (neu seit 1.0.76)
FOLD_DEFAULT = ["Hilfe"]     # Nutzervorgabe 2026-11-28
SCAN_TIP = ("Aus PDF-Scan übernehmen: Ersteller, Checked, Rev, Rev-Datum und Rev-Text aus dem Schriftfeld der PDF als "
            "Spalten hinten an die Tag-Tabelle anfügen (bleibt eingeschaltet).")
AUTOFILL_TIP = ("Autofill OK: bei allen Tags mit Review „OK“ (oder leerem Review und Projekt-Prüfung „OK“) Review = OK, "
                "User und Datum (heute, ohne Uhrzeit) setzen; leeres WPO bekommt den Checked-Wert aus dem Schriftfeld. "
                "Eingeschaltet (Standard) werden beim Laden einer PDF die noch leeren Reviews automatisch ausgefüllt. "
                "Danach Speichern.")
AUTOFILL_KEY = "pdf_autofill_ok"    # config/state.json: Autofill OK beim Laden einer PDF (1.0.95, Standard an)
ALL_TAG_COLS = ["PDF", "Zeichnungsnr.", "Typ", "Tag", "Anzahl", *CHECK_HEADERS]
ALL_CHECK_COL = ALL_TAG_COLS.index(CHECK_HEADERS[0])
VIEWER_SPLIT = (500, 500)           # Standardteilung Tag-Tabelle : Viewer im Hauptfenster (50 %, 1.0.76)
HSPLIT_KEY = "split_tags_viewer"    # config/state.json: Anteil der Tag-Tabelle, vom Nutzer gezogen
VSPLIT_KEY = "split_files_tags"     # config/state.json: Anteil der Dateiliste, vom Nutzer gezogen
DATA_LINK_TIP = ("Datenlink: Excel-Liste (z. B. Instrumenten-Gesamtliste) importieren, im Kachel-Editor prüfen und "
                 "bearbeiten, Datenlink 1 (Zeichnung) und 2 (Tag) setzen. In den Tabellen per Rechtsklick auf den "
                 "Spaltenkopf das Datenlink-Feld wählen (Kopf dunkelgrün) – dann erscheinen die Listenspalten.")
JOIN_TIP = ("Abgleich der Tag-Tabelle mit der Importliste (Datenlink 2, mit Datenlink 1 je Zeichnung):\n"
            "• PDF-Tags → Importliste: alle Tags der PDF mit den passenden Listenwerten\n"
            "• Importliste → PDF-Tags: alle Zeilen der Liste zu dieser Zeichnung, getroffene mit ihrem PDF-Tag\n"
            "• Tags beider Listen: alles zusammen\n"
            "Fehlende Werte stehen als „n.a.“ da.")
LINK_COLS_TIP = ("Importspalten ein/aus: Spalten der verlinkten Importliste (Datenlink 2) in der Tag-Tabelle zeigen "
                 "oder ausblenden. Beide Ansichten haben ein eigenes gemerktes Layout – Ausblenden ändert das Layout "
                 "der Review-Spalten nicht.")
LINK_MENU_TIP = ("Importliste: Link der Tag-Tabelle aufheben, Liste neu einlesen, Importtabelle bearbeiten oder "
                 "entfernen.")
TWO_TAG_TIP = ("2TAG: Plant 3D hängt bei doppelt angelegten Tags in der Datenbank ein „?“ an (PDF PI-100, Liste "
               "PI-100?). Eingeschaltet zählt das „?“ beim Datenlink 2 nicht; die Tag-Zelle wird hellgelb mit dem "
               "Hinweis „Multi Tag Eintrag in Projekt“ (zählt unter „Nur Abweichungen“).")
REVIEW_TABLE_KEY = "pdf_review_table"      # config/state.json: Reviewtabelle an PDF-Kopien anhaengen (1.0.55)
OPEN_SOURCE, OPEN_IMPORT = "", ""       # Marken in der Infozeile fuer Ordner- und Excel-Symbol
NOTE_POS_KEY = "multitag_positions"        # config/state.json: {PDF-Name: {Eintrag: [x, y]}}
FILES_FOLD_KEY = "files_collapsed"   # config/state.json: Dateiliste eingeklappt (1.0.43)
PROJECT_MODE_KEY, PROJECT_DB_KEY = "project_mode", "project_db"     # config/state.json
PROJECT_TIP = ("Projektmodus: Tags werden gegen die Projektdefinitionen geprüft (Codelisten und Tag-Strukturen wie in "
               "P3D Tag Compliance). Aus = Standardmodus ohne Projektdefinitionen.")


class DuplicateModel(TableDataModel):
    """Kit-Tabellenmodell; Zeilen mit Anzahl > 1 (doppelte Tags) bekommen einen gelben Hintergrund."""

    def __init__(self, headers, rows, count_col: int | None, parent=None):
        super().__init__(headers, rows, parent)
        self.count_col = count_col
        self._brush = QBrush(QColor(appearance.DEFAULT_DIRTY))

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        """Spaltenkoepfe in der Oberflaechensprache (intern bleiben die deutschen Namen)."""
        value = super().headerData(section, orientation, role)
        if orientation == Qt.Horizontal and role in (Qt.DisplayRole, Qt.ToolTipRole) and isinstance(value, str):
            return i18n.tr(value)
        return value

    def data(self, index, role=Qt.DisplayRole):
        if role == Qt.BackgroundRole and self.count_col is not None and index.isValid():
            try:
                if int(self.rows[index.row()][self.count_col]) > 1:
                    return self._brush
            except (TypeError, ValueError):
                pass
            return None
        if role == Qt.ToolTipRole and self.count_col is not None and index.isValid():
            value = self.rows[index.row()][self.count_col]
            if isinstance(value, int) and value > 1:
                return f"Doppelter Tag: {value}× in der PDF"
        return super().data(index, role)


class FileModel(DuplicateModel):
    """Dateiliste mit Haken-Spalte „Aktiv“ (1.0.71). ``toggle(row, on)`` meldet die Aenderung."""

    def __init__(self, headers, rows, count_col, parent=None, *, toggle=None):
        super().__init__(headers, rows, count_col, parent)
        self.toggle = toggle
        self.loaded_row = -1                             # Zeile der geladenen PDF (fett)
        self.active_col = headers.index(ACTIVE_COLUMN) if ACTIVE_COLUMN in headers else -1

    def flags(self, index):
        flags = super().flags(index)
        return flags | Qt.ItemIsUserCheckable if index.isValid() and index.column() == self.active_col else flags

    def data(self, index, role=Qt.DisplayRole):
        if index.isValid() and role == Qt.FontRole and index.row() == self.loaded_row:
            font = QFont()
            font.setBold(True)
            return font
        if index.isValid() and index.column() == self.active_col and role == Qt.CheckStateRole:
            return Qt.Checked if self.rows[index.row()][self.active_col] == "ja" else Qt.Unchecked
        return super().data(index, role)

    def setData(self, index, value, role=Qt.EditRole):  # noqa: N802
        if role != Qt.CheckStateRole or index.column() != self.active_col:
            return False
        on = Qt.CheckState(value) == Qt.Checked
        self.rows[index.row()][self.active_col] = "ja" if on else "nein"
        self.dataChanged.emit(index, index)
        if self.toggle is not None:
            self.toggle(index.row(), on)
        return True


class ReviewModel(DuplicateModel):
    """Tag-Tabelle mit Review-Spalten. Im Bearbeiten-Modus sind die Spalten ``EDIT_FIELDS`` editierbar; jede Aenderung
    geht in den ``ReviewStore`` der PDF, der Datum und User (letzte zwei Spalten) automatisch setzt."""

    def __init__(self, headers, rows, count_col, parent=None, *, store=None, edit_mode=False, first_field=4,
                 multi_note=None, shown=None):
        super().__init__(headers, rows, count_col, parent)
        self.shown = shown or (lambda values, tag_type, tag: values)   # AUDIT-Doppelwert: kein „OK“
        self.multi_note = multi_note or (lambda row: "")       # 2TAG-Hinweis je Zeile
        self.store, self.edit_mode, self.first_field = store, edit_mode, first_field
        self._edit_cols = {first_field + i for i in range(len(EDIT_FIELDS))}
        self._edit_brush = QBrush(QColor(appearance.selection_color()))
        self._removed_brush = QBrush(QColor(DISABLED))
        self._fault_brush = QBrush(QColor(appearance.DEFAULT_DIRTY))
        self._multi_brush = QBrush(QColor(LIGHT.err))

    def flags(self, index):
        flags = super().flags(index)
        if self.edit_mode and self.can_set(index.row(), index.column()):
            flags |= Qt.ItemIsEditable
        return flags

    def can_set(self, row: int, column: int) -> bool:
        """Review-Spalte einer echten PDF-Zeile (keine Importzeile „n.a.“, kein aus dem Review genommener Tag)."""
        if self.store is None or column not in self._edit_cols or not 0 <= row < len(self.rows):
            return False
        r = self.rows[row]
        return not is_na_row(r) and not self.store.is_removed(r[0], r[1])

    def is_rule_fault(self, row: int) -> bool:
        """Projekt-Pruefung der Zeile meldet einen Befund (Regelfehler, Code fehlt/unvollstaendig, mehrfach)."""
        r = self.rows[row]
        return not is_na_row(r) and len(r) > CHECK_COL and is_fault_status(str(r[CHECK_COL]))

    def is_removed(self, row: int) -> bool:
        r = self.rows[row]
        return self.store is not None and not is_na_row(r) and self.store.is_removed(r[0], r[1])

    def set_cell(self, row: int, column: int, value) -> bool:
        """Review-Wert setzen ohne Bearbeiten-Modus (Rechtsklick: Einfuegen, Wert uebernehmen, leeren; 1.0.43)."""
        if not self.can_set(row, column):
            return False
        r = self.rows[row]
        values = self.shown(self.store.set(r[0], r[1], EDIT_FIELDS[column - self.first_field],
                                           self._stored(value)), r[0], r[1])
        r[self.first_field:self.first_field + len(FIELDS)] = values
        self.dataChanged.emit(self.index(row, 0), self.index(row, self.columnCount() - 1))
        return True

    def is_dismissed(self, row: int) -> bool:
        """Review „Nicht relevant“: Zeile ohne gelbe bzw. rote Markierung."""
        r = self.rows[row]
        return not is_na_row(r) and len(r) > self.first_field and r[self.first_field] == REVIEW_DISMISSED

    @staticmethod
    def _stored(value) -> str:
        """Eingefuegte Anzeige „NOK“ -> gespeicherter Wert."""
        text = str(value or "").strip()
        return REVIEW_FAULTY[0] if text.upper() == REVIEW_NOK else text

    def data(self, index, role=Qt.DisplayRole):
        if role == SKIP_ROLE:
            return index.isValid() and self.is_dismissed(index.row())
        if role == Qt.EditRole and index.isValid():
            return self.rows[index.row()][index.column()]
        if (index.isValid() and index.column() == self.first_field
                and self.rows[index.row()][index.column()] == REVIEW_FAULTY[0]):
            if role == Qt.DisplayRole:                   # kein Review-Text, nur „NOK“ rot und fett (1.1.0)
                return REVIEW_NOK
            if role == Qt.ForegroundRole and not self.is_removed(index.row()):
                return self._multi_brush
            if role == Qt.FontRole:
                font = QFont()
                font.setBold(True)
                return font
        if (role in (Qt.BackgroundRole, Qt.ForegroundRole) and index.isValid() and self.is_dismissed(index.row())
                and not self.is_removed(index.row())):
            editable = self.edit_mode and index.column() in self._edit_cols
            return self._edit_brush if editable and role == Qt.BackgroundRole else None
        if (role == Qt.DisplayRole and index.isValid() and index.column() == 1 and tag_edit.RULE.active
                and not is_na_row(self.rows[index.row()])):
            return tag_edit.apply(str(self.rows[index.row()][1]))      # Ansicht: Original bleibt in den Zeilen
        if role == Qt.ForegroundRole and index.isValid() and self.is_removed(index.row()):
            return self._removed_brush                   # aus dem Review genommen (nur mit „Gelöschte zeigen“)
        if (role == Qt.BackgroundRole and index.isValid() and index.column() == 1 and self.is_rule_fault(index.row())
                and not self.is_removed(index.row())):
            return self._fault_brush                     # Regelverstoss (Projekt-Pruefung): Tag-Wert hellgelb
        if (role in (Qt.BackgroundRole, Qt.ToolTipRole) and index.isValid() and index.column() == 1
                and not self.is_removed(index.row())):
            note = self.multi_note(self.rows[index.row()])
            if note:                                     # 2TAG: Tag mehrfach im Projekt, Tag-Zelle hellgelb
                if role == Qt.BackgroundRole:
                    return self._fault_brush
                return note + "\nDoppelklick: alle PDFs mit diesem Tag (Multi-Review-Viewer)"
        if (role == Qt.ForegroundRole and index.isValid() and index.column() == 1
                and not self.is_removed(index.row())
                and (self._is_duplicate(index.row()) or self.multi_note(self.rows[index.row()]))):
            return self._multi_brush                     # doppelter bzw. Multi-Tag: Schrift rot (1.0.77)
        if role == Qt.ToolTipRole and index.isValid() and self.is_removed(index.row()):
            return "Aus dem Review genommen – Rechtsklick › Zeile wiederherstellen"
        if (role == Qt.BackgroundRole and self.edit_mode and index.isValid() and index.column() in self._edit_cols
                and not self._is_duplicate(index.row())):
            return self._edit_brush                      # editierbare Zellen im Bearbeiten-Modus hervorheben
        return super().data(index, role)

    def _is_duplicate(self, row: int) -> bool:
        try:
            return int(self.rows[row][self.count_col]) > 1
        except (TypeError, ValueError):
            return False

    def setData(self, index, value, role=Qt.EditRole):
        if role != Qt.EditRole or not (self.flags(index) & Qt.ItemIsEditable):
            return False
        row = self.rows[index.row()]
        field = EDIT_FIELDS[index.column() - self.first_field]
        values = self.shown(self.store.set(row[0], row[1], field, self._stored(value)), row[0], row[1])
        row[self.first_field:self.first_field + len(FIELDS)] = values
        self.dataChanged.emit(self.index(index.row(), 0), self.index(index.row(), self.columnCount() - 1))
        return True


class TranslatedStatusBar(QStatusBar):
    """Meldungen in der Oberflaechensprache."""

    def showMessage(self, message: str, timeout: int = 0) -> None:  # noqa: N802
        super().showMessage(i18n.tr(message), timeout)


# Spalten mit festen Werten / automatischen Hinweisen: nur die Anzeige wird uebersetzt, die Daten bleiben deutsch
CELL_COLUMNS = {"Aktiv", "Typ", "Review", "Änderung", "Kommentar", "Projekt-Prüfung", "Projekt-Hinweis",
                "Prüfergebnis", "Prüfstatus"}


class CellDelegate(AlignmentDelegate):
    def initStyleOption(self, option, index):  # noqa: N802
        super().initStyleOption(option, index)
        if not option.text or i18n.language() == i18n.SOURCE:
            return
        header = index.model().headerData(index.column(), Qt.Horizontal, Qt.DisplayRole)
        if i18n.tr(str(header), i18n.SOURCE) in CELL_COLUMNS:
            option.text = "; ".join(i18n.tr(part) for part in option.text.split("; "))


class ChoiceDelegate(CellDelegate):
    """Auswahlliste als Editor (Review: feste Werte; Aenderung: Vorschlaege, frei ergaenzbar)."""

    def __init__(self, values: list[str], editable: bool, parent=None):
        super().__init__(parent)
        self.values, self.editable = values, editable

    def createEditor(self, parent, option, index):
        box = QComboBox(parent)
        box.setEditable(self.editable)
        for value in self.values:                       # angezeigt uebersetzt, gespeichert deutsch
            box.addItem(i18n.tr(value), value)
        return box

    def setEditorData(self, editor, index):
        value = str(index.data(Qt.EditRole) or "")
        if editor.findData(value) < 0 and value:
            editor.addItem(i18n.tr(value), value)
        editor.setCurrentIndex(editor.findData(value))

    def setModelData(self, editor, model, index):
        text, i = editor.currentText(), editor.currentIndex()
        chosen = i >= 0 and editor.itemText(i) == text            # sonst frei eingetippt
        model.setData(index, editor.itemData(i) if chosen else text, Qt.EditRole)


def add_subtab_off_menu(table: QTableView) -> None:
    """Rechtsklick auf die Subtab-Leiste: "Subtabs aus" (zusaetzlich zum Eintrag im Spaltenkopf-Menue des Kits)."""
    bar = getattr(table, "_shared_subtab_bar", None)
    if bar is None:
        return

    def menu(widget, pos):
        m = QMenu(widget)
        off = m.addAction("Subtabs aus (zurück zur Gesamttabelle)")
        off.setEnabled(bool(bar.is_active))
        if m.exec(widget.mapToGlobal(pos)) is off:
            bar.deactivate()

    for widget in (bar, bar.tabbar, bar.all_button):
        widget.setContextMenuPolicy(Qt.CustomContextMenu)
        widget.customContextMenuRequested.connect(lambda pos, w=widget: menu(w, pos))
        widget.setToolTip("Rechtsklick: Subtabs aus")


class DataTable(QWidget):
    """Tabelle nach Kit-Standard mit Blattfilter, Tabellenverwaltung (Ansichten) und Zoom."""

    def __init__(self, key: str, title: str, headers: list[str], parent=None, count_col: int | None = None,
                 model_factory=None):
        super().__init__(parent)
        self.key, self.title, self.headers, self.count_col = key, title, headers, count_col
        self.model_factory = model_factory or (lambda h, rows, c, p: DuplicateModel(h, rows, c, p))
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)
        top = QHBoxLayout()
        caption = QLabel(title)
        caption.setStyleSheet("font-weight: 600;")
        top.addWidget(caption)
        self.filter = QLineEdit()
        self.filter.setPlaceholderText("In dieser Tabelle filtern …")
        self.filter.setClearButtonEnabled(True)
        top.addWidget(self.filter, 1)
        self.count = QLabel()
        self.count.setStyleSheet(NOTE_QSS)
        top.addWidget(self.count)
        lay.addLayout(top)
        self.proxy = FastSortProxy(self)                     # Sortierschluessel je Spalte zwischengespeichert
        self.proxy.setSourceModel(self.model_factory(headers, [], count_col, self))
        self.table = QTableView()
        self.table.layout_key = key
        self.table.setModel(self.proxy)
        configure_table_view(self.table)
        self.table.setItemDelegate(CellDelegate(self.table))
        # Zellen markieren wie in Excel (Maus ziehen, Strg/Umschalt); ganze Zeilen ueber die Zeilennummer
        self.table.setSelectionBehavior(QAbstractItemView.SelectItems)
        self.table.horizontalHeader().setStyleSheet(table_header_qss())
        mark_active_filters(self.table.horizontalHeader())
        configure_subtabs(self.table)
        add_subtab_off_menu(self.table)
        excel = install_excel_corner(self.table, title)
        # Rechtsklick wie P3D XCHANGE: Zellenmenue (Kopieren, Filtern, Spalten …) und Excel-Symbol > Spalten …
        install_table_menus(self.table, excel, on_clear_all=self.clear_filters, on_filter=self._count,
                            on_export=lambda: export_table_view(self.table, title))
        lay.addWidget(self.table, 1)
        bottom = QHBoxLayout()
        self.admin = TableAdminBar(self.table, table_views.store(), "named|" + key)
        bottom.addWidget(self.admin, 1)
        bottom.addWidget(table_zoom_slider(self.table))
        lay.addLayout(bottom)
        self.filter.textChanged.connect(self._filter)
        self._count()

    def set_rows(self, rows: list[list]) -> None:
        self.proxy.setSourceModel(self.model_factory(self.headers, rows, self.count_col, self))
        header = self.table.horizontalHeader()
        if hasattr(header, "bind_model"):
            header.bind_model()
            mark_active_filters(header)
        self.proxy.set_global_filter(self.filter.text())
        self._count()

    def clear_filters(self) -> None:
        """Blattfilter, Spaltenfilter (Text) und Wertauswahl der Spalten zuruecksetzen."""
        self.filter.clear()
        for editor in getattr(self.table.horizontalHeader(), "editors", []) or []:
            editor.clear()
        self.proxy.column_filters.clear()
        self.proxy.value_filters.clear()
        self.proxy.set_global_filter("")
        self._count()

    def _filter(self, text: str) -> None:
        self.proxy.set_global_filter(text)
        self._count()

    def _count(self) -> None:
        total = self.proxy.sourceModel().rowCount() if self.proxy.sourceModel() else 0
        self.count.setText(i18n.tr(f"{self.proxy.rowCount()} / {total} Zeilen"))

    def source_row(self, index: QModelIndex) -> int:
        return self.proxy.mapToSource(index).row() if index.isValid() else -1

    def rows(self) -> list[list]:
        model = self.proxy.sourceModel()
        return [list(r) for r in model.rows] if model else []


class Sheet(QWidget):
    """Blatt mit Blattkopf wie in XCHANGE."""

    def __init__(self, title: str, subtitle: str, closable: bool):
        super().__init__()
        self.title, self.subtitle = title, subtitle
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        self.header = SheetHeader(closable=closable)
        lay.addWidget(self.header)
        self.body = QWidget()
        self.body_layout = QVBoxLayout(self.body)
        self.body_layout.setContentsMargins(10, 8, 10, 6)
        lay.addWidget(self.body, 1)
        self.set_band("")

    def set_band(self, band: str) -> None:
        """Blattkopf einzeilig (1.0.56): hinter dem Titel Untertitel und Projektzeile in derselben Zeile."""
        title, subtitle = html.escape(i18n.tr(self.title)), html.escape(i18n.tr(self.subtitle))
        gap = "&nbsp;" * 6
        line = f'{title}{gap}<span style="color:{LIGHT.txt_muted}; font-size:8pt; font-weight:400;">{subtitle}</span>'
        if band:
            line += f'{gap}<span style="font-weight:400;">{label_value_html(band)}</span>'
        for i in range(self.header.text_box.count()):          # alte Zeile sofort ausblenden (sonst kurz doppelt)
            self.header.text_box.itemAt(i).widget().hide()
        self.header.set_lines([line])
        label = self.header.text_box.itemAt(self.header.text_box.count() - 1).widget()
        label.setTextFormat(Qt.RichText)
        label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)     # lange Quelle macht das Fenster nicht breit
        label.setMinimumWidth(1)
        if OPEN_SOURCE in line or OPEN_IMPORT in line:             # Marken im Band -> anklickbare Symbole
            style = QApplication.style()
            for mark, link, icon in (
                    (OPEN_SOURCE, "source", style.standardIcon(QStyle.SP_DirOpenIcon)),
                    (OPEN_IMPORT, "import", excel_icon())):
                line = line.replace(mark, f'<a href="{link}">{_inline_image(icon)}</a>&nbsp;')
            label.setText(line)
            label.setTextInteractionFlags(Qt.TextBrowserInteraction)
            tips = {"source": "PDF-Quellordner öffnen", "import": "Excel-Importliste öffnen"}
            label.linkHovered.connect(lambda link, w=label: w.setToolTip(i18n.tr(tips.get(link, ""))))
            label.linkActivated.connect(lambda link: self.window().open_band_link(link))


def _inline_image(icon, size: int = 16) -> str:
    """Symbol als <img> fuer den Rich-Text der Infozeile."""
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.WriteOnly)
    icon.pixmap(size, size).save(buffer, "PNG")
    return (f'<img src="data:image/png;base64,{bytes(data.toBase64()).decode()}" width="{size}" height="{size}" '
            f'style="vertical-align: middle;">')


class TagsSheet(Sheet):
    def __init__(self, window: "MainWindow"):
        super().__init__("PID-Tags", "Plant-3D-PDF-Plots: Dateien, Tags je PDF und Seitenvorschau", closable=False)
        self.win = window
        self._switching = False
        vsplit = QSplitter(Qt.Vertical)
        self.files = DataTable("files", "Dateien", [*FILE_COLS, ACTIVE_COLUMN], model_factory=lambda h, rows, c, p:
                               FileModel(h, rows, c, p, toggle=window.file_toggled))
        strip = ToolStrip("Dateien")
        strip.add("mark_all", "Alle markieren", "columns", self.files.table.selectAll, "Alle PDFs der Liste markieren")
        strip.add("review", "Review markierte …", "review", window.review,
                  "Markierte PDFs prüfen: Redline-PDF, Excel je PDF, Gesamt-Excel")
        strip.add("excel_files", "Excel", "excel", lambda: export_table_view(self.files.table, "PID_Dateien"),
                  "Dateiliste als Excel sichern", icon=excel_icon(16))
        strip.stretch()
        # 1.0.43: Dateiliste ein-/ausklappen (mehr Platz fuer die Tag-Tabelle), Zustand gemerkt
        self.fold_button = strip.add("fold_files", "Einklappen", "fold", self.set_files_collapsed,
                                     "Dateiliste einklappen bzw. wieder aufklappen – die Tag-Tabelle bekommt den Platz",
                                     checkable=True)
        # 1.0.71: wirkt nur auf die gerade gefilterten (angezeigten) Zeilen
        at = strip._layout.indexOf(strip.buttons["excel_files"]) + 1
        for key, text, on, tip in (("active_all", "Aktiv: alle", True, "Alle angezeigten PDFs zum Prüfen anhaken"),
                                   ("active_none", "Aktiv: keine", False, "Haken aller angezeigten PDFs entfernen")):
            button = strip.add(key, text, "columns", lambda s=on: window.set_shown_active(s), tip)
            strip._layout.removeWidget(button)
            strip._layout.insertWidget(at, button)
            at += 1
        self.files.layout().insertWidget(1, strip)
        self._place_files_filter(strip)
        vsplit.addWidget(self.files)
        self._vsplit = vsplit
        hsplit = QSplitter(Qt.Horizontal)
        self.store: ReviewStore | None = None          # Review-Eintraege der gewaehlten PDF
        self._store_result: PdfResult | None = None
        self.edit_mode = False
        self.tags = DataTable("tags", "Tags der gewählten PDF", TAG_COLS, count_col=2, model_factory=lambda h, rows, c, p:
                              ReviewModel(h, rows, c, p, store=self.store, edit_mode=self.edit_mode,
                                          first_field=FIRST_FIELD,
                                          multi_note=lambda row: self.multi_note(row, self._store_result),
                                          shown=lambda values, tag_type, tag: shown_review(
                                              values, list_check.bind(self.win.checker, self._store_result),
                                              tag_type, tag)))
        self.tags.table.setItemDelegateForColumn(FIRST_FIELD, ChoiceDelegate(REVIEW_VALUES, False, self.tags.table))
        self.tags.table.setItemDelegateForColumn(FIRST_FIELD + 1, ChoiceDelegate(CHANGE_VALUES, True, self.tags.table))
        strip = ToolStrip("Tags")
        self.scan_button = strip.add("scan_fields", "Aus PDF-Scan übernehmen", "import", self._toggle_scan_fields,
                                     SCAN_TIP, checkable=True)
        self.scan_button.setChecked(bool(last_paths.get_value(SCAN_KEY, False)))
        self.autofill_button = strip.add("autofill", "Autofill OK", "syscheck", self.toggle_autofill, AUTOFILL_TIP,
                                         checkable=True)
        self._load_autofill_state()
        self.show_removed = False                        # aus dem Review genommene Tags zeigen (Rechtsklick)
        self.tags.table._cell_menu_hook = self._cell_menu
        self.tags.table._paste_hook, self.tags.table._clear_hook = self.paste_cells, self.clear_cells
        self.tags.table._can_write = lambda: any(self._writable(r, c) for r, c in self._target_cells())
        for seq, fn in ((QKeySequence.Paste, self.paste_cells), (QKeySequence.Delete, self.clear_cells)):
            QShortcut(seq, self.tags.table, activated=fn, context=Qt.WidgetShortcut)      # nicht im Zelleditor
        self.edit_button = strip.add("edit", "Bearbeiten", "rename", self.set_edit_mode,
                                     "Bearbeiten-Modus: Review, Änderung, Neuer Wert, Bemerkung, WPO eintragen "
                                     "(Datum und User werden automatisch gesetzt)", checkable=True)
        self.save_button = strip.add("save", "Speichern", "write", self.save_review,
                                     "Review-Einträge dieser PDF speichern (Strg+S)")
        self.save_button.setEnabled(False)
        strip.separator()
        self.dup_button = strip.add("duplicates", "Nur doppelte", "duplicates", self._only_duplicates,
                                    "Nur Tags zeigen, die mehrfach in der PDF vorkommen (gelb)", checkable=True)
        self.fault_button = strip.add("deviations", "Nur Abweichungen", "deviations", self._only_duplicates,
                                      "Projektmodus: nur Tags mit Befund zeigen (Code unvollständig, Code fehlt, Regelfehler)",
                                      checkable=True)
        strip.add("filter_reset", "Filter zurücksetzen", "filter_reset", self.reset_tag_filters,
                  "Filter der Tag-Tabelle zurücksetzen (geschieht auch bei jedem PDF-Wechsel)")
        # Abgleich mit der Importliste (Datenlink 2, 1.0.38): Richtung waehlen, fehlende Werte = „n.a.“
        # Importliste (1.0.43): Importspalten ein/aus, Menue Link aufheben / entfernen / neu einlesen
        self.link_cols_button = strip.add("link_cols", "Importspalten", "link_cols", self.toggle_link_columns,
                                          LINK_COLS_TIP, checkable=True)
        self.link_menu_button = strip.add("link_menu", "Importliste", "import", lambda: None, LINK_MENU_TIP)
        self.link_menu_button.setPopupMode(QToolButton.InstantPopup)
        self.link_menu = QMenu(self.link_menu_button)
        self.link_menu.aboutToShow.connect(self._fill_link_menu)
        self.link_menu_button.setMenu(self.link_menu)
        self.join_button = strip.add("join", "Abgleich", "match", lambda: None, JOIN_TIP)
        self.join_button.setPopupMode(QToolButton.InstantPopup)
        join_menu = QMenu(self.join_button)
        self._join_actions = []
        for key, label in data_link.JOIN_MODES.items():
            act = join_menu.addAction(label)
            act.setCheckable(True)
            act.setData(key)
            act.triggered.connect(lambda _c=False, k=key: self.set_join_mode(k))
            self._join_actions.append(act)
        join_menu.aboutToShow.connect(self._mark_join_mode)
        self.join_button.setMenu(join_menu)
        strip.separator()
        strip.add("prev", "", "prev", self.previous_occurrence, "Vorherige Fundstelle (Umschalt+F3)")
        strip.add("next", "Fundstelle", "next", self.next_occurrence, "Nächste Fundstelle (F3)")
        strip.separator()
        strip.add("excel_tags", "Excel", "excel", lambda: export_table_view(self.tags.table, "Tags"),
                  "Tags der PDF als Excel sichern (Name: PDF + Zeitstempel)", icon=excel_icon(16))
        strip.add("preview_tags", "Vorschau", "columns", lambda: preview_table_view(self.tags.table, "Tags"),
                  "Excel-Export der Tag-Tabelle vorher ansehen")
        strip.add("redline", "Redline", "redline", window.redline_current, "Redline-PDF mit den sichtbaren Tags")
        strip.stretch()
        self.tags.layout().insertWidget(1, strip)
        multi = ToolStrip("Multi Tag")
        self.two_tag_button = multi.add("two_tag", "2TAG", "two_tag", self.toggle_two_tag, TWO_TAG_TIP,
                                        checkable=True)
        multi.add("multitag", "Multi-Tag-PDF", "multitag", window.multitag_pdf,
                  "Kopie der PDF mit rotem Eintrag über jedem doppelten Tag (mit „?“ in der Importliste oder mehrfach "
                  "in der PDF): komplettes Tag und PID-Nummer aus der Datenbank")
        self.review_table_button = multi.add(
            "review_table", "Reviewtabelle", "review_table",
            lambda on: last_paths.set_value(REVIEW_TABLE_KEY, bool(on)),
            "Eingeschaltet bekommen Multi-Tag-PDF und Redline-PDF am Ende zusätzliche Seiten mit allen Reviewpunkten "
            "(Spalten wie in der Tag-Tabelle eingestellt)",
            checkable=True)
        self.review_table_button.setChecked(bool(last_paths.get_value(REVIEW_TABLE_KEY, False)))
        multi.stretch()
        self.tags.layout().insertWidget(2, multi)
        hsplit.addWidget(self.tags)
        viewer_host = QWidget()
        host_layout = QVBoxLayout(viewer_host)
        host_layout.setContentsMargins(0, 0, 0, 0)
        self.viewer = ViewerPanel(self, APP_NAME)
        self.preview = self.viewer.preview
        hsplit.addWidget(viewer_host)
        self._viewer_host_layout = host_layout
        self._hsplit, self._viewer_host = hsplit, viewer_host
        hsplit.setStretchFactor(0, 1)
        hsplit.setStretchFactor(1, 1)
        # Viewer auf dem 2. Monitor: Hinweis + "Viewer zurückholen" oberhalb der Tag-Tabelle (rechts in der Kopfzeile)
        self.viewer_away = QWidget()
        away = QHBoxLayout(self.viewer_away)
        away.setContentsMargins(8, 0, 0, 0)
        note = QLabel("PDF-Viewer ist auf dem zweiten Monitor.")
        note.setStyleSheet(NOTE_QSS)
        away.addWidget(note)
        back = action_button("Viewer zurückholen", ButtonKind.SECONDARY)
        back.clicked.connect(lambda: self.viewer.monitor_button.setChecked(False))
        away.addWidget(back)
        self.viewer_away.hide()
        self.tags.layout().itemAt(0).layout().addWidget(self.viewer_away)
        vsplit.addWidget(hsplit)
        self._place_tags_filter()
        vsplit.setSizes([300, 520])
        for splitter, key, default in ((hsplit, HSPLIT_KEY, VIEWER_SPLIT), (vsplit, VSPLIT_KEY, (300, 520))):
            splitter.setChildrenCollapsible(False)             # kein Bereich verschwindet beim Ziehen
            self._apply_split(splitter, key, default)
            splitter.splitterMoved.connect(lambda *_a, s=splitter, k=key: self._store_split(s, k))
        self.body_layout.addWidget(vsplit, 1)

        # Programmstart: keine Filter in Dateiliste und Tag-Tabelle (auch nicht aus einem benannten Layout, 1.0.39)
        self.files.clear_filters()
        self.tags.clear_filters()
        self._files_sizes: list[int] | None = None
        self.fold_button.setChecked(bool(last_paths.get_value(FILES_FOLD_KEY, False)))
        self.files.table.export_name = lambda: "PID_Dateien"
        self.tags.table.export_name = self._tags_export_name
        # Maus: erst der Doppelklick laedt die PDF (1.0.71); Pfeiltasten und Programm wie bisher
        self.files.table.selectionModel().currentRowChanged.connect(self._file_current)
        self.files.table.doubleClicked.connect(self._file_double_clicked)
        # Tag-Navigation: neuer Tag (Klick, Pfeiltasten) -> markieren und zoomen; bei mehreren Fundstellen zuerst die
        # ganze Seite mit allen nummerierten Fundstellen, jeder weitere Klick auf denselben Tag (oder F3) -> naechste.
        self._hit = None            # aktuell gewaehlter Tag
        self._focus: int | None = None
        self._fresh_selection = False
        self.tags.table.selectionModel().currentRowChanged.connect(lambda cur, _prev: self._tag_selected(cur))
        self.tags.table.clicked.connect(self._tag_clicked)
        self.tags.table.doubleClicked.connect(self._tag_double_clicked)
        self.multi_viewer = None                       # Multi-Ansicht im Viewer (1.0.60, ab 1.0.64 ohne Fenster)
        self._multi_tag: tuple | None = None           # (Typ, Tag), das sie zeigt
        for keys, slot in (("F3", self.next_occurrence), ("Shift+F3", self.previous_occurrence)):
            QShortcut(QKeySequence(keys), self, activated=slot, context=Qt.ApplicationShortcut)  # auch im Viewer-Fenster
        self.viewer.detached_changed.connect(self._viewer_detached)
        self.viewer.install(self._viewer_host_layout)
        button = self.viewer.notes_button              # Kommentare sind beim Start immer an (1.0.76); ohne
        button.blockSignals(True)                      # Importliste bleibt die Ansicht einfach leer
        button.setChecked(True)
        button.blockSignals(False)

    # --- Aufteilung der Bereiche (gemerkt, 1.0.76) --------------------------------------------------------------
    @staticmethod
    def _apply_split(splitter, key: str, default: tuple) -> None:
        share = last_paths.get_value(key)
        if not isinstance(share, (int, float)) or not 0.05 <= share <= 0.95:
            share = default[0] / sum(default)
        splitter.setSizes([round(share * 10000), round((1 - share) * 10000)])

    @staticmethod
    def _store_split(splitter, key: str) -> None:
        first, second = splitter.sizes()[:2]
        if first > 0 and second > 0:
            last_paths.set_value(key, round(first / (first + second), 4))

    # --- Filterfelder (1.0.56) -----------------------------------------------------------------------------------
    def _place_files_filter(self, strip) -> None:
        """Dateifilter hinter den Excel-Knopf; er reicht hoechstens bis zum Ende der Spalte „Rev“ der Dateiliste."""
        files = self.files
        top = files.layout().itemAt(0).layout()
        top.itemAt(0).widget().hide()                           # Beschriftung „Dateien“ steht schon in der Leiste
        top.removeWidget(files.filter)
        top.removeWidget(files.count)
        at = strip._layout.indexOf(strip.buttons["active_none"]) + 1
        files.filter.setMinimumWidth(120)
        strip._layout.insertWidget(at, files.filter, 1000)      # waechst bis zur Hoechstbreite, dann der Leerraum
        strip._layout.insertWidget(at + 1, files.count)
        header = files.table.horizontalHeader()
        for signal in (header.sectionResized, header.sectionMoved, header.geometriesChanged,
                       files.table.horizontalScrollBar().valueChanged):
            signal.connect(lambda *_a: self._align_timer.start())
        self._align_timer = QTimer(self)
        self._align_timer.setSingleShot(True)
        self._align_timer.timeout.connect(self.align_files_filter)

    def align_files_filter(self) -> None:
        view, field = self.files.table, self.files.filter
        header, column = view.horizontalHeader(), FILE_COLS.index("Rev")
        width = 400                                             # Spalte „Rev“ ausgeblendet
        if column < header.count() and not view.isColumnHidden(column):
            end = header.sectionViewportPosition(column) + header.sectionSize(column)
            right = header.viewport().mapTo(self.files, QPoint(end, 0)).x()
            width = right - field.mapTo(self.files, QPoint(0, 0)).x()
        field.setMaximumWidth(max(160, width))

    def _place_tags_filter(self) -> None:
        """Titel und Filter der Tag-Tabelle hinter „Reset Layout“ der Dateiliste (spart eine Zeile)."""
        tags = self.tags
        top = tags.layout().itemAt(0).layout()
        box = QWidget()
        row = QHBoxLayout(box)
        row.setContentsMargins(12, 0, 0, 0)
        for widget in (top.itemAt(0).widget(), tags.filter, tags.count):
            top.removeWidget(widget)
            row.addWidget(widget)
        tags.filter.setFixedWidth(280)
        bottom = self.files.layout().itemAt(self.files.layout().count() - 1).layout()
        bottom.setStretch(0, 0)
        self.files.admin.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Preferred)
        bottom.insertWidget(1, box)
        bottom.insertStretch(2, 1)
        self.tag_filter_box = box

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._align_timer.start()

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        self._align_timer.start()

    def set_files_collapsed(self, collapsed: bool) -> None:
        """Dateiliste ein-/ausklappen (1.0.43): eingeklappt bleiben Kopfzeile (Blattfilter, Zeilenzahl) und Leiste
        sichtbar, Tabelle und Layout-Leiste verschwinden; die Tag-Tabelle bekommt den Platz. Aufklappen stellt die
        vorherige Aufteilung wieder her. Die gewaehlte PDF bleibt gewaehlt."""
        files = self.files
        if collapsed and files.table.isVisible():
            self._files_sizes = self._vsplit.sizes()
        files.table.setVisible(not collapsed)
        bottom = files.layout().itemAt(files.layout().count() - 1).layout()
        for i in range(bottom.count()):
            widget = bottom.itemAt(i).widget()
            if widget is not None and widget is not getattr(self, "tag_filter_box", None):
                widget.setVisible(not collapsed)
        files.setMaximumHeight(files.minimumSizeHint().height() if collapsed else 16777215)
        if not collapsed and self._files_sizes:
            self._vsplit.setSizes(self._files_sizes)
        self.fold_button.setText(i18n.tr("Aufklappen" if collapsed else "Einklappen"))
        self.fold_button.setIcon(icons.ribbon_icon("unfold" if collapsed else "fold", 16))
        last_paths.set_value(FILES_FOLD_KEY, bool(collapsed))

    def _viewer_detached(self, detached: bool) -> None:
        """2. Monitor: Tag-Tabelle ueber die ganze Breite, Zurueckholen-Knopf ueber der Tabelle. Zurueck: Bereich wieder
        wie vom Nutzer eingestellt teilen (Standard ``VIEWER_SPLIT``)."""
        self._viewer_host.setVisible(not detached)
        self.viewer_away.setVisible(detached)
        if self.multi_viewer is not None:                # Multi-Ansicht ohne 2. Monitor: volle Breite
            self.tags.setVisible(detached)
        if not detached:                                 # erst nach dem Einblenden stimmen die Breiten
            self._apply_split(self._hsplit, HSPLIT_KEY, VIEWER_SPLIT)
            QTimer.singleShot(0, self, lambda: self._apply_split(self._hsplit, HSPLIT_KEY, VIEWER_SPLIT))

    # --- Tag-Tabelle ---------------------------------------------------------------------------------------------
    def _tag_rows(self) -> list[list]:
        return self.tag_rows_for(self._store_result, self.store, include_removed=self.show_removed)

    def tag_rows_for(self, result: PdfResult | None, store: ReviewStore | None,
                     include_removed: bool = False) -> list[list]:
        """Zeilen der Tag-Tabelle (Spalten ``self.tags.headers``) fuer eine PDF - auch fuer die Tabellen-Vorschau aller
        PDFs (1.0.40). Aus dem Review genommene Tags nur mit ``include_removed`` (1.0.43)."""
        if result is None:
            return []
        checker, links = self.win.checker, self.win.links
        tags = type_filter.apply(result.tags) if include_removed or store is None else store.visible(result.tags)
        rows = tables.base_rows(result, tags, store, checker, self.scan_button.isChecked(), links.link, links.fields)
        # Datenlink 2: Zusatzspalten aus der Importtabelle (Feld per Rechtsklick auf den Spaltenkopf). Abgleich (1.0.38):
        # PDF-Tags -> Liste, Liste -> PDF-Tags oder beide; was in einer Liste fehlt, steht als „n.a.“ da.
        if links.tags_linked(TAG_COLS):                # 1.0.43: Importspalten ein/aus (Leiste der Tag-Tabelle)
            rows = [row + links.join_values(hits) for _i, row, hits
                    in tables.joined_rows(result, rows, links.link, links.fields, links.join_mode)]
        return rows

    def multi_note(self, row: list, result: PdfResult | None) -> str:
        """2TAG: „Multi Tag Eintrag in Projekt“ fuer eine Zeile der Tag-Tabelle, sonst ""."""
        links = self.win.links
        return tables.multi_note(links.link, links.fields, row, result)

    # --- Multi-Review-Viewer (1.0.60) ---------------------------------------------------------------------------
    def _tag_double_clicked(self, index) -> None:
        if index.column() != 1:
            return
        model = self.tags.proxy.sourceModel()
        row = model.rows[self.tags.source_row(index)]
        if self.multi_note(row, self._store_result):
            self.open_multi_viewer(row[0], row[1])

    def open_multi_viewer(self, tag_type: str, tag_name: str) -> None:
        """Multi-Ansicht im selben Viewer (1.0.64): aktuelle PDF gross, die anderen Zeichnungen mit diesem Tag daneben.
        Ohne 2. Monitor bekommt der Viewer die volle Breite (Tag-Tabelle solange ausgeblendet)."""
        result = self._store_result
        tag = next((t for t in result.tags if t.type == tag_type and t.tag == tag_name), None) if result else None
        if tag is None:
            return
        link, _value, value_of = self.win.multitag_input(result)
        current, others = multitag.references(
            link, result, tag, self.win.results,
            lambda r: self.win.file_link_value(r) if link.active(1) else None, value_of)
        self.close_multi_viewer()
        viewer = MultiReviewViewer(tag.tag, current, others, self.viewer.mono_button.isChecked(),
                                   self.notes_of, self.move_note, self.reset_note,
                                   self.export_full, self.export_multi_view)
        self.multi_viewer, self._multi_tag = viewer, (tag_type, tag_name)
        if not self.viewer.detached:
            self.tags.hide()
        self.viewer.show_multi(viewer)
        viewer.set_notes(self.viewer.notes_button.isChecked())
        self.viewer.raise_detached()
        self.win.statusBar().showMessage(f"{tag.tag}: {len(others)} weitere Zeichnung(en) mit diesem Tag – „Einzelansicht“ "
                                         "oder Klick auf ein Tag führt zurück.", 8000)

    def close_multi_viewer(self) -> None:
        """Zurueck zur Einzelansicht."""
        if self.multi_viewer is None:
            return
        self.multi_viewer, self._multi_tag = None, None
        self.viewer.show_single()
        self.tags.show()
        self.refresh_notes()

    # --- PDF aus dem Viewer (1.0.63) -------------------------------------------------------------------------------
    def _ask_pdf_path(self, parent, stem: str):
        path = last_paths.save_file(parent, "PDF speichern", f"{stem}_{paths.file_timestamp()}.pdf", "PDF (*.pdf)",
                                    paths.exports_dir())
        return Path(path) if path else None

    def _pdf_done(self, parent, path: Path) -> None:
        answer = QMessageBox.question(parent, "PDF erstellt", f"Gespeichert:\n{paths.display_path(path)}\n\nPDF öffnen?",
                                      QMessageBox.Yes | QMessageBox.No)
        if answer == QMessageBox.Yes:
            os.startfile(path)  # noqa: S606

    def _write_view(self, parent, panels: list, aspect: float, stem: str, title: str) -> None:
        if not panels:
            QMessageBox.information(parent, "PDF erstellen", "Keine PDF angezeigt.")
            return
        path = self._ask_pdf_path(parent, stem)
        if path is None:
            return
        try:
            view_pdf.write_view_pdf(path, panels, aspect, title)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(parent, "PDF erstellen", f"PDF konnte nicht geschrieben werden:\n{exc}")
            return
        self._pdf_done(parent, path)

    def export_current_view(self) -> None:
        """Was der Viewer zeigt: die Multi-Anordnung bzw. der Ausschnitt mit Rahmen und Eintraegen."""
        if self.multi_viewer is not None:
            self.export_multi_view(self.multi_viewer)
            return
        panel = panel_of(self.preview)
        view = self.preview.viewport()
        name = self.preview.path.stem if self.preview.path else "Ansicht"
        self._write_view(self.window(), [panel] if panel else [], view.width() / max(1, view.height()),
                         f"{name}_Ansicht", name)

    def export_multi_view(self, viewer) -> None:
        panels, aspect = viewer.view_panels()
        self._write_view(viewer.window(), panels, aspect, f"MultiReview_{viewer.title}", f"Multi-Review – {viewer.title}")

    def export_current_full(self) -> None:
        if self.multi_viewer is not None:
            results = [p.reference.result for p in self.multi_viewer.visible_panes() if p.reference.result]
        else:
            results = [self._store_result] if self._store_result is not None else []
        self.export_full(results)

    def export_full(self, results: list) -> None:
        """Ganze PDF(s) mit den roten Eintraegen an den eingestellten Positionen, in einer Datei."""
        parent = self.viewer.window()
        if not results or not self.win.links.active(2):
            QMessageBox.information(parent, "PDF erstellen", "Dafür braucht es eine PDF und eine Importliste mit "
                                    "Datenlink 2.")
            return
        stem = results[0].path.stem if len(results) == 1 else "MultiReview"
        path = self._ask_pdf_path(parent, f"{stem}_Kommentare")
        if path is None:
            return
        try:
            self.write_full_pdf(results, path)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(parent, "PDF erstellen", f"PDF konnte nicht geschrieben werden:\n{exc}")
            return
        self._pdf_done(parent, path)

    def write_full_pdf(self, results: list, path: Path) -> None:
        with tempfile.TemporaryDirectory() as folder, pymupdf.open() as out:
            for n, result in enumerate(results):
                part = Path(folder) / f"{n}.pdf"
                written = self.win.write_multitag(result, part, keep_all=True)
                with pymupdf.open(part if written is not None else result.path) as doc:
                    out.insert_pdf(doc)
            out.save(path, garbage=3, deflate=True)

    def toggle_two_tag(self, on: bool) -> None:
        if admin_ui.blocked(self, "data_link"):
            return
        self.win.links.set_two_tag(on)
        self.win.statusBar().showMessage("2TAG eingeschaltet: „?“ am Ende eines Listen-Tags zählt beim Abgleich nicht."
                                         if on else "2TAG ausgeschaltet.", 8000)

    # --- Kommentare im Viewer verschieben (1.0.55) --------------------------------------------------------------
    def toggle_notes(self, on: bool) -> None:
        if self.multi_viewer is not None:
            self.multi_viewer.set_notes(on)
        if on and not self.win.links.active(2):
            self.viewer.notes_button.setChecked(False)
            self.win.statusBar().showMessage("Kommentare bearbeiten braucht eine Importliste mit Datenlink 2.", 8000)
            return
        self.refresh_notes()
        if on:
            count = len(self.preview._notes)
            self.win.statusBar().showMessage(
                f"{count} Eintrag/Einträge: mit der Maus ziehen, Rechtsklick = Position zurücksetzen." if count
                else "Keine Einträge in dieser PDF.", 8000)

    def refresh_notes(self) -> None:
        viewer = getattr(self, "viewer", None)          # waehrend des Aufbaus noch nicht da
        if viewer is None or not hasattr(viewer, "notes_button"):
            return
        result = self._store_result
        if not viewer.notes_button.isChecked() or result is None or self.preview.path != result.path:
            self.preview.show_notes([])
            self.preview.show_stamp(None)
            return
        notes = self.notes_of(result) if self.win.links.active(2) else []
        self.preview.show_notes(notes)
        self.preview.show_stamp(self._stamp_preview(result, notes), stamp.position_key(self.preview.page))

    def _stamp_preview(self, result: PdfResult, notes: list):
        if not stamp.enabled() or result.error:
            return None
        page = self.preview.page
        taken = [pymupdf.Rect(r) for n in notes if n.page == page for r in (n.rect, n.box)]
        taken += [pymupdf.Rect(r) for t in result.tags for p, r in t.hits if p == page]
        try:
            return stamp.preview(result, page, taken, "redline_multi" if any(not n.emsr for n in notes) else "redline",
                                 any(n.emsr for n in notes),
                                 self.win.note_positions(result).get(stamp.position_key(page)))
        except Exception as exc:  # noqa: BLE001 - Viewer bleibt benutzbar
            self.win.statusBar().showMessage(f"Stempel nicht darstellbar: {exc}", 8000)
            return None

    def notes_of(self, result: PdfResult) -> list:
        """Rote Eintraege einer PDF mit den gemerkten Positionen (Hauptviewer und Multi-Review-Viewer)."""
        store = self.store if result is self._store_result else None
        try:
            return multitag.notes_for(result, *self.win.multitag_input(result), store, self.win.note_positions(result),
                                      True, self.win.checker)
        except Exception as exc:  # noqa: BLE001 - Viewer bleibt benutzbar
            self.win.statusBar().showMessage(f"Einträge nicht darstellbar: {exc}", 8000)
            return []

    def note_moved(self, key: str, x: float, y: float) -> None:
        self.move_note(self._store_result, key, x, y)

    def note_reset(self, key: str) -> None:
        self.reset_note(self._store_result, key)

    def move_note(self, result, key: str, x: float, y: float) -> None:
        self._save_positions(result, lambda placed: placed.__setitem__(key, [x, y]))

    def reset_note(self, result, key: str) -> None:
        self._save_positions(result, lambda placed: placed.pop(key, None) if key else placed.clear())

    def _save_positions(self, result, change) -> None:
        if result is None:
            return
        every = dict(last_paths.get_value(NOTE_POS_KEY, {}) or {})
        placed = dict(every.get(result.name, {}))
        change(placed)
        every[result.name] = placed
        if not placed:
            every.pop(result.name)
        last_paths.set_value(NOTE_POS_KEY, every)
        QTimer.singleShot(0, self.refresh_notes)       # erst nach dem Mausereignis neu zeichnen

    def set_join_mode(self, mode: str) -> None:
        self.win.links.set_join_mode(mode)
        self._mark_join_mode()
        self._only_duplicates()
        label = data_link.JOIN_MODES.get(self.win.links.join_mode, "")
        self.win.statusBar().showMessage(f"Abgleich Tag-Tabelle ↔ Importliste: {label}"
                                         + ("" if self.win.links.active(2) else
                                            " (wirkt, sobald Datenlink 2 aktiv ist)"), 8000)

    def _mark_join_mode(self) -> None:
        mode = self.win.links.join_mode
        for act in self._join_actions:
            act.setChecked(act.data() == mode)

    def _toggle_scan_fields(self, on: bool) -> None:
        last_paths.set_value(SCAN_KEY, bool(on))
        if on:                                          # selbst eingeschaltet: alle Schriftfeld-Spalten zeigen
            self.win.reveal_columns(self.tags.table, range(SCAN_COL, len(TAG_COLS)))
        self._only_duplicates()

    def apply_scan_columns(self) -> None:
        self.win.sync_columns(self.tags.table, range(SCAN_COL, len(TAG_COLS)), self.scan_button.isChecked())

    def _load_autofill_state(self) -> None:
        self.autofill_button.blockSignals(True)
        self.autofill_button.setChecked(bool(last_paths.get_value(AUTOFILL_KEY, True)))
        self.autofill_button.blockSignals(False)

    def toggle_autofill(self, on: bool) -> None:
        """Schalter „Autofill OK“ (gemerkt): Einschalten füllt auch gleich die geladene PDF aus."""
        last_paths.set_value(AUTOFILL_KEY, bool(on))
        if on:
            self.autofill_ok()
        else:
            self.win.statusBar().showMessage("Autofill OK ausgeschaltet.", 6000)

    def auto_autofill(self) -> int:
        """Beim Laden: nur noch leere Reviews ausfüllen (vorhandene behalten Datum und User). Nicht gespeichert."""
        if not self.autofill_button.isChecked() or admin_ui.config.locked("edit"):
            return 0
        return self._fill_ok(only_empty=True)

    def _fill_ok(self, only_empty: bool = False) -> int:
        result, store = self._store_result, self.store
        if result is None or store is None:
            return 0
        checker = list_check.bind(self.win.checker, result)
        return sum(store.autofill_ok(t.type, t.tag, result.checked,
                                     checker.columns(t.type, t.tag, t.count)[0] if checker else "", only_empty)
                   for t in store.visible(result.tags))

    def autofill_ok(self) -> None:
        """Alle OK-Werte der gewaehlten PDF: Review OK, User, Datum (ohne Uhrzeit), WPO = Checked (falls leer)."""
        if admin_ui.blocked(self, "edit"):
            return
        if self._store_result is None or self.store is None:
            self.win.statusBar().showMessage("Autofill OK: zuerst eine PDF wählen.", 6000)
            return
        changed = self._fill_ok()
        self._only_duplicates()
        self._store_changed()
        self.win.statusBar().showMessage(f"Autofill OK: {changed} Tag(s) ausgefüllt – zum Übernehmen Speichern."
                                         if changed else "Autofill OK: keine OK-Werte zum Ausfüllen.", 8000)

    def _only_duplicates(self, on: bool | None = None) -> None:
        """Tag-Tabelle neu fuellen; Filter "Nur doppelte" und (Projektmodus) "Nur Abweichungen"."""
        on = self.dup_button.isChecked() if on is None else on
        faults = self.fault_button.isChecked() and self.win.checker is not None
        rows = [r for r in self._tag_rows() if (not on or r[2] > 1) and (not faults or (r[FIRST_FIELD] != REVIEW_DISMISSED
                    and (is_fault_status(r[CHECK_COL]) or self.multi_note(r, self._store_result))))]
        linked = self.win.links.tags_linked(TAG_COLS)
        self.tags.headers = TAG_COLS + (self.win.links.tag_extra(TAG_COLS) if linked else [])
        self._bind_tag_layout(linked)
        self.tags.set_rows(rows)
        self._mark_link_buttons()
        self.tags.proxy.sourceModel().dataChanged.connect(self._store_changed)   # neues Modell -> neu verbinden
        self.win.apply_project_columns()
        self._hit = None
        self.refresh_notes()

    def _bind_tag_layout(self, linked: bool) -> None:
        """Getrennt gemerkte Ansichten der Tag-Tabelle (1.0.43, Nutzervorgabe): ohne Importspalten ``tags``, mit
        Importspalten ``tags_link``. Ausblenden, neu Einlesen oder Link aufheben laesst so das Layout der Review-Tabelle
        unveraendert; das Layout mit Importspalten kommt beim Einblenden zurueck."""
        key = "tags_link" if linked else "tags"
        view = self.tags.table
        if getattr(view, "layout_key", "") == key:
            return
        view.layout_key = key
        if getattr(view, "_shared_layout_store", None) is not None:      # schon an einen Speicher gebunden: umhaengen
            bind_layout_persistence(view, table_views.layout_store(), "auto|" + key)

    # --- Importliste in der Tag-Tabelle (1.0.43) ------------------------------------------------------------------
    def toggle_link_columns(self, on: bool) -> None:
        """Importspalten der Tag-Tabelle ein/aus (gemerkt)."""
        links = self.win.links
        links.set_tags_shown(on)
        self._only_duplicates()
        if on and not links.active(2):
            self.win.statusBar().showMessage("Importspalten: erst eine Liste importieren und in der Tag-Tabelle per "
                                             "Rechtsklick auf den Spaltenkopf das Datenlink-Feld setzen.", 8000)

    def _mark_link_buttons(self) -> None:
        links = self.win.links
        active = links.active(2) and links.fields.get("tags", "") in TAG_COLS
        self.link_cols_button.blockSignals(True)
        self.link_cols_button.setChecked(active and links.tags_shown)   # ohne Link nicht blau (sonst wirkt es „an“)
        self.link_cols_button.blockSignals(False)
        self.link_cols_button.setEnabled(active)
        self.join_button.setEnabled(active and links.tags_shown)
        self.two_tag_button.blockSignals(True)
        self.two_tag_button.setChecked(active and links.two_tag)
        self.two_tag_button.blockSignals(False)
        self.two_tag_button.setEnabled(active)

    def _fill_link_menu(self) -> None:
        """Menue „Importliste“ der Tag-Tabelle: Link aufheben, Importtabelle entfernen, neu einlesen, bearbeiten."""
        m, win, links = self.link_menu, self.win, self.win.links
        m.clear()
        has_table, field = links.table is not None, links.fields.get("tags", "")
        unlink = m.addAction(f"Link aufheben (Datenlink-Feld „{field}“ der Tag-Tabelle)" if field
                             else "Link aufheben (kein Datenlink-Feld gesetzt)", lambda: links.set_field("tags", ""))
        unlink.setEnabled(bool(field))
        m.addSeparator()
        m.addAction("Liste neu einlesen …", lambda: win.edit_data_link(new=True))
        m.addAction("Importtabelle bearbeiten (Kachel-Editor) …", win.edit_data_link).setEnabled(has_table)
        m.addAction("Importtabelle entfernen …", win._remove_data_link).setEnabled(has_table)
        m.addSeparator()
        m.addAction("Datenlinks anzeigen", lambda: QMessageBox.information(win, "Datenlink", links.summary()))

    def show_status(self) -> None:
        """Markierungen im Viewer: gruen korrekt, rot Review "Korrektur erforderlich" oder (Projektmodus) Abweichung,
        doppelte gelb; Review "No Tag" bleibt ohne Markierung."""
        result = self._store_result
        tags = (self.store.visible(result.tags) if self.store else type_filter.apply(result.tags)) if result else []
        self.preview.show_status(*status_hits(tags, self.store, list_check.bind(self.win.checker, result)))
        self.preview.show_duplicates([t.hits for t in open_tags(tags, self.store) if t.duplicate])

    # --- Bearbeiten-Modus / Speichern -----------------------------------------------------------------------------
    def set_edit_mode(self, on: bool) -> None:
        self.edit_mode = on
        triggers = (QTableView.DoubleClicked | QTableView.EditKeyPressed | QTableView.AnyKeyPressed) if on \
            else QTableView.NoEditTriggers
        self.tags.table.setEditTriggers(triggers)
        model = self.tags.proxy.sourceModel()
        if isinstance(model, ReviewModel):
            model.edit_mode = on
            # nur Darstellung/Flags aendern sich -> dataChanged (layoutChanged ohne layoutAboutToBeChanged bringt den
            # Filter-Proxy durcheinander und fuehrte zum Absturz)
            if model.rowCount() and model.columnCount():
                model.dataChanged.emit(model.index(0, 0), model.index(model.rowCount() - 1, model.columnCount() - 1))
        self.win.statusBar().showMessage("Bearbeiten-Modus: Doppelklick oder Tippen in Review … WPO; Datum und User "
                                         "werden automatisch gesetzt." if on else "Bearbeiten-Modus aus", 6000)

    def _store_changed(self, *args) -> None:
        if args:                                       # Zelle geaendert: Eintraege im Viewer neu (Nicht relevant)
            self.refresh_notes()
        dirty = bool(self.store and self.store.dirty)
        self.save_button.setEnabled(dirty)
        self.save_button.setText(i18n.tr("Speichern *" if dirty else "Speichern"))
        self.show_status()

    # --- Rechtsklick in der Tag-Tabelle (1.0.43): Einfuegen, Wert uebernehmen, leeren, Zeilen aus Review nehmen ----
    def _selected_rows(self) -> list[int]:
        """Markierte Zeilen der Tag-Tabelle (Quellzeilen, sortiert)."""
        sel = self.tags.table.selectionModel()
        rows = {self.tags.source_row(i) for i in (sel.selectedIndexes() if sel else [])}
        current = self.tags.source_row(self.tags.table.currentIndex())
        return sorted(r for r in (rows or {current}) if r >= 0)

    def _cell_menu(self, menu: QMenu, index: QModelIndex) -> None:
        model = self.tags.proxy.sourceModel()
        if not isinstance(model, ReviewModel) or self.store is None:
            return
        col = self.tags.proxy.mapToSource(index).column() if index.isValid() else -1
        review_col = col in model._edit_cols
        rows = self._selected_rows()
        menu.addSeparator()
        value = str(index.data() or "") if index.isValid() else ""
        short = value if len(value) <= 30 else value[:29] + "…"
        menu.addAction(f"„{short}“ in markierte Zeilen übernehmen" if value else "Wert in markierte Zeilen übernehmen",
                       lambda: self.fill_cells(col, value)).setEnabled(review_col and len(rows) > 1)
        menu.addSeparator()
        removed = [r for r in rows if model.is_removed(r)]
        menu.addAction(f"Zeile(n) aus Review nehmen ({len(rows) - len(removed)})",
                       lambda: self.remove_rows(True)).setEnabled(len(rows) > len(removed))
        menu.addAction(f"Zeile(n) wiederherstellen ({len(removed)})",
                       lambda: self.remove_rows(False)).setEnabled(bool(removed))
        show = menu.addAction(f"Aus dem Review genommene zeigen ({len(self.store.removed)})", self.toggle_show_removed)
        show.setCheckable(True)
        show.setChecked(self.show_removed)

    def _apply_cells(self, changes: list[tuple[int, int, str]]) -> int:
        model = self.tags.proxy.sourceModel()
        done = sum(1 for row, col, value in changes if model.set_cell(row, col, value))
        if done:
            self._store_changed()
            self.win.statusBar().showMessage(f"{done} Zelle(n) geändert – zum Übernehmen Speichern.", 6000)
        return done

    def fill_cells(self, column: int, value: str) -> int:
        """Wert in die Spalte ``column`` aller markierten Zeilen schreiben (nur Review-Spalten)."""
        if admin_ui.blocked(self, "edit"):
            return 0
        return self._apply_cells([(r, column, value) for r in self._selected_rows()])

    def _target_cells(self) -> list[tuple[int, int]]:
        """Zellen (Proxy-Zeile, Spalte), auf die Einfuegen und Leeren wirken: die markierten sichtbaren Zellen. Sind
        ganze Zeilen markiert (Zeilennummer), gilt nur die Spalte der aktuellen Zelle - nie alle Review-Spalten."""
        view = self.tags.table
        sel, current = view.selectionModel(), view.currentIndex()
        if sel is None:
            return []
        cells = {(i.row(), i.column()) for i in sel.selectedIndexes() if not view.isColumnHidden(i.column())}
        if not cells and current.isValid():
            return [(current.row(), current.column())]
        if sel.selectedRows() and current.isValid():
            return sorted({(r, current.column()) for r, _c in cells})
        return sorted(cells)

    def _writable(self, row: int, column: int) -> bool:
        proxy = self.tags.proxy
        model = proxy.sourceModel()
        src = proxy.mapToSource(proxy.index(row, column))
        return isinstance(model, ReviewModel) and src.isValid() and model.can_set(src.row(), src.column())

    def _fill_targets(self, value: str) -> int:
        proxy = self.tags.proxy
        sources = [proxy.mapToSource(proxy.index(r, c)) for r, c in self._target_cells()]
        return self._apply_cells([(i.row(), i.column(), value) for i in sources])

    def clear_cells(self) -> int:
        """Markierte Review-Zellen leeren (gilt wie jede Eingabe nach dem Speichern)."""
        if admin_ui.blocked(self, "edit"):
            return 0
        return self._fill_targets("")

    def paste_cells(self) -> int:
        """Zwischenablage einfuegen wie in Excel (Tab = Spalte, Zeilenumbruch = Zeile). Ein einzelner Wert geht in alle
        markierten Zellen, ein Block ab der linken oberen markierten Zelle. Nur Review-Spalten echter PDF-Zeilen werden
        beschrieben."""
        if admin_ui.blocked(self, "edit"):
            return 0
        text = QApplication.clipboard().text()
        if not text:
            return 0
        lines = [line.split("\t") for line in text.rstrip("\r\n").replace("\r\n", "\n").split("\n")]
        proxy, view = self.tags.proxy, self.tags.table
        current = view.currentIndex()
        targets = self._target_cells()
        if not current.isValid() or not targets:
            return 0
        if len(lines) == 1 and len(lines[0]) == 1:
            return self._fill_targets(lines[0][0])
        header = view.horizontalHeader()
        visual = [c for c in (header.logicalIndex(v) for v in range(header.count())) if not view.isColumnHidden(c)]
        top = min(r for r, _c in targets)
        start_v = min((visual.index(c) for _r, c in targets if c in visual), default=0)
        changes = []
        for dr, cells in enumerate(lines):
            prow = top + dr
            if prow >= proxy.rowCount():
                break
            for dc, value in enumerate(cells):
                if start_v + dc >= len(visual):
                    break
                src = proxy.mapToSource(proxy.index(prow, visual[start_v + dc]))
                changes.append((src.row(), src.column(), value))
        return self._apply_cells(changes)

    def remove_rows(self, removed: bool = True) -> int:
        """Markierte Tags aus dem Review nehmen bzw. wiederherstellen (Nutzervorgabe 1.0.43; gilt nach Speichern)."""
        model = self.tags.proxy.sourceModel()
        pairs = [(model.rows[r][0], model.rows[r][1]) for r in self._selected_rows() if not is_na_row(model.rows[r])]
        changed = self.store.set_removed(pairs, removed) if self.store is not None else 0
        if changed:
            self._only_duplicates()
            self._store_changed()
            self.win.statusBar().showMessage(
                f"{changed} Tag(s) {'aus dem Review genommen' if removed else 'wiederhergestellt'} – zum Übernehmen "
                "Speichern. Rechtsklick › „Aus dem Review genommene zeigen“ zeigt sie wieder an.", 8000)
        return changed

    def toggle_show_removed(self) -> None:
        self.show_removed = not self.show_removed
        self._only_duplicates()

    def save_review(self) -> bool:
        if admin_ui.blocked(self, "edit"):
            return True
        if not (self.store and self.store.dirty):
            return True
        try:
            path = self.store.save()
        except OSError as exc:
            QMessageBox.warning(self, "Speichern", f"Review konnte nicht gespeichert werden:\n{exc}")
            return False
        self._store_changed()
        self.win.statusBar().showMessage(f"Review gespeichert (neuer Stand, PDF unverändert): {path.name}", 8000)
        return True

    def confirm_unsaved(self) -> bool:
        """Ungespeicherte Review-Eintraege: Speichern / Verwerfen / Abbrechen. False = Aktion abbrechen. Nur
        automatisch Ausgefuelltes (Autofill beim Laden) fragt nicht: es entsteht beim naechsten Laden neu."""
        if not (self.store and self.store.dirty) or self.store.auto_only:
            return True
        box = QMessageBox(QMessageBox.Question, "Review-Einträge",
                          f"Ungespeicherte Review-Einträge für „{self.store.pdf_path.name}“ speichern?\n\n"
                          "Gespeichert wird ein neuer Stand mit Zeitstempel "
                          + ("in der Projekt-Datenbank. " if self.store.db else "im Review-Ordner des Tools. ") +
                          "Die PDF selbst wird nicht verändert (nur gelesen).", parent=self)
        save = box.addButton("Speichern", QMessageBox.AcceptRole)
        discard = box.addButton("Verwerfen", QMessageBox.DestructiveRole)
        box.addButton("Abbrechen", QMessageBox.RejectRole)
        box.setDefaultButton(save)
        box.exec()
        choice = msgbox.clicked(box, save, discard)
        if choice is save:
            return self.save_review()
        if choice is discard:
            self.store.load()
            self._store_changed()
            self._only_duplicates()
            return True
        return False

    def _default_tag_filters(self) -> None:
        """Wie „Filter zurücksetzen“, aber ohne die Tag-Tabelle dabei neu zu fuellen (das folgt beim Laden der PDF)."""
        for button in (self.dup_button, self.fault_button):
            button.blockSignals(True)
            button.setChecked(False)
            button.blockSignals(False)
        self.tags.clear_filters()

    def reset_tag_filters(self) -> None:
        self.dup_button.setChecked(False)
        self.fault_button.setChecked(False)
        self.tags.clear_filters()

    def current_result(self) -> PdfResult | None:
        return self.win.result_at(self.files.source_row(self.files.table.currentIndex()))

    def _tags_export_name(self) -> str:
        result = self.current_result()
        return f"{result.path.stem}_Tags" if result else "Tags"

    def _file_current(self, current: QModelIndex, previous=None) -> None:
        """Zeilenwechsel: beim Klicken mit der Maus (auch Strg/Umschalt) wird nur markiert, nicht geladen."""
        if QApplication.mouseButtons() != Qt.NoButton or QApplication.keyboardModifiers() & (Qt.ControlModifier
                                                                                             | Qt.ShiftModifier):
            if self._store_result is not None:
                self.win.statusBar().showMessage("Markiert. Doppelklick lädt die PDF.", 4000)
            return
        self._file_changed(current, previous)

    def _file_double_clicked(self, index: QModelIndex) -> None:
        if index.column() < len(FILE_COLS):             # nicht auf dem Haken „Aktiv“
            self._file_changed(index)

    def _file_changed(self, current: QModelIndex, _previous=None) -> None:
        if self._switching or not current.isValid():
            return
        # Keine Pruefung der Spalte: ``selectRow`` (nach dem Einlesen) und die Pfeiltasten stehen auf „Aktiv“, der ersten
        # sichtbaren Spalte. Klicks auf den Haken fangen ``_file_current`` und ``_file_double_clicked`` ab (1.0.84).
        result = self.win.result_at(self.files.source_row(current))
        if result is self._store_result:
            return
        if not self.confirm_unsaved():                 # Abbrechen: bei der bisherigen PDF bleiben
            self._switching = True
            try:
                if _previous is not None and _previous.isValid():
                    self.files.table.setCurrentIndex(_previous)
            finally:
                self._switching = False
            return
        self._store_result = result
        self._mark_loaded()
        self.close_multi_viewer()                      # andere PDF: Einzelansicht
        self._default_tag_filters()                    # 1.0.38: neue PDF -> Filter der Tag-Tabelle auf Standard
        if result is None:
            self.store = None
            self._only_duplicates()
            self._store_changed()
            self.preview.show_pdf(None)
        else:
            self._load_with_progress(result)
        dups = sum(1 for t in type_filter.apply(result.tags) if t.duplicate) if result else 0
        self.tags.count.setToolTip(i18n.tr(f"{dups} doppelte Tag(s) gelb hinterlegt") if dups else "")

    def _mark_loaded(self) -> None:
        """Die geladene PDF in der Dateiliste fett zeigen (die Markierung kann davon abweichen)."""
        model = self.files.proxy.sourceModel()
        if model is None or not hasattr(model, "loaded_row"):
            return
        results = self.win.results
        model.loaded_row = results.index(self._store_result) if self._store_result in results else -1
        self.files.table.viewport().update()

    def _load_with_progress(self, result: PdfResult) -> None:
        """Tag-Tabelle und PDF der gewaehlten Datei laden - mit Fortschrittsfenster wie in P3D XCHANGE (nach dem Scan
        im bereits offenen Ladedialog als Schritte 2 und 3)."""
        open_dlg = self.win._table_progress
        ctx = nullcontext(open_dlg) if open_dlg is not None else progress_task(self, "PDF wird geladen", steps=2)
        first = 2 if open_dlg is not None else 1
        with ctx as dlg:
            dlg.update_progress(10, f"Tag-Tabelle lesen: {result.name} ({len(result.tags)} Tags)", first)
            self.store = ReviewStore(result.path)
            filled = self.auto_autofill()
            self._only_duplicates()
            self._store_changed()
            if filled:
                self.win.statusBar().showMessage(f"Autofill OK: {filled} Tag(s) ausgefüllt – zum Übernehmen Speichern.",
                                                 8000)
            dlg.update_progress(60, f"PDF öffnen und anzeigen: {result.name} ({result.pages} Seite(n))", first + 1)
            self.preview.show_pdf(result.path)
            self.show_status()
            dlg.update_progress(100)

    # --- Tag-Navigation ------------------------------------------------------------------------------------------
    def _tag_at(self, index: QModelIndex):
        result = self.current_result()
        row = self.tags.source_row(index)
        if not result or row < 0:
            return None
        typ, tag = self.tags.rows()[row][:2]
        return next((t for t in result.tags if t.type == typ and t.tag == tag), None)

    def _tag_selected(self, index: QModelIndex) -> None:
        """Neuer Tag gewaehlt: eine Fundstelle -> darauf zoomen; mehrere -> Uebersicht der ganzen Seite."""
        self._hit = self._tag_at(index)
        if self._hit is not None and (self._hit.type, self._hit.tag) != self._multi_tag:
            self.close_multi_viewer()                  # einfacher Klick auf ein anderes Tag: Einzelansicht
        # Auswahl per Maus: der folgende clicked() derselben Mausaktion blaettert nicht weiter (per Tastatur kein clicked)
        self._fresh_selection = QApplication.mouseButtons() != Qt.NoButton
        if self._hit is None:
            self.preview.clear_marks()
            return
        self._focus = None if len(self._hits()) > 1 else 0
        self._show_focus()

    def _tag_clicked(self, index: QModelIndex) -> None:
        if self.multi_viewer is not None:              # einfacher Klick: Einzelansicht
            self.close_multi_viewer()
            self._fresh_selection = False
            return
        if self._fresh_selection:
            self._fresh_selection = False
            return
        if self._hit is not None and self._tag_at(index) is self._hit:
            self.next_occurrence()

    def _hits(self) -> list[tuple]:
        """Fundstellen des gewaehlten Tags [(Seite, Rechteck)] in Leserichtung: Seite, dann oben -> unten, links -> rechts.
        Mehrfach-Tags beginnen auf der Seite, auf der sie doppelt sind (``Tag.page``)."""
        if not self._hit:
            return []
        first = self._hit.page
        return sorted(self._hit.hits, key=lambda h: (h[0] != first, h[0], round(h[1][1]), h[1][0]))

    def _step(self, delta: int) -> None:
        """Reihenfolge: Uebersicht -> 1 -> 2 -> ... -> n -> Uebersicht (rueckwaerts entsprechend)."""
        count = len(self._hits())
        if count <= 1:
            if self._hit is not None:
                self._show_focus()
            return
        states = [None, *range(count)]
        self._focus = states[(states.index(self._focus) + delta) % len(states)]
        self._show_focus()

    def next_occurrence(self) -> None:
        self._step(1)

    def previous_occurrence(self) -> None:
        self._step(-1)

    def _show_focus(self) -> None:
        self.preview.mark(self._hits(), self._focus, self._hit.tag, overview_page=self._hit.page)


class AllTagsSheet(Sheet):
    def __init__(self):
        super().__init__("Alle Tags", "Tags aller gescannten PDFs", closable=True)
        self.tags = DataTable("all_tags", "Tags aller PDFs", ALL_TAG_COLS, count_col=4)
        self.tags.table.export_name = lambda: "PID_Tags_alle"
        self.body_layout.addWidget(self.tags, 1)


class LinkReviewSheet(Sheet):
    """Review-Tabelle (1.0.36): Abgleich der PDF-Tags mit der Importtabelle ueber Datenlink 1 und 2, Pruefergebnis
    je Zeile (``core.data_link.review_rows``). Excel ueber das Symbol in der Tabellenecke."""

    def __init__(self):
        super().__init__("Review Importliste", "Prüfergebnis: PDF-Tags ↔ Importtabelle (Datenlink 1 und 2)",
                         closable=True)
        self.tags = DataTable("link_review", "Prüfergebnisse", list(data_link.REVIEW_HEAD))
        self.tags.table.export_name = lambda: "Review_Importliste"
        self.body_layout.addWidget(self.tags, 1)


class PreviewSheet(Sheet):
    """Tabellen-Vorschau (1.0.40): Tags aller PDFs mit den Spalten der Tag-Tabelle - Reihenfolge und Sichtbarkeit wie
    vom Nutzer in der Tag-Tabelle eingestellt, Review-, Projekt-, Scan- und Datenlink-Spalten inklusive, ohne X/Y.
    Standard-Tabelle des Tools (Filter, Wertauswahl, Spalten), Excel ueber das Symbol in der Tabellenecke."""

    def __init__(self):
        super().__init__("Tabellen-Vorschau", "Tags aller PDFs – Spalten wie in der Tag-Tabelle", closable=True)
        self.tags = DataTable("table_preview", "Tags aller PDFs", ["PDF", "Zeichnungsnr."], count_col=None)
        self.tags.table.export_name = lambda: "PID_Tags_Vorschau"
        self.body_layout.addWidget(self.tags, 1)


class MainWindow(QMainWindow):
    def __init__(self, app, version: str):
        super().__init__()
        table_views.install()
        self.theme = ThemeManager(app, start="LIGHT")
        app.setStyleSheet(app.styleSheet() + appearance.app_qss() + indicator_qss())
        self.version = version
        self.setWindowTitle(APP_NAME)
        self.resize(1500, 920)
        self.results: list[PdfResult] = []
        self.sources: list[str] = []
        self._thread: QThread | None = None
        self._worker: ScanWorker | None = None
        self._progress: ProgressDialog | None = None
        self._table_progress: ProgressDialog | None = None    # offener Ladedialog (Tabellen nach dem Scan)
        self.project: ProjectDB | None = None          # Projektmodus: geoeffnete Projekt-Datenbank
        self.checker = None                            # Projektmodus: Pruefung (project_defs.Checker), sonst None
        self._scan_placeholders = False                # letzter Scan mit Platzhalter-Tags (nur Projektmodus)
        # Datenlink: importierte Excel-Liste, verknuepft ueber Datenlink 1 (Dateien) und 2 (Tags)
        type_filter.activate(last_paths.get_value(type_filter.STATE_KEY, []))
        self.selection = FileSelection()                 # 1.0.71: Haken „Aktiv“ und PDF-Namensfilter
        self.links = LinkController(self._relink, self.edit_data_link)

        central = QWidget()
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(HeaderBanner(APP_NAME, version))
        self.setStatusBar(TranslatedStatusBar())
        self._selection_timer = QTimer(self)
        self._selection_timer.setSingleShot(True)
        self._selection_timer.setInterval(500)
        self._selection_timer.timeout.connect(self._apply_selection)
        self.page = TagsSheet(self)                 # vor dem Menueband: es ruft Funktionen der Blaetter auf
        self.links.install("files", self.page.files, [*FILE_COLS, ACTIVE_COLUMN])
        self.name_filter_button = HeaderFilterButton(self.page.files.table, 0, self.edit_name_filter,
                                                     lambda: self.set_name_filter({}))
        self._apply_name_filter()
        tag_edit_ui.load()
        self.links.on_emsr_change = self.page.refresh_notes
        self.links.on_audit_change = self._audit_changed
        self.links.install("tags", self.page.tags, TAG_COLS,
                           extra=lambda menu, name: tag_edit_ui.header_menu(menu, name, self, self._tag_edit_changed),
                           notes=tag_edit_ui.notes)
        self.all_page = AllTagsSheet()
        self.review_page = LinkReviewSheet()
        self.preview_page = PreviewSheet()
        self._wizard = None
        self.ribbon = self._build_ribbon()
        self._show_pipes(bool(last_paths.get_value(PIPES_KEY, False)))
        root.addWidget(self.ribbon)
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        self.tabs.setTabsClosable(True)
        self.tabs.setMovable(True)
        self.tabs.tabCloseRequested.connect(self._close_index)
        root.addWidget(self.tabs, 1)
        self.setCentralWidget(central)
        self.all_page.header.close_requested.connect(lambda: self._close_widget(self.all_page))
        self.review_page.header.close_requested.connect(lambda: self._close_widget(self.review_page))
        self.preview_page.header.close_requested.connect(lambda: self._close_widget(self.preview_page))
        self.tabs.addTab(self.page, "PID-Tags")
        for side in (QTabBar.RightSide, QTabBar.LeftSide):
            self.tabs.tabBar().setTabButton(0, side, None)
        self._autosave_timer = QTimer(self)             # Einstellungen laufend ins Projekt uebernehmen
        self._autosave_timer.timeout.connect(self.autosave_project)
        self._autosave_timer.start(30_000)
        QShortcut(QKeySequence("F5"), self, activated=lambda: self.scan(None))
        QShortcut(QKeySequence.Save, self, activated=self.page.save_review)
        self._restore_project()
        self._update_bands()
        admin_ui.apply_locks(self)
        self.statusBar().showMessage(f"Datenordner: {paths.home_dir()}", 8000)

    # --- Menueband -----------------------------------------------------------------------------------------------
    def _build_ribbon(self) -> Ribbon:
        """Menueband: Projekt (mit den Einstellungen Pfade/Tag-Muster), dann die Arbeitsschritte 1 Einlesen -> 2 Ansicht
        -> 3 Pruefen -> 4 Review/Redline -> 5 Export, zuletzt Hilfe (Nutzervorgabe 2026-11-21). Jede Gruppe hat eine
        dunkelblaue Ueberschrift. Jede Funktion als Symbol (Glyphen-Ergaenzung in ``toolstrip``)."""
        r = Ribbon("P&ID-PDF-Reader")
        r.findChild(QWidget, "RibbonTabBar").hide()           # 1.0.56: Reiterzeile entfaellt (Nutzervorgabe)
        # Projekt: Projekt waehlen, dann die Umschalter 1. Projektmodus 2. Rohrleitungen (Nutzervorgabe 2026-11-22),
        # Verwaltung der Definitionen
        g = r.group("Projekt")
        g.large("wizard", "Assis-\ntent", "help", self.show_wizard)
        r.buttons["wizard"].setToolTip("Assistent: führt Schritt für Schritt durch den Arbeitsablauf")
        self.project_menu = QMenu(self)
        self.project_menu.aboutToShow.connect(self._fill_project_menu)
        g.large("project_pick", "Projekt\nwählen", "project", lambda: None, self.project_menu)
        r.buttons["project_pick"].setToolTip("Projekt anlegen, öffnen oder aus P3D Tag Compliance übernehmen")
        g.large("project_mode", "Projekt-\nmodus: aus", "project_mode", self.toggle_project_mode)
        r.buttons["project_mode"].setCheckable(True)
        r.buttons["project_mode"].setToolTip(PROJECT_TIP)
        # Rohrleitungsnummern (waagerecht und senkrecht) mit in die Tag-Liste uebernehmen: Umschalter wie der
        # Projektmodus (an = Symbol gruen), gemerkt je Benutzer
        g.large("pipes", "Rohr-\nleitungen: aus", "pipe", self._toggle_pipes)
        r.buttons["pipes"].setCheckable(True)
        r.buttons["pipes"].setToolTip(PIPES_TIP)
        g.large("project_defs", "Projekt-\ndefinitionen …", "defs", self.edit_project_definitions)
        r.buttons["project_defs"].setToolTip("Projektdefinitionen verwalten: Codelisten, Listen, Tag-Strukturen, "
                                             "Prüfregeln, Excel, Übernahme aus Tag Compliance")
        # Einstellungen gehoeren zur Gruppe Projekt (Nutzervorgabe 2026-11-21)
        g.large("paths", "Pfade", "settings", self.edit_paths)
        g.large("patterns", "Tag-\nMuster", "header", lambda: open_in_explorer(paths.patterns_file()))
        self.settings_menu = QMenu(self)
        self.layer_action = self.settings_menu.addAction("Layer für Review im PDF", self._toggle_review_layer)
        self.layer_action.setCheckable(True)
        self.layer_action.setChecked(redline.review_layer_enabled())
        self.layer_action.setToolTip(LAYER_TIP)
        self.stamp_action = self.settings_menu.addAction("Review-Stempel und „NUR ZUM REVIEW“ in PDF",
                                                         lambda: last_paths.set_value(stamp.STAMP_KEY,
                                                                                      self.stamp_action.isChecked()))
        self.stamp_action.setCheckable(True)
        self.stamp_action.setChecked(stamp.enabled())
        self.stamp_action.setToolTip("Redline-, Multi-Tag- und Kommentar-PDF: Stempel „Automatischer Review“ (Bereich, "
                                     "Benutzer, Datum, Legende) oben rechts und „NUR ZUM REVIEW“ über dem Plankopf")
        self.settings_menu.setToolTipsVisible(True)
        g.large("settings_menu", "Einstel-\nlungen", "settings", lambda: None, self.settings_menu)
        r.buttons["settings_menu"].setToolTip("Einstellungen: Layer für Review im PDF")
        g = r.group("1  Einlesen")
        g.large("scan", "Quellordner\nscannen", "scan", lambda: self.scan(None))
        g.large("folder", "Ordner\nöffnen …", "folder", self._pick_folder)
        g.large("files", "Dateien\nöffnen …", "files", self._pick_files)
        # Datenlink: Excel-Liste (z. B. Instrumenten-Gesamtliste) importieren und mit den Tabellen verknuepfen
        self.link_menu = QMenu(self)
        self.link_menu.aboutToShow.connect(self._fill_link_menu)
        g.large("data_link", "Liste\nimportieren", "import", lambda: None, self.link_menu)
        r.buttons["data_link"].setToolTip(DATA_LINK_TIP)
        g = r.group("2  Ansicht")
        g.large("sheet_tags", "PID-Tags", "start", lambda: self.tabs.setCurrentWidget(self.page))
        g.large("sheet_all", "Alle Tags", "reports", self.show_all_tags)
        g.large("monitor", "Viewer\n2. Monitor", "monitor", self.page.viewer.monitor_button.toggle)
        g.large("preview", "Tabellen-\nVorschau …", "columns", self.show_table_preview)
        # Tabellenprofil: Ansicht aller Tabellen als Datei speichern / laden (gui/table_profiles.py)
        self.profile_menu = QMenu(self)
        self.profile_menu.addAction("Tabellenprofil speichern …", lambda: table_profiles.save_dialog(self, self.version))
        self.profile_menu.addAction("Tabellenprofil laden …", lambda: table_profiles.load_dialog(self))
        g.large("table_profile", "Tabellen-\nprofil", "write", lambda: None, self.profile_menu)
        r.buttons["table_profile"].setToolTip("Ansicht aller Tabellen (Spalten, Breiten, Sortierung, Filter) als Datei "
                                              "speichern oder laden")
        g = r.group("3  Prüfen")
        g.large("check_types", "Prüftypen:\nalle", "defs", self.choose_check_types)
        r.buttons["check_types"].setToolTip("Prüftypen wählen: Vorfilter für die gesamte Prüfung (z. B. nur Equipment "
                                            "oder nur Instrument)")
        g.large("prev", "Fundstelle\nzurück", "prev", self.page.previous_occurrence)
        g.large("next", "Fundstelle\nweiter", "next", self.page.next_occurrence)
        g.large("dups", "Nur doppelte\nTags", "duplicates", self.page.dup_button.toggle)
        g.large("deviations", "Nur Projekt-\nabweichungen", "deviations", self.page.fault_button.toggle)
        g.large("link_review", "Review\nImportliste", "reports", self.show_link_review)
        r.buttons["link_review"].setToolTip("Review-Tabelle: PDF-Tags mit der Importtabelle abgleichen (OK, Nicht in "
                                            "Liste, Fehlt im PDF, Zeichnung nicht gescannt)")
        g.large("filter_reset", "Filter\nzurücksetzen", "filter_reset", self._clear_filters)
        g.large("edit", "Tabelle\nbearbeiten", "rename", self.page.edit_button.toggle)
        g.large("save", "Review\nspeichern", "write", self.page.save_review)
        g = r.group("4  Review / Redline")
        g.large("review", "Review\nAuswahl/Bulk …", "review", self.review)
        g.large("redline", "Redline-PDF\ngewählte PDF", "redline", self.redline_current)
        g.large("review_xlsx", "Review-Excel\ngewählte PDF", "excel_out", self.review_excel_current)
        g = r.group("5  Export")
        g.large("xlsx", "Export\nExcel …", "excel_out", lambda: self.export("xlsx"))
        g.large("csv", "Export\nCSV …", "csv_out", lambda: self.export("csv"))
        g.large("open_exports", "Export-\nordner", "folder", lambda: open_in_explorer(paths.exports_dir()))
        g = r.group("Hilfe")
        g.large("help", "Handbuch", "help", self.show_help)
        g.large("about", "Info", "info", self.show_about)
        # Sprache: Globus-Symbol mit Menue Deutsch / English / Français (wie P3D XCHANGE)
        self.lang_menu = QMenu(self)
        for code, name in i18n.LANGUAGES.items():
            action = self.lang_menu.addAction(name, lambda c=code: self.set_language(c))
            action.setCheckable(True)
            action.setData(code)
            action.setProperty("i18n_skip", True)          # Sprachnamen bleiben in ihrer eigenen Sprache
        self.lang_menu.aboutToShow.connect(self._mark_language)
        g.large("language", "Sprache", "language", lambda: None, self.lang_menu)
        r.buttons["language"].setToolTip("Sprache der Oberfläche: Deutsch, English, Français")
        g = r.group("Admin")                      # sichtbar, nicht in der eingeklappten Hilfe
        g.large("admin", "Admin", "settings", lambda: admin_ui.open_admin(self))
        r.buttons["admin"].setToolTip("Lizenz, Zugriff, gesperrte Bereiche und Web-Server (passwortgeschützt)")
        apply_group_heads(r)                                # dunkelblaue Gruppenueberschriften oben
        # Klick auf eine Kopfleiste klappt die Gruppe ein; gestapelt (4 je Spalte) hinter den sichtbaren, gemerkt.
        # Standard: Web und Hilfe eingeklappt (Nutzervorgabe 2026-11-28); die Breite passt sich dem Fenster an
        stored = last_paths.get_value(FOLD_KEY)
        self.ribbon_fold = RibbonFold(r, FOLD_DEFAULT if stored is None else stored,
                                      lambda keys: last_paths.set_value(FOLD_KEY, keys))
        self.ribbon_compact = RibbonCompact(self.ribbon_fold)
        return r

    def show_wizard(self) -> None:
        """Nicht modaler Assistent; ein zweiter Klick holt dasselbe Fenster nach vorn."""
        if admin_ui.blocked(self, "wizard"):
            return
        if self._wizard is None:
            from .wizard import Wizard
            self._wizard = Wizard(self)
        self._wizard.show()
        self._wizard.raise_()
        self._wizard.activateWindow()

    # --- Blaetter ------------------------------------------------------------------------------------------------
    def show_link_review(self) -> None:
        """Review-Tabelle erzeugen und als Blatt zeigen; ohne aktiven Datenlink 2 ein Hinweis."""
        if admin_ui.blocked(self, "data_link"):
            return
        if self.links.link is None or not self.links.active(2):
            QMessageBox.information(self, "Review Importliste", "Für die Review-Tabelle zuerst eine Excel-Liste "
                                    "importieren und in der Tag-Tabelle per Rechtsklick auf den Spaltenkopf das "
                                    "Datenlink-Feld setzen (Datenlink 2, optional Datenlink 1 in der Dateiliste).")
            return
        with progress_task(self, "Review-Tabelle wird erzeugt", steps=2,
                           message=f"PDF-Tags mit der Importtabelle abgleichen ({len(self.results)} PDFs)") as dlg:
            headers, rows = data_link.review_rows(self.links.link, self._review_input(),
                                                  set().union(*map(self.dropped_link_rows, self.results),
                                                              self._inactive_link_rows()))
            dlg.update_progress(70, f"Tabelle anzeigen ({len(rows)} Zeilen)", 2)
            self.review_page.tags.headers = headers
            self.review_page.tags.set_rows(rows)
            counts = data_link.review_summary(rows)
            self.review_page.set_band(" · ".join(f"{k}: {v}" for k, v in counts.items()))
        if self.tabs.indexOf(self.review_page) < 0:
            self.tabs.addTab(self.review_page, "Review Importliste")
        self.tabs.setCurrentWidget(self.review_page)

    def _inactive_link_rows(self) -> set:
        """Importzeilen abgewaehlter Zeichnungen (gelten nicht als fehlend oder „nicht gescannt“)."""
        link = self.links.link
        if link is None or not link.active(1):
            return set()
        return {i for r in self.results if not self.selection.active(r) for i in link.file_rows(self.file_link_value(r))}

    def dropped_link_rows(self, result: PdfResult) -> set:
        """Importzeilen, die zu Tags abgewaehlter Prueftypen gehoeren (gelten nicht als fehlend)."""
        return tables.dropped_link_rows(result, self.links.link, self.links.fields)

    def _audit_changed(self) -> None:
        """AUDIT-Spalten geaendert: Pruefergebnis in Tabellen, Kopfzeile und Viewer neu."""
        self._refresh_tags()
        self.page._only_duplicates()
        self.page.show_status()
        if self.checker is None:
            self.statusBar().showMessage("AUDIT wirkt im Projektmodus (Menüband: Projektmodus einschalten).", 8000)

    # --- Prueftypen (1.0.58) ---------------------------------------------------------------------------------------
    def choose_check_types(self) -> None:
        if admin_ui.blocked(self, "check_types"):
            return
        dlg = TypeDialog(self.results, type_filter.excluded(), self)
        if dlg.exec() == TypeDialog.Accepted:
            self.set_check_types(dlg.excluded())

    def set_check_types(self, excluded: list) -> None:
        """Abgewaehlte Tag-Typen merken und alle Tabellen, Markierungen und Kopfzeilen neu aufbauen."""
        last_paths.set_value(type_filter.STATE_KEY, list(excluded))
        type_filter.activate(excluded)
        self._refresh_tags()
        self.page._only_duplicates()
        self.page.show_status()
        if self.tabs.indexOf(self.review_page) >= 0 and self.links.active(2):
            self.show_link_review()
        self.statusBar().showMessage(f"Prüftypen: ohne {', '.join(excluded)}" if excluded else "Prüftypen: alle Typen",
                                     8000)

    def _check_types_text(self) -> str:
        """"" ohne Vorfilter, sonst die geprueften Typen der gescannten PDFs."""
        if not type_filter.excluded():
            return ""
        names = sorted({t.type for r in self.results for t in type_filter.apply(r.tags)})
        return ", ".join(names) or "–"

    def _review_input(self) -> list[tuple]:
        """Je PDF: Name, Wert des Datenlink-Felds der Dateiliste, Tags mit dem Wert des Tag-Felds („Tag“/„Typ“)."""
        page = self.page
        return tables.link_review_pdfs(
            self.active_results(), self.links.fields,
            lambda r: page.store.visible(r.tags) if r is page._store_result and page.store else visible_tags(r))

    def show_all_tags(self) -> None:
        if self.tabs.indexOf(self.all_page) < 0:
            self.tabs.addTab(self.all_page, "Alle Tags")
        self.tabs.setCurrentWidget(self.all_page)

    def _close_index(self, index: int) -> None:
        if self.tabs.widget(index) is not self.page:
            self.tabs.removeTab(index)

    def _close_widget(self, widget: QWidget) -> None:
        index = self.tabs.indexOf(widget)
        if index >= 0:
            self._close_index(index)

    def _clear_filters(self) -> None:
        self.page.dup_button.setChecked(False)
        self.page.fault_button.setChecked(False)
        for table in (self.page.files, self.page.tags, self.all_page.tags, self.review_page.tags,
                      self.preview_page.tags):
            table.clear_filters()

    def _update_bands(self) -> None:
        source = "; ".join(self.sources) if self.sources else "–"
        tags = sum(len(type_filter.apply(r.tags)) for r in self.active_results())
        errors = sum(1 for r in self.results if r.error)
        t = i18n.tr
        opener = OPEN_SOURCE if self.sources else ""
        band = (f"{t('PROJEKT')}  {self.project_label()}   {t('QUELLE')}  {opener}{source}   {t('PDFS')}  "
                f"{len(self.results)}   {t('TAGS')}  {tags}")
        multi = self.multi_tag_count()
        if multi is not None:
            band += f"   {t('MULTITAGS')}  {multi}"
        band += f"   {t('FEHLER')}  {errors}"
        if self.checker is not None:
            faults = 0
            for r in self.active_results():
                checker = list_check.bind(self.checker, r)
                faults += sum(1 for x in type_filter.apply(r.tags) if checker.is_fault(x.type, x.tag))
            band += f"   {t('ABWEICHUNGEN')}  {faults}"
        table = self.links.table
        if table is not None and table.source:           # am Ende: eine lange Zeile schneidet keine Zaehler ab
            sheet = f" ({t('Blatt')} {table.sheet})" if table.sheet else ""
            band += f"   {t('IMPORTQUELLE')}  {OPEN_IMPORT}{Path(table.source).name}{sheet}"
        if getattr(self, "ribbon", None) is not None:
            self.ribbon.set_text("check_types", "Prüftypen:\n" + ("gefiltert" if type_filter.excluded() else "alle"))
        if type_filter.excluded():                        # vorne, damit der Vorfilter nicht uebersehen wird
            band = f"{t('PRÜFTYPEN')}  {self._check_types_text()}   {band}"
        chosen = len(self.active_results())
        if chosen < len(self.results):                    # vorne, damit die Auswahl nicht uebersehen wird
            band = f"{t('AUSWAHL')}  {t(f'{chosen} von {len(self.results)} PDFs')}   {band}"
        self.page.set_band(band)
        self.all_page.set_band(band)

    def open_band_link(self, link: str) -> None:
        """Symbole der Infozeile: PDF-Quellordner bzw. Excel-Importliste oeffnen."""
        if link == "import" and self.links.table is not None:
            open_excel_file(self, self.links.table.source)
        elif link == "source":
            missing = [s for s in self.sources if not Path(s).exists()]
            for source in [s for s in self.sources if s not in missing][:3]:
                open_in_explorer(source)
            if missing:
                QMessageBox.warning(self, "Ordner öffnen", "Nicht gefunden:\n" + "\n".join(missing[:5]))

    def multi_tag_count(self) -> int | None:
        """Multi-Tags der ausgewaehlten PDFs wie in der Multi-Tag-PDF; None ohne Importliste mit Datenlink 2."""
        if not self.links.active(2):
            return None
        results = self.active_results()
        if not results:
            return 0
        link, _value, value_of = self.multitag_input(results[0])        # Datenlink nur einmal aufbauen
        fields = self.links.fields
        return sum(len(multitag.find_multi_tags(
            link, type_filter.apply(r.tags),
            tables.file_link_value(r, fields) if link.active(1) else None, value_of)) for r in results)

    # --- Daten ---------------------------------------------------------------------------------------------------
    def result_at(self, row: int) -> PdfResult | None:
        return self.results[row] if 0 <= row < len(self.results) else None

    # --- Auswahl der PDFs (1.0.71) ------------------------------------------------------------------------------
    def active_results(self, results: list | None = None) -> list:
        """Die PDFs, die geprueft werden: angehakt und vom Namensfilter angezeigt."""
        return [r for r in (self.results if results is None else results) if self.selection.active(r)]

    def file_toggled(self, row: int, on: bool) -> None:
        result = self.result_at(row)
        if result is not None and self.selection.set_active([result.name], on):
            self._selection_changed()

    def set_shown_active(self, on: bool) -> None:
        """„Aktiv: alle / keine“ fuer die gerade angezeigten Zeilen der Dateiliste."""
        files = self.page.files
        shown = [self.result_at(files.source_row(files.proxy.index(row, 0))) for row in range(files.proxy.rowCount())]
        if self.selection.set_active([r.name for r in shown if r is not None], on):
            self._fill_active_column()
            self._selection_changed()

    def edit_name_filter(self) -> None:
        dlg = NameFilterDialog([r.name for r in self.results], self.selection.filter, self)
        if dlg.exec() == NameFilterDialog.Accepted:
            self.set_name_filter(dlg.selection())

    def set_name_filter(self, selection: dict) -> None:
        self.selection.set_filter(selection)
        self._apply_name_filter()
        self._selection_changed()

    def _apply_name_filter(self) -> None:
        files = self.page.files
        files.proxy.row_test = (lambda row: self.selection.shown(row[0])) if self.selection.filter else None
        files.proxy.invalidateFilter()
        files._count()
        if getattr(self, "name_filter_button", None) is not None:
            self.name_filter_button.set_active(bool(self.selection.filter))

    def _fill_active_column(self) -> None:
        model = self.page.files.proxy.sourceModel()
        column = len(FILE_COLS)
        for row, result in zip(model.rows, self.results):
            row[column] = "nein" if result.name in self.selection.inactive else "ja"
        if model.rows:
            model.dataChanged.emit(model.index(0, column), model.index(len(model.rows) - 1, column))

    def _selection_changed(self) -> None:
        """Alles, was ueber alle PDFs geht, neu aufbauen - gesammelt, damit mehrere Haken nur einmal zaehlen."""
        self._update_bands()
        self._selection_timer.start()

    def _apply_selection(self) -> None:
        self._selection_timer.stop()
        self._refresh_tags()
        if self.tabs.indexOf(self.review_page) >= 0 and self.links.active(2):
            self.show_link_review()
        self.statusBar().showMessage(f"{len(self.active_results())} von {len(self.results)} PDF(s) werden geprüft.", 6000)

    def _place_active_column(self) -> None:
        """Spalte „Aktiv“ nach vorne holen, solange sie noch am Standardplatz (ganz hinten) steht."""
        header = self.page.files.table.horizontalHeader()
        column = len(FILE_COLS)
        if column < header.count() and header.visualIndex(column) == header.count() - 1:
            header.moveSection(header.visualIndex(column), 0)
            header.resizeSection(column, 60)
        if getattr(self, "name_filter_button", None) is not None:
            self.name_filter_button.place()

    def _refresh(self) -> None:
        rows = [file_row(r) + ["nein" if res.name in self.selection.inactive else "ja"]
                for res, r in zip(self.results, export.file_rows(self.results))]
        # 1.0.44: Dateiliste zeigt keine Importspalten (nur die Tag-Tabelle); Datenlink 1 wirkt weiter im Abgleich
        self.page.files.headers = [*FILE_COLS, ACTIVE_COLUMN]
        self.page.files.set_rows(rows)
        if self.results:
            self.selection.filter = name_filter.prune(self.selection.filter, [r.name for r in self.results])
        self._apply_name_filter()
        self.page._mark_loaded()
        for delay in (0, 250):                          # das Kit stellt die gemerkte Ansicht verzoegert her
            QTimer.singleShot(delay, self._place_active_column)
        self._refresh_tags()

    def file_link_value(self, result: PdfResult):
        """Wert des Datenlink-Felds der Dateiliste fuer diese PDF (None ohne Feld)."""
        return tables.file_link_value(result, self.links.fields)

    # --- Datenlink -----------------------------------------------------------------------------------------------
    def _fill_link_menu(self) -> None:
        m = self.link_menu
        m.clear()
        m.addAction("Excel-Liste importieren …", lambda: self.edit_data_link(new=True))
        edit = m.addAction("Importtabelle bearbeiten (Kachel-Editor) …", self.edit_data_link)
        edit.setEnabled(self.links.table is not None)
        m.addSeparator()
        review = m.addAction("Review-Tabelle (Prüfergebnisse) …", self.show_link_review)
        review.setEnabled(self.links.table is not None)
        m.addAction("Datenlinks anzeigen", lambda: QMessageBox.information(self, "Datenlink", self.links.summary()))
        remove = m.addAction("Importtabelle entfernen", self._remove_data_link)
        remove.setEnabled(self.links.table is not None)

    def edit_data_link(self, new: bool = False) -> None:
        if admin_ui.blocked(self, "data_link"):
            return
        if self.links.edit(self, new=new or self.links.table is None):
            self.statusBar().showMessage("Datenlink: " + self.links.summary().replace("\n", " · "), 12000)

    def _remove_data_link(self) -> None:
        if admin_ui.blocked(self, "data_link"):
            return
        answer = QMessageBox.question(self, "Datenlink", "Importtabelle entfernen? Die Datenlink-Spalten verschwinden "
                                                         "aus den Tabellen (die Excel-Datei bleibt unverändert).")
        if answer == QMessageBox.Yes:
            self.links.remove()

    def _relink(self) -> None:
        """Nach Import oder neuem Datenlink-Feld: Dateiliste und Tag-Tabelle neu fuellen, gewaehlte PDF bleibt.
        Mit Fortschrittsanzeige (1.0.34); danach Pruefung, ob die Datenlinks gemeinsame Werte haben."""
        page = self.page
        current = page._store_result
        with progress_task(self, "Tabelle mit Importliste wird erzeugt", steps=3,
                           message="Datenlink prüfen: gemeinsame Werte mit der Importtabelle") as dlg:
            problems = self._link_problems()
            dlg.update_progress(20, f"Dateiliste verknüpfen ({len(self.results)} PDFs)", 2)
            page._switching = True                   # kein PDF-Wechsel waehrend die Dateiliste neu gefuellt wird
            try:
                self._refresh()
                dlg.update_progress(60, "Tag-Tabelle verknüpfen und anzeigen", 3)
                if current is not None and current in self.results:
                    src = page.files.proxy.sourceModel().index(self.results.index(current), 0)
                    index = page.files.proxy.mapFromSource(src)
                    if index.isValid():
                        page.files.table.setCurrentIndex(index)
            finally:
                page._switching = False
            page._only_duplicates()
            page.files.table.horizontalHeader().viewport().update()
            page.tags.table.horizontalHeader().viewport().update()
            page.refresh_notes()                     # Kommentare sind standardmaessig an
        if problems:
            QMessageBox.warning(self, "Datenlink", "\n\n".join(problems))
        if self.tabs.indexOf(self.review_page) >= 0 and self.links.active(2):
            self.show_link_review()                      # offene Review-Tabelle mit dem neuen Datenlink erneuern

    def _link_problems(self) -> list[str]:
        """Fehlermeldungen, wenn Tabelle 1 (Dateien) bzw. 2 (Tags) keinen gemeinsamen Datenlink-Wert mit der
        Importtabelle hat. Tabelle 2 wird ueber alle PDFs geprueft, wenn das Feld „Tag“ oder „Typ“ ist."""
        link = self.links.link
        if link is None or not self.results:
            return []
        out = []
        checks = []
        field1 = self.links.fields.get("files", "")
        if self.links.active(1) and field1 in FILE_COLS:
            c = FILE_COLS.index(field1)
            checks.append((1, field1, [file_row(r)[c] for r in export.file_rows(self.results)]))
        field2 = self.links.fields.get("tags", "")
        attr = {"Tag": "tag", "Typ": "type"}.get(field2)
        if self.links.active(2) and attr:
            checks.append((2, field2, [getattr(t, attr) for r in self.results for t in r.tags]))
        for n, field, values in checks:
            hits, total = link.match_count(n, values)
            if total and not hits:
                samples = ", ".join(f"„{s}“" for s in link.samples(n)) or "–"
                tool = next((v for v in values if str(v).strip()), "")
                out.append(f"Datenlink {n}: Keine Übereinstimmung zwischen Tabelle {n} „{field}“ und der "
                           f"Importtabelle „{link.table.link(n)}“ ({total} Werte geprüft).\n"
                           f"Beispiel Tool: „{tool}“ · Beispiele Importtabelle: {samples}\n"
                           "Bitte im Kachel-Editor die Datenlink-Spalte bzw. per Rechtsklick auf den Spaltenkopf "
                           "das Datenlink-Feld prüfen.")
        return out

    def _refresh_tags(self) -> None:
        """Blatt "Alle Tags", Pruefspalten und Kopfband (Dateiliste und Auswahl bleiben)."""
        type_filter.activate(last_paths.get_value(type_filter.STATE_KEY, []))     # z. B. nach Projektwechsel
        checker = self.checker
        self.all_page.tags.set_rows([r[:5] + (r[6:] or ["", ""])     # Pruefung je PDF mit Importliste (1.1.0)
                                     for r in export.tag_rows(self.active_results(), checker=checker)])
        self.apply_project_columns()
        self._update_bands()

    # --- Scan ----------------------------------------------------------------------------------------------------
    def _pick_folder(self) -> None:
        if admin_ui.blocked(self, "import"):
            return
        folder = last_paths.open_dir(self, "Ordner mit PDF-Plots wählen")
        if folder:
            self.scan([folder])

    def _pick_files(self) -> None:
        if admin_ui.blocked(self, "import"):
            return
        files = last_paths.open_files(self, "PDF-Plots wählen", "PDF (*.pdf)")
        if files:
            self.scan(files)

    def _toggle_review_layer(self) -> None:
        last_paths.set_value(redline.LAYER_KEY, self.layer_action.isChecked())
        self.statusBar().showMessage(
            f"Redline-PDF: Review-Kommentare auf der Ebene „{redline.review_layer_name()}“."
            if self.layer_action.isChecked() else "Redline-PDF: Review-Kommentare ohne eigene Ebene.", 8000)

    def pipes_enabled(self) -> bool:
        return self.ribbon.buttons["pipes"].isChecked()

    def _show_pipes(self, on: bool) -> None:
        """Umschalter Rohrleitungen wie der Projektmodus: Text an/aus, Symbol gruen solange an (Kit-Farbe ``ok``)."""
        button = self.ribbon.buttons["pipes"]
        button.setChecked(on)
        self.ribbon.set_text("pipes", "Rohr-\nleitungen: an" if on else "Rohr-\nleitungen: aus")
        button.setIcon(icons.glyph_icon("pipe", LIGHT.ok, 32) if on else icons.ribbon_icon("pipe", 32))

    def _toggle_pipes(self) -> None:
        """Menueband: Rohrleitungen ein/aus. Option merken; eingelesene PDFs mit der neuen Einstellung neu einlesen."""
        self._show_pipes(self.pipes_enabled())
        last_paths.set_value(PIPES_KEY, self.pipes_enabled())
        self.statusBar().showMessage("Rohrleitungsnummern werden mit eingelesen." if self.pipes_enabled()
                                     else "Rohrleitungsnummern werden nicht eingelesen.", 8000)
        if self.results and self.sources:
            self.scan(list(self.sources))

    def scan(self, sources) -> None:
        if admin_ui.blocked(self, "import"):
            return
        if self._thread is not None:
            return
        if sources is None:
            sources = paths.PathSettings.load().existing_sources()
            if not sources:
                QMessageBox.information(self, "Scan", "Kein aktiver Quellordner vorhanden. Bitte unter „Pfade“ einen Ordner "
                                        "hinzufügen oder anhaken, oder „Ordner öffnen“ nutzen.")
                return
        if not self.page.confirm_unsaved():
            return
        self.sources = [str(Path(s)) for s in sources]
        self.results = []
        self.page._store_result = None
        self._refresh()
        self._progress = ProgressDialog("PDFs einlesen", self).open()
        cancel = action_button("Abbrechen", ButtonKind.DANGER)
        cancel.clicked.connect(self.cancel_scan)
        self._progress.layout().addWidget(cancel, 0, Qt.AlignRight)
        QApplication.setOverrideCursor(Qt.WaitCursor)
        self._thread = QThread(self)
        self._scan_placeholders = self.checker is not None
        self._worker = ScanWorker([Path(s) for s in sources], self.pipes_enabled(), self._scan_placeholders,
                                  project_store.active(), self.version)
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.progress.connect(self._on_progress)
        self._worker.result.connect(self.results.append)
        self._worker.result.connect(lambda r: paths.protect([r.path]))     # Originale: nur lesen, nie Ausgabeziel
        self._worker.finished.connect(self._on_finished)
        self._thread.start()

    def cancel_scan(self) -> None:
        if self._worker:
            self._worker.cancel()

    def _on_progress(self, i: int, n: int, name: str) -> None:
        if self._progress:
            self._progress.update_progress(100 * i / max(1, n), f"„{name}“ lesen ({i} von {n})")

    def _on_finished(self, cancelled: bool) -> None:
        self._thread.quit()
        self._thread.wait()
        reused = self._worker.reused
        self._thread = self._worker = None
        QApplication.restoreOverrideCursor()
        if self._progress:
            self._progress.close()
            self._progress.deleteLater()
            self._progress = None
        errors = sum(1 for r in self.results if r.error)
        tags = sum(len(r.tags) for r in self.results)
        with progress_task(self, "Tabellen werden geladen", steps=3,
                           message=f"Dateiliste und „Alle Tags“ aufbauen ({len(self.results)} PDFs, {tags} Tags)") as dlg:
            self._table_progress = dlg
            try:
                dlg.update_progress(5)
                self._refresh()
                if self.results:
                    self.page.files.table.selectRow(0)     # laedt Tag-Tabelle und PDF (Schritte 2 und 3)
            finally:
                self._table_progress = None
        self.statusBar().showMessage(f"{'Abgebrochen: ' if cancelled else ''}{len(self.results)} PDF(s), {tags} Tags, "
                                     f"{errors} Fehler"
                                     + (f" – {reused} unverändert aus dem Projekt übernommen" if reused else ""))

    # --- Export / Vorschau / Pfade / Info ------------------------------------------------------------------------
    def export(self, kind: str) -> None:
        if admin_ui.blocked(self, "export"):
            return
        if not self.results:
            QMessageBox.information(self, "Export", "Noch keine PDFs gescannt.")
            return
        name = f"PID_Tags_{paths.file_timestamp()}"
        if kind == "xlsx":
            path = last_paths.save_file(self, "Export Excel", f"{name}.xlsx", "Excel (*.xlsx)", paths.exports_dir())
            if path:
                self.write_export_xlsx(path, admin_config.cut_results(self.active_results()))
        else:
            path = last_paths.save_file(self, "Export CSV (Tags)", f"{name}.csv", "CSV (*.csv)", paths.exports_dir())
            if path:
                results = admin_config.cut_results(self.active_results())
                headers, rows, _style = self.shown_table(results)
                export.write_csv(path, headers, rows)
                export.write_csv(Path(path).with_name(Path(path).stem + "_Dateien.csv"), *self.shown_files(results))
        if path:
            ask_open(self, path)

    # --- Redline ------------------------------------------------------------------------------------------------
    def redline_current(self) -> None:
        """Redline der gewaehlten PDF; bei aktivem Tabellenfilter wird gefragt: nur gefilterte oder alle Tags."""
        if admin_ui.blocked(self, "redline"):
            return
        result = self.page.current_result()
        if result is None:
            QMessageBox.information(self, "Redline-PDF", "Bitte zuerst eine PDF in der Dateiliste wählen.")
            return
        tags = self._choose_tags(result, "Redline-PDF")
        if tags is None:
            return
        tags = admin_config.cut_tags(tags)
        name = f"{result.path.stem}_Redline_{paths.file_timestamp()}.pdf"
        path = last_paths.save_file(self, "Redline-PDF speichern", name, "PDF (*.pdf)", paths.exports_dir())
        if not path:
            return
        try:
            store = self.page.store if self.page._store_result is result else None   # auch ungespeicherte Eintraege
            count = redline.write_redline(result, path, tags, store=store, checker=self.checker,
                                          table=self.table_option(result), monochrome=self.monochrome_output,
                                          **self.redline_multi(result))
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(self, "Redline-PDF", f"Redline-PDF konnte nicht geschrieben werden:\n{exc}")
            return
        total = len(type_filter.apply(result.tags))
        filtered = "" if len(tags) == total else f"\n(Filter aktiv: {len(tags)} von {total} Tags)"
        answer = QMessageBox.question(self, "Redline-PDF", f"Gespeichert:\n{paths.display_path(path)}\n\n{count} "
                                      f"Kommentar(e){filtered}\n\nPDF öffnen?", QMessageBox.Yes | QMessageBox.No)
        if answer == QMessageBox.Yes:
            os.startfile(path)  # noqa: S606

    # --- Multi-Tag-PDF (1.0.55) ------------------------------------------------------------------------------------
    def multitag_pdf(self) -> None:
        """Kommentierte Kopie mit allen doppelten Tags: fuer die gewaehlte oder alle gescannten PDFs."""
        if admin_ui.blocked(self, "multitag"):
            return
        title = "Multi-Tag-PDF"
        if self.links.link is None or not self.links.active(2):
            QMessageBox.information(self, title, "Zuerst eine Excel-Liste importieren und in der Tag-Tabelle per "
                                    "Rechtsklick auf den Spaltenkopf das Datenlink-Feld setzen (Datenlink 2).")
            return
        todo = [r for r in self.active_results() if not r.error]
        current = self.page.current_result()
        if admin_config.status().limit is not None:     # Lizenzgrenze: gekuerzte Kopien ausgeben
            todo = admin_config.cut_results(todo)
            current = next((r for r in todo if current is not None and r.path == current.path), None)
        if not todo:
            QMessageBox.information(self, title, "Noch keine PDFs eingelesen.")
            return
        if current is not None and len(todo) > 1:
            box = QMessageBox(QMessageBox.Question, title, "Für welche PDFs die kommentierte Kopie erzeugen?",
                              parent=self)
            one = box.addButton("Nur gewählte PDF", QMessageBox.AcceptRole)
            every = box.addButton(f"Alle PDFs ({len(todo)})", QMessageBox.AcceptRole)
            box.addButton(QMessageBox.Cancel)
            box.exec()
            choice = msgbox.clicked(box, one, every)
            if choice is None:
                return
            if choice is one:
                todo = [current]
        keep_all = True                                  # eine gewaehlte PDF immer ausgeben
        if len(todo) > 1:
            keep_all = self._ask_all_pdfs(len(todo))
            if keep_all is None:
                return
        stamp_ = paths.file_timestamp()
        if len(todo) == 1:
            path = last_paths.save_file(self, "Multi-Tag-PDF speichern",
                                        f"{todo[0].path.stem}_MultiTag_{stamp_}.pdf", "PDF (*.pdf)", paths.exports_dir())
            if not path:
                return
            targets, folder = [(todo[0], Path(path))], None
        else:
            chosen = last_paths.open_dir(self, "Ordner für die Multi-Tag-PDFs", paths.exports_dir(),
                                         kind=last_paths.EXPORT)
            if not chosen:
                return
            folder = Path(chosen) / f"MultiTag_{stamp_}"
            targets = [(r, folder / f"{r.path.stem}_MultiTag_{stamp_}.pdf") for r in todo]
        try:
            files, count, failed = self.run_multitag(targets, keep_all)
        except OSError as exc:
            QMessageBox.warning(self, title, f"Ausgabe nicht möglich:\n{exc}")
            return
        errors = "\n\nFehler:\n" + "\n".join(failed[:10]) if failed else ""
        if not files:
            QMessageBox.information(self, title, "Nichts zu markieren – keine Datei erzeugt." + errors)
            return
        where = paths.display_path(folder if folder else targets[0][1])
        answer = QMessageBox.question(self, title, f"{files} Datei(en), {count} Fundstelle(n) markiert:\n{where}"
                                      f"{errors}\n\n{'Ordner' if folder else 'PDF'} öffnen?",
                                      QMessageBox.Yes | QMessageBox.No)
        if answer == QMessageBox.Yes:
            open_in_explorer(folder) if folder else os.startfile(targets[0][1])  # noqa: S606

    def _ask_all_pdfs(self, count: int) -> bool | None:
        """Nur PDFs mit Multi-Tags (False) oder alle (True) ausgeben; ``None`` = abgebrochen."""
        box = QMessageBox(QMessageBox.Question, "Multi-Tag-PDF",
                          "Welche PDFs ausgeben?\n\nKorrekte Tags werden in jeder Ausgabe grün umrahmt.", parent=self)
        only = box.addButton("Nur PDFs mit Multi-Tags", QMessageBox.AcceptRole)
        every = box.addButton(f"Alle {count} PDFs", QMessageBox.AcceptRole)
        box.addButton(QMessageBox.Cancel)
        box.exec()
        choice = msgbox.clicked(box, only, every)
        return None if choice is None else choice is every

    def multitag_input(self, result: PdfResult) -> tuple:
        """(Datenlink mit „?“, Dateiwert, Wert je Tag) fuer Multi-Tag-Eintraege - unabhaengig vom Knopf 2TAG."""
        return tables.multitag_input(result, self.links.table, self.links.fields)

    def redline_multi(self, result: PdfResult) -> dict:
        """Angaben fuer Multi-Tags im Redline-PDF (ohne Importliste mit Datenlink 2 nur die gesetzten Positionen)."""
        if not self.links.active(2):
            return {"placed": self.note_positions(result)}
        return {"multi": self.multitag_input(result), "placed": self.note_positions(result)}

    def review_comments(self, result: PdfResult) -> dict:
        """Review-Text der Datenbank-Multi-Tags fuer die Review-Excel."""
        if not self.links.active(2):
            return {}
        link, file_value, value_of = self.multitag_input(result)
        out = multitag.comments(link, result, file_value, value_of)
        for key, remark in list_check.remarks(link, result.tags, file_value, value_of).items():
            out[key] = "; ".join(v for v in (out.get(key, ""), remark) if v)
        return out

    def note_positions(self, result: PdfResult) -> dict:
        return dict((last_paths.get_value(NOTE_POS_KEY, {}) or {}).get(result.name, {}))

    @property
    def monochrome_output(self) -> bool:
        """PDF-Kopien schwarz-weiss ausgeben, solange der Viewer auf „Monochrom“ steht."""
        return self.page.viewer.mono_button.isChecked()

    def table_option(self, result: PdfResult):
        """``False`` ohne Reviewtabelle, sonst die Spalten der Tag-Tabelle wie eingestellt."""
        page = self.page
        if not page.review_table_button.isChecked():
            return False
        columns = self.preview_columns()
        header = page.tags.table
        headers = [page.tags.headers[c] for c in columns]
        widths = [max(30, header.columnWidth(c)) for c in columns]

        def cells() -> dict:
            store = page.store if result is page._store_result else ReviewStore(result.path)
            out: dict = {}
            for row in page.tag_rows_for(result, store):
                if is_na_row(row):
                    continue
                shown = [row[c] if c < len(row) else "" for c in columns]
                if 1 in columns:
                    shown[columns.index(1)] = tag_edit.apply(str(row[1]))     # wie angezeigt
                out.setdefault((row[0], row[1]), shown)
            return out

        return review_table.View(headers, widths, cells)

    def write_multitag(self, result: PdfResult, target: Path, keep_all: bool = False) -> int | None:
        link, file_value, value_of = self.multitag_input(result)
        store = self.page.store if self.page._store_result is result else None       # auch ungespeicherte
        return multitag.write_multitag_pdf(result, target, link, file_value, value_of, store,
                                           placed=self.note_positions(result), table=self.table_option(result),
                                           monochrome=self.monochrome_output, checker=self.checker,
                                           keep_all=keep_all)

    def with_multi_tags(self, results: list[PdfResult]) -> list[PdfResult]:
        """Nur die PDFs mit mindestens einem Multi-Tag. Nicht pruefbare bleiben drin, ihr Fehler erscheint im Lauf."""
        out = []
        with progress_task(self, "Multi-Tags werden gesucht", steps=max(1, len(results))) as dlg:
            for n, result in enumerate(results, start=1):
                dlg.update_progress(100 * (n - 1) / len(results), f"„{result.name}“ ({n} von {len(results)})", n)
                try:
                    link, file_value, value_of = self.multitag_input(result)
                    store = self.page.store if self.page._store_result is result else None
                    if multitag.has_multi_tags(result, link, file_value, value_of, store):
                        out.append(result)
                except Exception:  # noqa: BLE001 - eine Datei darf den Lauf nicht abbrechen
                    out.append(result)
        return out

    def run_multitag(self, targets: list[tuple[PdfResult, Path]], keep_all: bool = False) -> tuple[int, int, list[str]]:
        """Schreibt die Multi-Tag-PDFs. Rueckgabe: (Dateien, Fundstellen, Fehler)."""
        files, count, failed = 0, 0, []
        for _result, target in targets:
            target.parent.mkdir(parents=True, exist_ok=True)
        with progress_task(self, "Multi-Tag-PDF wird erzeugt", steps=max(1, len(targets))) as dlg:
            for n, (result, target) in enumerate(targets, start=1):
                dlg.update_progress(100 * (n - 1) / len(targets), f"„{result.name}“ ({n} von {len(targets)})", n)
                try:
                    found = self.write_multitag(result, target, keep_all)
                except Exception as exc:  # noqa: BLE001 - eine Datei darf den Lauf nicht abbrechen
                    failed.append(f"{result.name}: {exc}")
                    continue
                if found is not None:
                    files += 1
                    count += found
        if len(targets) > 1 and not files:
            try:
                targets[0][1].parent.rmdir()          # leerer Ausgabeordner
            except OSError:
                pass
        return files, count, failed

    def _visible_tags(self, result: PdfResult) -> list:
        proxy = self.page.tags.proxy
        visible = {(proxy.index(r, 0).data(), proxy.index(r, 1).data()) for r in range(proxy.rowCount())}
        return [t for t in type_filter.apply(result.tags) if (t.type, t.tag) in visible]

    def _choose_tags(self, result: PdfResult, title: str) -> list | None:
        """Tags fuer Redline/Review-Excel. Ist ein Filter aktiv (z. B. "Nur doppelte"), fragen: nur gefilterte oder alle.
        ``None`` = abgebrochen."""
        visible = self._visible_tags(result)
        total = type_filter.apply(result.tags)
        if len(visible) == len(total):
            return visible
        box = QMessageBox(QMessageBox.Question, title,
                          i18n.tr(f"In der Tag-Tabelle ist ein Filter aktiv: {len(visible)} von {len(total)} Tags "
                                  "sichtbar")
                          + (i18n.tr(" (Nur doppelte)") if self.page.dup_button.isChecked() else "")
                          + (i18n.tr(" (Nur Abweichungen)") if self.page.fault_button.isChecked() else "")
                          + ".\n\n" + i18n.tr("Welche Tags ausgeben?"),
                          parent=self)
        only = box.addButton(f"Nur gefilterte ({len(visible)})", QMessageBox.AcceptRole)
        every = box.addButton(f"Alle Tags ({len(total)})", QMessageBox.AcceptRole)
        box.addButton(QMessageBox.Cancel)
        box.setDefaultButton(every)
        box.exec()
        choice = msgbox.clicked(box, only, every)
        if choice is only:
            return visible
        if choice is every:
            return list(total)
        return None

    def review_excel_current(self) -> None:
        """Review-Excel der gewaehlten PDF (sichtbare Tags): Pos.-Nr., Review-Kommentar, Pruefstatus, Bemerkung."""
        if admin_ui.blocked(self, "review_xlsx"):
            return
        result = self.page.current_result()
        if result is None:
            QMessageBox.information(self, "Review-Excel", "Bitte zuerst eine PDF in der Dateiliste wählen.")
            return
        tags = self._choose_tags(result, "Review-Excel")
        if tags is None:
            return
        tags = admin_config.cut_tags(tags)
        self.page.save_review()                         # gespeicherte Review-Eintraege kommen in die Excel
        name = f"{result.path.stem}_Review_{paths.file_timestamp()}.xlsx"
        path = last_paths.save_file(self, "Review-Excel speichern", name, "Excel (*.xlsx)", paths.exports_dir())
        if not path:
            return
        try:
            review.write_review_xlsx(path, [result], {result.path: tags}, checker=self.checker,
                                     multi=self.review_comments)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(self, "Review-Excel", f"Review-Excel konnte nicht geschrieben werden:\n{exc}")
            return
        answer = QMessageBox.question(self, "Review-Excel", f"Gespeichert:\n{paths.display_path(path)}\n\n"
                                      "Datei öffnen?", QMessageBox.Yes | QMessageBox.No)
        if answer == QMessageBox.Yes:
            os.startfile(path)  # noqa: S606

    def marked_results(self) -> list[PdfResult]:
        """In der Dateiliste markierte PDFs (Mehrfachauswahl), in Tabellenreihenfolge."""
        table = self.page.files
        rows = sorted({i.row() for i in table.table.selectionModel().selectedIndexes()})   # jede markierte Zelle
        return [r for r in (self.result_at(table.source_row(table.proxy.index(row, 0))) for row in rows) if r]

    def review(self) -> None:
        """Review / Audit einzeln oder im Bulk: Redline-PDF, Excel je PDF, Gesamt-Excel."""
        if admin_ui.blocked(self, "review"):
            return
        if not self.results:
            QMessageBox.information(self, "Review", "Noch keine PDFs eingelesen (Quellordner scannen, Ordner oder "
                                    "Dateien öffnen).")
            return
        marked = self.active_results(self.marked_results())
        every = self.active_results()
        if not every:
            QMessageBox.information(self, "Review", "Keine PDF ist zum Prüfen angehakt bzw. vom Namensfilter angezeigt.")
            return
        dlg = ReviewDialog(len(marked), len(every), self, linked=self.links.active(2),
                           group_names=lambda by, only: set(self._bulk_groups(
                               [r for r in (marked if only else every) if not r.error], by).values()))
        if dlg.exec() != ReviewDialog.Accepted:
            return
        self.run_review(marked if dlg.options().only_marked else every, dlg.options())

    def run_review(self, results: list[PdfResult], opts) -> Path | None:
        todo = admin_config.cut_results([r for r in results if not r.error])
        if not todo:
            return None
        checked = len(todo)
        filtered = opts.only_multi_all and self.links.active(2)
        if filtered:
            todo = self.with_multi_tags(todo)
            if not todo:
                QMessageBox.information(self, "Review / Audit", f"{checked} PDF(s) geprüft: keine mit Multi-Tags.\n"
                                        "Es wurde keine Datei erzeugt.")
                return None
        with_multi = bool(opts.multitag_in) and self.links.active(2)
        stores = opts.stores(with_multi)
        if (opts.autofill or bulk_layout.WPO in stores) and not self.page.confirm_unsaved():
            return None
        if opts.autofill:
            self._bulk_autofill(todo)
        grouped = {by: self._bulk_groups(todo, by) for by in (bulk_layout.WPO, bulk_layout.AUTHOR) if by in stores}
        stems = bulk_layout.unique_stems(r.path for r in todo)
        stamp_ = paths.file_timestamp()
        folder = Path(opts.folder) / (f"Review_{stamp_}" if opts.subfolder else "")
        folder.mkdir(parents=True, exist_ok=True)
        written: dict = {}                                   # {Ablage: Dateien}

        def deliver(r: PdfResult, chosen: tuple, kind: str, suffix: str, write) -> tuple:
            """Einmal erzeugen, in jede Ablage legen: ``<Ablage>[/<Name>]/<Art>/<PDF><suffix>``."""
            names = {by: group[r.path] for by, group in grouped.items()}
            places = bulk_layout.folders(chosen, names, kind)
            targets = [folder / sub / f"{stems[r.path]}{suffix}" for _store, sub in places]
            value, copies = bulk_layout.deliver(lambda target: write(r, target), targets, folder)
            for (store, _sub), file in zip(places, copies):
                written.setdefault(store, []).append(file)
            return value, len(copies)

        kinds = [k for k in (
            (bool(opts.redline_in), "Redline", opts.redline_in, bulk_layout.REDLINE, f"_Redline_{stamp_}.pdf",
             lambda r, target: redline.write_redline(r, target, checker=self.checker, table=self.table_option(r),
                                                     monochrome=self.monochrome_output, **self.redline_multi(r))),
            (with_multi, "Multi-Tag-PDF", opts.multitag_in, bulk_layout.MULTITAG, f"_MultiTag_{stamp_}.pdf",
             lambda r, target: self.write_multitag(r, target, keep_all=not opts.multi_only)),
            (opts.excel_each, "Review-Excel", stores, bulk_layout.EXCEL, f"_Review_{stamp_}.xlsx",
             lambda r, target: review.write_review_xlsx(target, [r], checker=self.checker,
                                                        multi=self.review_comments))) if k[0]]
        steps = len(todo) * len(kinds) + int(opts.excel_total)
        done, failed, comments, files = 0, [], 0, 0
        dlg = ProgressDialog("Review / Audit", self).open()
        QApplication.setOverrideCursor(Qt.WaitCursor)

        def tick(text: str) -> None:
            nonlocal done
            done += 1
            dlg.update_progress(100 * done / max(1, steps), text)

        try:
            for i, result in enumerate(todo, start=1):
                label = f"„{result.name}“ ({i} von {len(todo)})"
                for _on, kind, chosen, sub, suffix, write in kinds:
                    try:
                        value, count = deliver(result, chosen, sub, suffix, write)
                        files += count
                        comments += value if isinstance(value, int) else 0
                    except Exception as exc:  # noqa: BLE001 - eine Datei darf den Lauf nicht abbrechen
                        failed.append(f"{result.name} ({kind}): {exc}")
                    tick(f"{kind}: {label}")
            if opts.excel_total:
                try:
                    review.write_review_xlsx(folder / f"PID_Review_gesamt_{stamp_}.xlsx", todo,
                                             checker=self.checker, multi=self.review_comments)
                    files += 1
                except Exception as exc:  # noqa: BLE001
                    failed.append(f"Gesamt-Excel: {exc}")
                tick("Gesamt-Excel")
        finally:
            QApplication.restoreOverrideCursor()
            dlg.close()
            dlg.deleteLater()
        dups = sum(1 for r in todo for t in type_filter.apply(r.tags) if t.duplicate)
        text = (i18n.tr(f"{checked} PDF(s) geprüft, ")
                + (i18n.tr(f"davon {len(todo)} mit Multi-Tags, ") if filtered else "")
                + i18n.tr(f"{files} Datei(en) erzeugt")
                + (i18n.tr(f", {comments} Kommentare") if opts.redline_in or with_multi else "")
                + i18n.tr(f"\nDoppelte Tags: {dups}\nOrdner: {folder}"))
        for store in bulk_layout.STORES:                     # je Ablage: Ordner und Dateien
            found = written.get(store)
            if not found:
                continue
            parts = [i18n.tr(f"{len(found)} Datei(en)")]
            if store != bulk_layout.PROJECT:
                parts.insert(0, i18n.tr(f"{len({f.parent.parent for f in found})} Ordner"))
            text += f"\n{store}\\  " + " · ".join(parts)
        if failed:
            text += "\n\nFehler:\n" + "\n".join(failed[:10])
        self.statusBar().showMessage(f"Review: {len(todo)} PDF(s), {files} Datei(en) – {folder}")
        answer = QMessageBox.question(self, "Review / Audit", text + "\n\nOrdner öffnen?",
                                      QMessageBox.Yes | QMessageBox.No)
        if answer == QMessageBox.Yes:
            open_in_explorer(folder)
        return folder

    def _bulk_store(self, result: PdfResult) -> ReviewStore:
        current = result is self.page._store_result and self.page.store is not None
        return self.page.store if current else ReviewStore(result.path)

    def _bulk_autofill(self, results: list[PdfResult]) -> None:
        """„Autofill OK“ auf alle PDFs anwenden und speichern."""
        for result in results:
            store = self._bulk_store(result)
            checker = list_check.bind(self.checker, result)
            for t in store.visible(result.tags):
                status = checker.columns(t.type, t.tag, t.count)[0] if checker else ""
                store.autofill_ok(t.type, t.tag, result.checked, status)
            if store.dirty:
                store.save()
        self.page._only_duplicates()
        self.page._store_changed()

    def _bulk_groups(self, results: list[PdfResult], by: str) -> dict:
        """``{PDF-Pfad: Ordnername}`` nach WPO (haeufigster Wert, sonst „Checked“) bzw. Ersteller; aendert nichts."""
        groups = {}
        for result in results:
            if by == bulk_layout.WPO:
                store = self._bulk_store(result)
                name = bulk_layout.wpo_name((store.values(t.type, t.tag)[FIELDS.index("WPO")]
                                             for t in store.visible(result.tags)), result.checked)
            else:
                name = result.author_display
            groups[result.path] = bulk_layout.safe_name(name, f"ohne_{by}")
        return groups

    def preview_columns(self) -> list[int]:
        """Spalten der Tag-Tabelle wie vom Nutzer eingestellt: sichtbare, in angezeigter Reihenfolge."""
        view = self.page.tags.table
        header = view.horizontalHeader()
        count = len(self.page.tags.headers)
        order = [header.logicalIndex(v) for v in range(header.count())]
        return [c for c in order if 0 <= c < count and not view.isColumnHidden(c)]

    def shown_table(self, results: list) -> tuple[list[str], list[list], dict]:
        """Tags der PDFs genau wie in der Tag-Tabelle (1.1.0): sichtbare Spalten in angezeigter Reihenfolge, Texte,
        Farben, Fettschrift und Breiten; ohne „Nicht relevant“. Rueckgabe: Kopf, Zeilen, Aussehen fuer ``apply_style``."""
        page = self.page
        cols = self.preview_columns()
        headers = ["PDF", "Zeichnungsnr."] + [page.tags.headers[c] for c in cols]
        rows, cells, bold = [], {}, set()
        for result in results:
            store = page.store if result is page._store_result else ReviewStore(result.path)  # auch ungespeicherte
            model = ReviewModel(page.tags.headers, page.tag_rows_for(result, store), 2, store=store,
                                first_field=FIRST_FIELD, multi_note=lambda row, r=result: page.multi_note(row, r))
            for r in range(model.rowCount()):
                if model.is_dismissed(r):
                    continue
                line = [result.name, result.drawing_no]
                for out, c in enumerate(cols, start=2):
                    index = model.index(r, c)
                    line.append(index.data(Qt.DisplayRole))
                    fill, font = index.data(Qt.BackgroundRole), index.data(Qt.ForegroundRole)
                    fill = fill.color().name()[1:].upper() if fill is not None else None
                    font = font.color().name()[1:].upper() if font is not None else None
                    if fill or font:
                        cells[len(rows), out] = (fill, font, "")
                    face = index.data(Qt.FontRole)
                    if face is not None and face.bold():
                        bold.add((len(rows), out))
                rows.append(line)
        view = page.tags.table
        style = {"header_fill": QColor(appearance.header_color()).name()[1:].upper(), "header_font": "FFFFFF",
                 "widths": [180, 200] + [view.columnWidth(c) for c in cols], "cells": cells, "bold": bold}
        return data_link.unique_names(headers), rows, style

    def shown_files(self, results: list) -> tuple[list[str], list[list]]:
        """Dateiliste mit den dort sichtbaren Spalten."""
        view = self.page.files.table
        header = view.horizontalHeader()
        names = self.page.files.headers
        cols = [c for c in (header.logicalIndex(v) for v in range(header.count()))
                if 0 <= c < len(names) and names[c] in FILE_COLS and not view.isColumnHidden(c)]
        full = [tables.file_row(r) for r in export.file_rows(results)]
        return ([names[c] for c in cols],
                [[row[FILE_COLS.index(names[c])] for c in cols] for row in full])

    def write_export_xlsx(self, path, results: list) -> None:
        """Menueband „Export Excel“: Blaetter „Tags“ und „Dateien“ wie die Tabellen eingestellt sind."""
        from openpyxl import Workbook

        from ..core.xlsx import write_table
        wb, used = Workbook(), set()
        ws = wb.active
        ws.title = "Tags"
        headers, rows, style = self.shown_table(results)
        write_table(ws, headers, rows, "Tags", used)
        apply_style(ws, style)
        write_table(wb.create_sheet("Dateien"), *self.shown_files(results), "Dateien", used)
        wb.save(path)

    def preview_table(self, progress=None) -> tuple[list[str], list[list]]:
        """Kopf und Zeilen der Tabellen-Vorschau: PDF, Zeichnungsnr. + Spalten der Tag-Tabelle (ohne X/Y)."""
        page = self.page                           # Kopf der Tag-Tabelle ist aktuell (jede Aenderung fuellt sie neu)
        cols = self.preview_columns()
        headers = ["PDF", "Zeichnungsnr."] + [page.tags.headers[c] for c in cols]
        rows = []
        for n, result in enumerate(self.active_results(), start=1):
            store = page.store if result is page._store_result else ReviewStore(result.path)  # auch ungespeicherte
            for row in page.tag_rows_for(result, store):
                if not is_na_row(row) and row[FIRST_FIELD] == REVIEW_DISMISSED:
                    continue
                rows.append([result.name, result.drawing_no, *(row[c] if c < len(row) else "" for c in cols)])
            if progress is not None and n % 25 == 0:
                progress(n)
        return headers, rows

    def show_table_preview(self) -> None:
        """Tabellen-Vorschau als Blatt (1.0.40, vorher Dialog mit festen Spalten und X/Y)."""
        if admin_ui.blocked(self, "export"):
            return
        if not self.results:
            QMessageBox.information(self, "Tabellen-Vorschau", "Noch keine PDFs eingelesen.")
            return
        total = len(self.results)
        with progress_task(self, "Tabellen-Vorschau wird erzeugt", steps=2,
                           message=f"Tags aller PDFs mit den Spalten der Tag-Tabelle ({total} PDFs)") as dlg:
            headers, rows = self.preview_table(
                lambda n: dlg.update_progress(min(90, round(n * 90 / total)), f"PDF {n} von {total}", 1))
            dlg.update_progress(95, f"Tabelle anzeigen ({len(rows)} Zeilen)", 2)
            self.preview_page.tags.headers = headers
            self.preview_page.tags.set_rows(rows)
            self.preview_page.set_band(f"{total} PDFs · {len(rows)} Zeilen · {len(headers)} Spalten")
        if self.tabs.indexOf(self.preview_page) < 0:
            self.tabs.addTab(self.preview_page, "Tabellen-Vorschau")
        self.tabs.setCurrentWidget(self.preview_page)

    def edit_paths(self) -> None:
        if admin_ui.blocked(self, "settings"):
            return
        PathsDialog(self).exec()

    # --- Projektmodus ---------------------------------------------------------------------------------------------
    def project_label(self) -> str:
        if self.checker is not None and self.project is not None:
            return self.project.name
        return i18n.tr("Standard (ohne Projektdefinitionen)")

    def _restore_project(self) -> None:
        """Projektmodus und Projekt vom letzten Mal (config/state.json); fehlt die Datei, startet der Standardmodus."""
        path = str(last_paths.get_value(PROJECT_DB_KEY, "") or "")
        if path and project_store.locate(path).is_file():
            try:
                self.project = ProjectDB(project_store.locate(path))
            except Exception:  # noqa: BLE001 - defekte Datenbank: Standardmodus
                self.project = None
        project_store.activate(self.project.path if self.project else None)
        self._set_mode(bool(last_paths.get_value(PROJECT_MODE_KEY, False)) and self.project is not None, quiet=True)

    def toggle_project_mode(self) -> None:
        """Menueband: Projektmodus ein/aus. Ohne Projekt wird zuerst eines gewaehlt (uebernehmen, oeffnen, anlegen)."""
        if admin_ui.blocked(self, "project"):
            return
        on = self.ribbon.buttons["project_mode"].isChecked()
        if on and self.project is None:
            if not self._choose_project():
                self._set_mode(False, quiet=True)
            return
        self._set_mode(on)

    def _choose_project(self) -> bool:
        """Projekt waehlen und Projektmodus einschalten. False = abgebrochen."""
        box = QMessageBox(QMessageBox.Question, "Projektmodus",
                          "Für den Projektmodus ist noch kein Projekt gewählt.\n\nProjektdefinitionen aus "
                          "P3D Tag Compliance übernehmen, ein vorhandenes Projekt öffnen oder ein neues anlegen?",
                          parent=self)
        take = box.addButton("Aus Tag Compliance …", QMessageBox.AcceptRole)
        open_ = box.addButton("Projekt öffnen …", QMessageBox.AcceptRole)
        new = box.addButton("Neues Projekt …", QMessageBox.AcceptRole)
        box.addButton("Abbrechen", QMessageBox.RejectRole)
        box.setDefaultButton(take)
        box.exec()
        action = {take: project_dialog.import_project, open_: project_dialog.open_project,
                  new: project_dialog.new_project}.get(msgbox.clicked(box, take, open_, new))
        path = action(self) if action else None
        return bool(path) and self.activate_project(path)

    def activate_project(self, path) -> bool:
        """Projekt-Datenbank oeffnen, merken und den Projektmodus einschalten. Beim Wechsel werden die Einstellungen
        im bisherigen Projekt gespeichert und die des neuen geladen; Reviews kommen aus dem neuen Projekt."""
        previous = self.project
        switched = previous is None or not paths.same_path(previous.path, path)
        if switched and previous is not None:
            if not self.page.confirm_unsaved():
                return False
            self.autosave_project()
        try:
            db = ProjectDB(path)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(self, "Projekt", f"Projekt konnte nicht geöffnet werden:\n{exc}")
            return False
        if self.project is not None:
            self.project.close()
        self.project = db
        last_paths.set_value(PROJECT_DB_KEY, str(db.path))
        project_store.activate(db.path)
        if switched and self.page._store_result is not None:
            self.page.store = ReviewStore(self.page._store_result.path)
        self._set_mode(True)
        if switched:
            # ohne bisheriges Projekt wuerden die aktuellen Einstellungen sonst ohne Rueckfrage verschwinden
            self.load_project_settings(ask=previous is None)
            self._settings_stamp = None
            self.autosave_project()
            if self.page.auto_autofill():
                self.page._only_duplicates()
                self.page._store_changed()
        return True

    def autosave_project(self) -> None:
        """Einstellungen samt Importtabelle im aktuellen Projekt speichern, wenn sich eine Datei geaendert hat."""
        if self.project is None:
            return
        config = paths.config_dir()
        files = [config / n for n in (*project_settings.FILES, project_settings.STATE_FILE)]
        stamp = (str(self.project.path), tuple(f.stat().st_mtime_ns if f.is_file() else 0 for f in files))
        if stamp == getattr(self, "_settings_stamp", None):
            return
        try:
            project_settings.autosave(self.project, config, self.version)
        except Exception as exc:  # noqa: BLE001 - gesperrt oder schreibgeschuetzt: beim naechsten Mal erneut
            self.statusBar().showMessage(f"Projekt konnte nicht automatisch gespeichert werden: {exc}", 10000)
            return
        self._settings_stamp = stamp

    def _set_mode(self, on: bool, quiet: bool = False) -> None:
        """Projektmodus setzen (an nur mit Projekt) und Tabellen, Viewer-Rahmen und Kopfband neu aufbauen."""
        on = bool(on and self.project is not None)
        if on and not quiet:                        # selbst eingeschaltet: Pruefspalten zeigen
            self.reveal_columns(self.page.tags.table, (CHECK_COL, CHECK_COL + 1))
            self.reveal_columns(self.all_page.tags.table, (ALL_CHECK_COL, ALL_CHECK_COL + 1))
        self.checker = (list_check.ListChecker(self.project.checker(), lambda: (self.links.link, self.links.fields))
                        if on else None)
        self.ribbon.buttons["project_mode"].setChecked(on)
        self.ribbon.set_text("project_mode", "Projekt-\nmodus: an" if on else "Projekt-\nmodus: aus")
        # Symbol gruen, solange der Projektmodus an ist (Kit-Farbe ``ok``, Nutzervorgabe 2026-11-21)
        self.ribbon.buttons["project_mode"].setIcon(icons.glyph_icon("project_mode", LIGHT.ok, 32) if on
                                                    else icons.ribbon_icon("project_mode", 32))
        self.ribbon.set_enabled("deviations", on)
        self.page.fault_button.setEnabled(on)
        if not on:
            self.page.fault_button.setChecked(False)
        last_paths.set_value(PROJECT_MODE_KEY, on)
        if self.results and self.sources and on != self._scan_placeholders and self._thread is None:
            self.scan(list(self.sources))           # Platzhalter-Tags (X/?) gibt es nur im Projektmodus: neu einlesen
        else:
            self._refresh_tags()
            if self.page._store_result is not None:
                self.page._only_duplicates()
            self.page.show_status()
        if not quiet and self._thread is None:
            missing = f" – Tag-Strukturen fehlen: {', '.join(self.checker.missing)}" if on and self.checker.missing else ""
            self.statusBar().showMessage(f"Projektmodus an: {self.project.name}{missing}" if on else
                                         "Projektmodus aus: Standard ohne Projektdefinitionen", 10000)

    def _tag_edit_changed(self) -> None:
        """Zeichen-Ersetzung im Tag geaendert: Tabellen, Pruefung und Viewer-Rahmen neu aufbauen, Kopf neu zeichnen."""
        self._refresh_tags()
        if self.page._store_result is not None:
            self.page._only_duplicates()
        self.page.show_status()
        self.page.tags.table.horizontalHeader().viewport().update()

    def sync_columns(self, table, columns, on: bool) -> None:
        """Spalten eines abgeschalteten Bereichs ausblenden. Wieder gezeigt wird nur, was die App selbst ausgeblendet
        hat - vom Nutzer ausgeblendete Spalten bleiben ausgeblendet (1.1.0)."""
        hidden = self.__dict__.setdefault("_app_hidden", set())
        for c in columns:
            if not on and not table.isColumnHidden(c):
                table.setColumnHidden(c, True)
                hidden.add((table, c))
            elif on and (table, c) in hidden:
                table.setColumnHidden(c, False)
                hidden.discard((table, c))

    def reveal_columns(self, table, columns) -> None:
        """Beim Einschalten durch den Nutzer: diese Spalten wieder zeigen (``sync_columns``)."""
        self.__dict__.setdefault("_app_hidden", set()).update((table, c) for c in columns)

    def apply_project_columns(self) -> None:
        """Pruefspalten nur im Projektmodus zeigen; im Standardmodus ausgeblendet (Tabellen wie bisher). Zusaetzlich
        verzoegert, weil das Kit die gemerkte Tabellenansicht nach jedem neuen Modell verzoegert wiederherstellt."""
        def apply() -> None:
            on = self.checker is not None
            for table, first in ((self.page.tags.table, CHECK_COL), (self.all_page.tags.table, ALL_CHECK_COL)):
                self.sync_columns(table, (first, first + 1), on)
            self.page.apply_scan_columns()           # Schriftfeld-Spalten ("Aus PDF-Scan übernehmen")
        apply()
        QTimer.singleShot(0, apply)

    def _fill_project_menu(self) -> None:
        m = self.project_menu
        m.clear()
        m.addAction("Aus Tag Compliance übernehmen …", lambda: self._pick(project_dialog.import_project))
        m.addAction("Projekt öffnen …", lambda: self._pick(project_dialog.open_project))
        m.addAction("Neues Projekt …", self.new_project)
        save = m.addAction("Projekt speichern (mit allen Einstellungen)", self.save_project)
        save.setEnabled(self.project is not None)
        save_as = m.addAction("Projekt speichern unter …", self.save_project_as)
        save_as.setEnabled(self.project is not None)
        m.addSeparator()
        current = self.project.path if self.project else None
        found = sorted(paths.projects_dir().glob("*.db"), key=lambda f: f.name.casefold())
        for f in found:
            action = m.addAction(f.stem, lambda f=f: self.activate_project(f))
            action.setCheckable(True)
            action.setChecked(current is not None and paths.same_path(f, current))
            action.setProperty("i18n_skip", True)
        if not found:
            m.addAction("(noch keine Projekte)").setEnabled(False)
        m.addSeparator()
        m.addAction("Projektordner öffnen", lambda: open_in_explorer(paths.projects_dir()))

    def _pick(self, action) -> None:
        path = action(self)
        if path:
            self.activate_project(path)

    # --- Projekt mit allen Einstellungen (1.0.37) --------------------------------------------------------------------
    def new_project(self) -> None:
        """Neues Projekt; es startet mit den aktuellen Einstellungen (Quellordner, Importtabelle, Datenlinks,
        Tabellenansichten …) und speichert sie automatisch."""
        path = project_dialog.new_project(self)
        if path:
            self.activate_project(path)

    def save_project(self) -> bool:
        if self.project is None:
            return False
        try:
            project_settings.save_to_project(self.project, paths.config_dir(), self.version)
        except Exception as exc:  # noqa: BLE001 - Datenbank schreibgeschuetzt o. ae.
            QMessageBox.warning(self, "Projekt speichern", f"Das Projekt ließ sich nicht speichern:\n{exc}")
            return False
        self.statusBar().showMessage(f"Projekt „{self.project.name}“ mit allen Einstellungen gespeichert.", 8000)
        return True

    def save_project_as(self) -> None:
        """Projekt (Definitionen und Einstellungen) unter neuem Namen speichern und weiterarbeiten."""
        if self.project is None:
            return
        name = project_dialog._ask_name(self, "Projekt speichern unter", self.project.name + " Kopie")
        target = project_dialog._target(self, name) if name else None
        if target is None:
            return
        self.save_project()
        import sqlite3
        dst = sqlite3.connect(str(target))
        try:
            self.project.con.backup(dst)
        finally:
            dst.close()
        if self.activate_project(target):
            self.project.set_meta("name", name)
            self.statusBar().showMessage(f"Projekt gespeichert unter „{name}“: {target}", 8000)

    def load_project_settings(self, ask: bool = True) -> bool:
        """Gespeicherte Einstellungen des aktuellen Projekts herstellen und die Oberflaeche neu aufbauen."""
        bundle = project_settings.load_from_project(self.project) if self.project is not None else None
        if bundle is None:
            return False
        if ask and QMessageBox.question(
                self, "Projekt laden", f"Das Projekt „{self.project.name}“ hat gespeicherte Einstellungen "
                f"(Stand {bundle.get('saved', '–')}).\nEinstellungen laden? Die aktuellen Einstellungen werden "
                "ersetzt. Bei „Nein“ übernimmt das Projekt die aktuellen Einstellungen.") != QMessageBox.Yes:
            return False
        before = paths.PathSettings.load().existing_sources()
        project_settings.apply(paths.config_dir(), bundle)
        self._apply_loaded_settings()
        after = paths.PathSettings.load().existing_sources()
        self.statusBar().showMessage(f"Einstellungen des Projekts „{self.project.name}“ geladen.", 8000)
        if after and [str(Path(s)) for s in after] != [str(Path(s)) for s in before] and \
                QMessageBox.question(self, "Projekt laden", "Das Projekt hat andere Quellordner.\n"
                                     "Jetzt einlesen?\n\n" + "\n".join(map(str, after))) == QMessageBox.Yes:
            self.scan(None)
        return True

    def _apply_loaded_settings(self) -> None:
        from .data_link_ui import load_fields
        from ..core.data_link import ImportTable
        self.links.table = ImportTable.load(paths.config_dir())
        self.links.fields = load_fields()
        self.links._build()
        self._show_pipes(bool(last_paths.get_value(PIPES_KEY, False)))
        self.layer_action.setChecked(redline.review_layer_enabled())
        self.page.scan_button.setChecked(bool(last_paths.get_value(SCAN_KEY, False)))
        self.page._load_autofill_state()
        self._relink()
        tag_edit_ui.load()
        self._tag_edit_changed()
        tables = table_profiles.stored_layouts(table_profiles.read_json(table_views.store().path))
        for key, view in table_profiles.live_views():
            if key in tables:
                apply_table_layout(view, tables[key])

    def edit_project_definitions(self) -> None:
        """Verwaltung der Projektdefinitionen; nach Aenderungen wird die Pruefung neu aufgebaut."""
        if admin_ui.blocked(self, "project"):
            return
        if self.project is None and not self._choose_project():
            return
        dlg = project_dialog.ProjectDefinitionsDialog(self.project, self)
        dlg.exec()
        if dlg.changed:
            self._set_mode(self.checker is not None, quiet=True)
            self.statusBar().showMessage("Projektdefinitionen gespeichert – Prüfung aktualisiert.", 8000)

    # --- Sprache --------------------------------------------------------------------------------------------------
    def _mark_language(self) -> None:
        current = i18n.language()
        for action in self.lang_menu.actions():
            action.setChecked(action.data() == current)

    def set_language(self, code: str) -> None:
        """Oberflaechensprache sofort fuer alle offenen Fenster wechseln (gemerkt je Benutzer in config/state.json).
        Tabellenkoepfe, Zaehler, Blattkopf und Seitenanzeige werden neu gesetzt, weil der Code sie dynamisch schreibt."""
        i18n.set_language(code)
        self._mark_language()
        for table in (self.page.files, self.page.tags, self.all_page.tags):
            model = table.proxy.sourceModel()
            if model is not None and model.columnCount():
                model.headerDataChanged.emit(Qt.Horizontal, 0, model.columnCount() - 1)
            header = table.table.horizontalHeader()
            if hasattr(header, "bind_model"):
                header.bind_model()
                mark_active_filters(header)                 # deutsche Filter-Tooltips neu setzen ...
            i18n.translate_widget(table, code)              # ... und in die gewaehlte Sprache uebersetzen
            table._count()
        self.page._store_changed()
        self._update_bands()
        self.page.viewer._page_changed(self.page.preview.page, self.page.preview.page_count())

    # --- Web-Version ---------------------------------------------------------------------------------------------
    web_dialog_buttons: dict = {}                        # Knoepfe des offenen Admin-Dialogs (Reiter "Web-Server")

    def _web_button(self, on: bool) -> None:
        """Laufender Server: Admin-Symbol im Menueband gruen; im Admin-Dialog Knopf "an"."""
        self.ribbon.buttons["admin"].setIcon(icons.glyph_icon("connect", LIGHT.ok, 32) if on
                                             else icons.ribbon_icon("settings", 32))
        button = self.web_dialog_buttons.get("web_server")
        if button is not None:
            button.setChecked(on)
            button.setText(i18n.tr("Web-Server\nan" if on else "Web-Server\naus"))
            button.setIcon(icons.glyph_icon("connect", LIGHT.ok, 32) if on else icons.ribbon_icon("connect", 32))

    def _https_button(self, on: bool) -> None:
        button = self.web_dialog_buttons.get("web_https")
        if button is not None:
            button.setChecked(on)
            button.setText(i18n.tr("HTTPS\nan" if on else "HTTPS\naus"))

    def refresh_web_buttons(self) -> None:
        self._web_button(hasattr(self, "_web") and self._web.own_running)
        self._https_button(web_control.https_wanted())

    def toggle_https(self) -> None:
        on = not web_control.https_wanted()
        web_control.set_https(on)
        self._https_button(on)
        if hasattr(self, "_web") and self._web.own_running:      # laufenden eigenen Server neu starten
            self._web.stop()
            self.toggle_web_server()
        else:
            self.statusBar().showMessage(f"Der Web-Server startet mit {'https' if on else 'http'}://", 6000)

    def toggle_web_server(self) -> None:
        if admin_ui.blocked(self, "web"):
            return
        if not hasattr(self, "_web"):
            self._web = web_control.WebServerControl()
        if self._web.own_running:
            self._web.stop()
            self._web_button(False)
            self.statusBar().showMessage("Web-Server beendet.", 6000)
            return
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            self._web.https = web_control.https_wanted()
            result = self._web.start()
        finally:
            QApplication.restoreOverrideCursor()
        if result not in ("started", "external"):
            self._web_button(False)
            QMessageBox.warning(self, "Web-Server", result)
            return
        self._web_button(result == "started")
        urls = "\n".join(web_control.addresses(self._web.port, self._web.scheme))
        note = ""
        if self._web.scheme == "https":
            from ..web import tls
            note = (f"\n\nHTTPS-Zertifikat: {tls.folder()}\nBei einem selbstsignierten Zertifikat warnt der "
                    "Browser, bis ihm vertraut wird.")
        intro = ("Der Web-Server läuft." if result == "started" else
                 f"Auf Port {self._web.port} läuft bereits ein Web-Server (z. B. aus dem Launcher oder "
                 "start_web_server.bat) – er wird genutzt.")
        QMessageBox.information(self, "Web-Server", f"{intro}\n\nAdressen für Kollegen im Firmennetz:\n{urls}{note}\n\n"
                                "Quellordner: Einstellungen › Pfade dieses PCs. Der Server läuft, bis du ihn hier "
                                "ausschaltest oder die App schließt.")

    def create_offline_report(self) -> None:
        """Variante 1: Offline-HTML-Bericht der markierten (sonst aller) PDFs (``web/report.py``)."""
        if admin_ui.blocked(self, "web"):
            return
        from PySide6.QtWidgets import QFileDialog, QProgressDialog

        from ..web import report
        results = admin_config.cut_results(
            [r for r in self.active_results(self.marked_results() or None) if not r.error])
        if not results:
            QMessageBox.information(self, "Offline-Bericht", "Noch keine PDFs eingelesen.")
            return
        mb = report.estimate_mb(results)
        if mb > 150 and QMessageBox.question(
                self, "Offline-Bericht", f"{len(results)} PDFs ergeben etwa {mb:.0f} MB (ohne Redline). "
                "Trotzdem erstellen?\n\nTipp: nur die benötigten PDFs markieren.") != QMessageBox.Yes:
            return
        start = paths.exports_dir() / f"PDF_Reader_Bericht_{paths.file_timestamp()}.html"
        target, _ = QFileDialog.getSaveFileName(self, i18n.tr("Offline-Bericht speichern"), str(start), "HTML (*.html)")
        if not target:
            return
        target = paths.ensure_timestamp(target)
        dlg = QProgressDialog(i18n.tr("Offline-Bericht wird erstellt …"), i18n.tr("Abbrechen"), 0, len(results),
                              self)
        dlg.setWindowTitle("Offline-Bericht")
        dlg.setMinimumDuration(0)

        def progress(i: int, n: int, name: str) -> bool:
            dlg.setValue(i - 1)
            dlg.setLabelText(f"{i} / {n}: {name}")
            QApplication.processEvents()
            return dlg.wasCanceled()

        try:
            out = report.write_report(results, target, progress=progress, title=Path(target).stem)
        except Exception as exc:  # noqa: BLE001
            dlg.close()
            QMessageBox.warning(self, "Offline-Bericht", f"Bericht konnte nicht erstellt werden:\n{exc}")
            return
        dlg.close()
        if QMessageBox.question(self, "Offline-Bericht", f"Gespeichert ({out.stat().st_size / 1e6:.1f} MB):\n{out}\n\n"
                                "Jetzt im Browser öffnen?") == QMessageBox.Yes:
            os.startfile(str(out))  # noqa: S606

    def open_web_version(self) -> None:
        if admin_ui.blocked(self, "web"):
            return
        if not hasattr(self, "_web"):
            self._web = web_control.WebServerControl()
        if not web_control.port_open(self._web.port):
            self.toggle_web_server()
        if web_control.port_open(self._web.port):
            self._web.open_browser()

    def show_about(self) -> None:
        QMessageBox.information(self, "Info", f"{APP_NAME} {self.version}\n\nDatenordner: {paths.home_dir()}\n"
                                f"Tool: {paths.tool_root()}\nPython: {os.sys.version.split()[0]}")

    def show_help(self) -> None:
        """Interaktives Handbuch (``assets/help/handbuch.html``, im Browser); ohne die Datei die README."""
        handbook = Path(__file__).resolve().parent.parent / "assets" / "help" / "handbuch.html"
        target = handbook if handbook.is_file() else paths.tool_root() / "README.md"
        if target.is_file():
            os.startfile(str(target))  # noqa: S606

    def closeEvent(self, event) -> None:
        if not self.page.confirm_unsaved():
            event.ignore()
            return
        self.page.viewer.close_window()
        self.page.close_multi_viewer()
        if hasattr(self, "_web"):
            self._web.stop()                               # nur einen selbst gestarteten Server beenden
        if self.project is not None:
            self._autosave_timer.stop()
            self.autosave_project()
            self.project.close()
            self.project = None
        if self._worker:
            self._worker.cancel()
        if self._thread:
            self._thread.quit()
            self._thread.wait(3000)
        super().closeEvent(event)
