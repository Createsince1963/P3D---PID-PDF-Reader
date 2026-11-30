"""Aus den Viewer-Feldern ablesen, was angezeigt wird (Ausschnitt, Rahmen, Eintraege), und als PDF ausgeben."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QGraphicsItem, QGraphicsLineItem, QGraphicsRectItem

from ..core.view_pdf import Panel
from .preview import NoteItem, PdfPreview


def _color(color) -> tuple[float, float, float]:
    return color.redF(), color.greenF(), color.blueF()


def panel_of(view: PdfPreview, **extra) -> Panel | None:
    """Das gerade sichtbare Bild eines Viewer-Felds; ``None`` ohne geladene PDF."""
    if view.path is None or not view.page_count():
        return None
    scale = view._scale                                           # Szene-Pixel je PDF-Punkt
    seen = view.mapToScene(view.viewport().rect()).boundingRect().intersected(view.sceneRect())
    zoom = max(view.current_zoom(), 1e-6)

    def points(rect):
        return rect.left() / scale, rect.top() / scale, rect.right() / scale, rect.bottom() / scale

    def width(pen) -> float:                                      # Strichbreite so, wie sie am Bildschirm wirkt
        return max(0.3, max(1.0, pen.widthF()) / (zoom * scale if pen.isCosmetic() else scale))

    panel = Panel(view.path, view.page, points(seen), monochrome=view.monochrome, rotation=view._rotation, **extra)
    for item in view.scene().items(Qt.AscendingOrder):
        # Achtung: nie item.parentItem() aufrufen - PySide uebernimmt dabei das Eigentum am Eltern-Element und
        # beschaedigt beim Aufraeumen den Speicher (Absturz). Kind-Elemente sind nur Texte und fallen unten durch.
        if item.flags() & QGraphicsItem.ItemIgnoresTransformations:
            continue                                              # Nummern-Schildchen bleiben am Bildschirm
        if isinstance(item, NoteItem):
            x, y = item.pos().x() / scale, item.pos().y() / scale
            box = item.mapRectToScene(item.rect())
            panel.rects.append((points(box), None, 0, (1, 1, 1), item.brush().color().alphaF()))
            panel.texts.append((x, y, list(item.note.lines), _color(item.pen().color())))
        elif isinstance(item, QGraphicsRectItem):
            pen, brush = item.pen(), item.brush()
            stroke = None if pen.style() == Qt.NoPen else _color(pen.color())
            fill = None if brush.style() == Qt.NoBrush else _color(brush.color())
            panel.rects.append((points(item.mapRectToScene(item.rect())), stroke, width(pen) if stroke else 0, fill,
                                brush.color().alphaF() if fill else 1.0))
        elif isinstance(item, QGraphicsLineItem):
            line = item.line()
            panel.lines.append(((line.x1() / scale, line.y1() / scale), (line.x2() / scale, line.y2() / scale),
                                _color(item.pen().color()), width(item.pen())))
    return panel
