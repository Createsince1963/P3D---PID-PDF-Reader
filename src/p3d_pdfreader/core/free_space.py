"""Freie Flaeche fuer einen Eintrag auf der Zeichnung suchen (1.0.62). Ohne Qt, ohne numpy.

Die Seite wird klein gerendert; alles Nicht-Weisse (Linien, Texte, Bilder) zaehlt als belegt. Eine Summentabelle
liefert den belegten Anteil jedes Rechtecks sofort. Gesucht wird die naechste Lage am Tag, die moeglichst leer ist und
keinen anderen Eintrag oder Tag-Rahmen ueberdeckt."""
from __future__ import annotations

from array import array
from itertools import accumulate
from operator import add
from pathlib import Path

import pymupdf

SCALE = 0.5                 # Pixel je PDF-Punkt der Belegungskarte
WHITE = 250                 # Grauwerte darunter gelten als belegt
INK_WEIGHT = 3000.0         # ein voll belegtes Feld „kostet“ so viele Punkte Abstand
MARGIN = 1.5                # freier Rand um den Eintrag
REACH = 160.0               # so weit vom Tag wird gesucht (PDF-Punkte)
STEP_X, STEP_Y = 6.0, 5.0
_OCCUPIED = bytes(1 if v < WHITE else 0 for v in range(256))
_CACHE: dict[tuple, "InkMap"] = {}
_CACHE_PAGES = 12


class InkMap:
    def __init__(self, page):
        pix = page.get_pixmap(matrix=pymupdf.Matrix(SCALE, SCALE), colorspace=pymupdf.csGRAY, alpha=False)
        self.width, self.height = pix.width, pix.height
        data = pix.samples.translate(_OCCUPIED)
        self.spots: dict[tuple, tuple] = {}        # schon gefundene Lagen (Viewer zeichnet nach jedem Ziehen neu)
        previous = array("I", bytes(4 * (self.width + 1)))
        self.table = [previous]
        for y in range(self.height):
            start = y * pix.stride
            row = accumulate(data[start:start + self.width], initial=0)
            previous = array("I", map(add, row, previous))
            self.table.append(previous)

    def share(self, x0: float, y0: float, x1: float, y1: float) -> float:
        """Belegter Anteil (0 … 1) des Rechtecks in PDF-Punkten der sichtbaren Seite."""
        left = max(0, min(self.width, int((x0 - MARGIN) * SCALE)))
        right = max(0, min(self.width, int((x1 + MARGIN) * SCALE) + 1))
        top = max(0, min(self.height, int((y0 - MARGIN) * SCALE)))
        bottom = max(0, min(self.height, int((y1 + MARGIN) * SCALE) + 1))
        area = (right - left) * (bottom - top)
        if area <= 0:
            return 1.0
        a, b = self.table[top], self.table[bottom]
        return (b[right] - b[left] - a[right] + a[left]) / area


def ink_map(page) -> InkMap:
    """Belegungskarte einer Seite; je Datei und Aenderungszeit gemerkt (der Viewer fragt sie oft ab)."""
    name = page.parent.name
    try:
        key = (name, Path(name).stat().st_mtime_ns, page.number)
    except OSError:
        return InkMap(page)
    found = _CACHE.get(key)
    if found is None:
        while len(_CACHE) >= _CACHE_PAGES:
            _CACHE.pop(next(iter(_CACHE)))
        found = _CACHE[key] = InkMap(page)
    return found


def _steps(first: float, last: float, step: float):
    value = first
    while value <= last:
        yield value
        value += step


def find_spot(ink: InkMap, box, width: float, height: float, page_rect, taken: list) -> tuple[float, float, bool]:
    key = (tuple(box), width, height, tuple(map(tuple, taken)))
    found = ink.spots.get(key)
    if found is None:
        whole = page_rect.width + page_rect.height
        for reach in (REACH, 3 * REACH, whole):    # nie ueber andere Eintraege: lieber weiter weg (mit Linie)
            found = _search(ink, box, width, height, page_rect, taken, reach)
            if found is not None:
                break
        if found is None:                          # Seite voll: am Tag, der Nutzer verschiebt
            above = box.y0 - height - 1
            found = (max(0.0, min(box.x0, page_rect.width - width)), above if above >= 0 else box.y1 + 1, True)
        ink.spots[key] = found
    return found


def _search(ink: InkMap, box, width: float, height: float, page_rect, taken: list,
            reach: float = REACH) -> tuple[float, float, bool] | None:
    """Lage fuer einen Eintrag ``width`` x ``height`` zum Tag-Rahmen ``box``. ``taken`` = Rechtecke anderer Eintraege
    und Tag-Rahmen. Rueckgabe ``(x, y, direkt am Tag)``; ``None`` = in ``reach`` ueberdeckt jede Lage etwas."""
    x_max, y_max = page_rect.width - width, page_rect.height - height
    preferred = (max(0.0, min(box.x0, x_max)), box.y0 - height - 1)
    candidates = [(0.0, *preferred)]
    for y in _steps(box.y0 - height - reach, box.y1 + reach, STEP_Y):
        if not 0 <= y <= y_max:
            continue
        dy = max(box.y0 - (y + height), y - box.y1, 0.0)
        for x in _steps(box.x0 - width - reach, box.x1 + reach, STEP_X):
            if not 0 <= x <= x_max:
                continue
            dx = max(box.x0 - (x + width), x - box.x1, 0.0)
            candidates.append((2.0 + (dx * dx + dy * dy) ** 0.5 + 0.05 * abs(x - box.x0) + 0.05 * dy, x, y))
    candidates.sort()
    best, best_cost = None, float("inf")
    for distance, x, y in candidates:
        if distance >= best_cost:                  # weiter weg kann nicht mehr besser sein
            break
        if y < 0 or y > y_max:
            continue
        cost = distance + INK_WEIGHT * ink.share(x, y, x + width, y + height)
        if cost >= best_cost:
            continue
        rect = pymupdf.Rect(x, y, x + width, y + height)
        if any(rect.intersects(other) for other in taken):
            continue
        best, best_cost = (x, y), cost
    if best is None:
        return None
    x, y = best
    gap = max(box.x0 - (x + width), x - box.x1, box.y0 - (y + height), y - box.y1, 0.0)
    return x, y, gap <= 4.0
