"""Umbrechende Zeile (1.0.76): passen die Knoepfe nicht nebeneinander, laufen sie in die naechste Zeile - statt das
Fenster breiter als den Bildschirm zu machen. Ersetzt ``QHBoxLayout`` in ``ToolStrip`` (gleiche Aufrufe: ``addWidget``,
``insertWidget``, ``addStretch``). Dehnbare Felder fuellen den Rest ihrer Zeile bis zur Hoechstbreite; nach
``addStretch`` steht der Rest rechtsbuendig."""
from __future__ import annotations

from PySide6.QtCore import QPoint, QRect, QSize, Qt
from PySide6.QtWidgets import QLayout, QSizePolicy, QSpacerItem, QWidgetItem


class FlowLayout(QLayout):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._items: list = []

    # --- wie QHBoxLayout -------------------------------------------------------------------------------------------
    def addItem(self, item):  # noqa: N802
        self._items.append(item)

    def insertWidget(self, index: int, widget, _stretch: int = 0):  # noqa: N802
        self.addChildWidget(widget)
        self._items.insert(index, QWidgetItem(widget))
        self.invalidate()

    def addStretch(self, _stretch: int = 0):  # noqa: N802
        self.addItem(QSpacerItem(0, 0, QSizePolicy.Expanding, QSizePolicy.Minimum))

    def count(self) -> int:
        return len(self._items)

    def itemAt(self, index: int):  # noqa: N802
        return self._items[index] if 0 <= index < len(self._items) else None

    def takeAt(self, index: int):  # noqa: N802
        return self._items.pop(index) if 0 <= index < len(self._items) else None

    # --- Groesse ---------------------------------------------------------------------------------------------------
    def expandingDirections(self):  # noqa: N802
        return Qt.Orientations(Qt.Horizontal)

    def hasHeightForWidth(self) -> bool:  # noqa: N802
        return True

    def heightForWidth(self, width: int) -> int:  # noqa: N802
        return self._arrange(QRect(0, 0, width, 0), apply=False)

    def sizeHint(self) -> QSize:  # noqa: N802
        shown = [i for i in self._items if i.widget() is not None and not i.isEmpty()]
        margins = self.contentsMargins()
        width = sum(self._width(i) for i in shown) + self.spacing() * max(0, len(shown) - 1)
        height = max((i.sizeHint().height() for i in shown), default=0)
        return QSize(width + margins.left() + margins.right(), height + margins.top() + margins.bottom())

    def minimumSize(self) -> QSize:  # noqa: N802
        shown = [i for i in self._items if i.widget() is not None and not i.isEmpty()]
        margins = self.contentsMargins()
        return QSize(max((self._width(i) for i in shown), default=0) + margins.left() + margins.right(),
                     max((i.sizeHint().height() for i in shown), default=0) + margins.top() + margins.bottom())

    def setGeometry(self, rect):  # noqa: N802
        super().setGeometry(rect)
        self._arrange(rect, apply=True)

    @staticmethod
    def _flexible(item) -> bool:
        widget = item.widget()                              # Eingabefelder (Filter) fuellen den Rest der Zeile
        return widget is not None and bool(widget.sizePolicy().expandingDirections() & Qt.Horizontal)

    def _width(self, item) -> int:
        if self._flexible(item):
            return max(item.widget().minimumWidth(), item.minimumSize().width())
        return item.sizeHint().expandedTo(item.minimumSize()).boundedTo(item.maximumSize()).width()

    def _arrange(self, rect: QRect, apply: bool) -> int:
        margins, gap = self.contentsMargins(), self.spacing()
        area = rect.adjusted(margins.left(), margins.top(), -margins.right(), -margins.bottom())
        rows, row, used = [], [], 0
        for item in self._items:
            stretch = item.widget() is None
            if not stretch and item.isEmpty():
                continue
            width = 0 if stretch else self._width(item)
            if row and not stretch and used + gap + width > area.width():
                rows.append(row)
                row, used = [], 0
            used += width + (gap if row else 0)
            row.append((item, width))
        if row:
            rows.append(row)
        y = area.y()
        for row in rows:
            height = max((i.sizeHint().height() for i, _w in row if i.widget() is not None), default=0)
            free = area.width() - sum(w for _i, w in row) - gap * (len(row) - 1)
            x = area.x()
            for item, width in row:
                if self._flexible(item):
                    extra = max(0, min(free, item.widget().maximumWidth() - width))
                    width, free = width + extra, free - extra
                elif item.widget() is None:
                    width, free = max(0, free), 0
                if apply and item.widget() is not None:
                    item.setGeometry(QRect(QPoint(x, y), QSize(width, height)))
                x += width + gap
            y += height + gap
        return max(0, y - gap - area.y()) + margins.top() + margins.bottom()
