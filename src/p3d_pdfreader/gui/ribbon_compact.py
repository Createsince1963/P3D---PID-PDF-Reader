"""Menueband passt sich der Fensterbreite an (1.0.76): nichts laeuft mehr rechts aus der App.

Stufe 1: grosse Knoepfe nur so breit wie ihr Text. Reicht das nicht, zeigen die Gruppen nacheinander (``ICON_ORDER``)
nur noch Symbole (Text im Tooltip), bis alles passt. ``ribbon.py`` (Kopie aus P3D XCHANGE) bleibt unveraendert."""
from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, QSize, Qt, QTimer
from PySide6.QtWidgets import QToolButton

from .ribbon_fold import RibbonFold

TEXT_PAD, MIN_WIDTH, ICON_WIDTH = 12, 40, 30
ICON, SMALL_ICON, FONT_SCALE = 28, 22, 0.92
#: Reihenfolge, in der Gruppen auf Symbole umschalten (Schluessel = deutscher Gruppentitel)
ICON_ORDER = ("Hilfe", "Web", "3  Prüfen", "5  Export", "2  Ansicht", "Projekt", "4  Review / Redline", "1  Einlesen")


class RibbonCompact(QObject):
    def __init__(self, fold: RibbonFold):
        super().__init__(fold.ribbon)
        self.fold, self.ribbon = fold, fold.ribbon
        self.body = self.ribbon.body.parentWidget()
        self.icon_only: set[str] = set()
        self._seen: tuple = ()
        self._pending = False
        self.buttons = {g: [b for b in g.findChildren(QToolButton)
                            if b.toolButtonStyle() == Qt.ToolButtonTextUnderIcon] for g in fold.groups}
        font = None
        for buttons in self.buttons.values():
            for button in buttons:
                if font is None:
                    font = button.font()
                    font.setPointSizeF(max(7.0, font.pointSizeF() * FONT_SCALE))
                button.setFont(font)
        self.ribbon.setMinimumWidth(200)            # das Menueband zwingt dem Fenster keine Breite auf
        self.ribbon.installEventFilter(self)
        self.body.installEventFilter(self)
        self.fit()

    def eventFilter(self, obj, event):  # noqa: N802
        if event.type() in (QEvent.Resize, QEvent.LayoutRequest, QEvent.Show) and not self._pending:
            self._pending = True
            QTimer.singleShot(0, self, self._check)
        return False

    def _state(self) -> tuple:
        return (self.ribbon.width(), tuple(self.fold.collapsed_keys()),
                tuple(b.text() for buttons in self.buttons.values() for b in buttons))

    def _check(self) -> None:
        self._pending = False
        if self._state() != self._seen:
            self.fit()

    def needed_width(self) -> int:
        """Selbst gerechnet: die Layout-Caches von Qt sind direkt nach dem Umstellen noch veraltet."""
        margins = self.ribbon.body.contentsMargins()
        total = margins.left() + margins.right()
        for group in self.fold.groups:
            if self.fold.is_collapsed(group):
                continue
            buttons = self.buttons[group]
            row = sum(b.minimumWidth() for b in buttons) + group.row.spacing() * max(0, len(buttons) - 1)
            inner = group.layout().contentsMargins()
            total += max(row, group.title.sizeHint().width()) + inner.left() + inner.right() + 1   # 1 = Trennlinie
        if self.fold.collapsed_keys():
            total += self.fold.stack.sizeHint().width() + 1
        return total

    def _apply(self, group, icons: bool) -> None:
        for button in self.buttons[group]:
            button.setToolButtonStyle(Qt.ToolButtonIconOnly if icons else Qt.ToolButtonTextUnderIcon)
            button.setIconSize(QSize(SMALL_ICON, SMALL_ICON) if icons else QSize(ICON, ICON))
            metrics = button.fontMetrics()
            text = button.text().replace("&&", "&")
            width = max(metrics.horizontalAdvance(line) for line in text.split("\n")) + TEXT_PAD
            button.setFixedWidth(ICON_WIDTH if icons else max(MIN_WIDTH, width))

    def fit(self) -> None:
        available = self.ribbon.width()
        for group in self.fold.groups:
            self._apply(group, False)
        self.icon_only = set()
        by_key = {self.fold.key(g): g for g in self.fold.groups}
        for key in ICON_ORDER:
            if self.needed_width() <= available:
                break
            group = by_key.get(key)
            if group is not None and not self.fold.is_collapsed(group):
                self._apply(group, True)
                self.icon_only.add(key)
        self._seen = self._state()
