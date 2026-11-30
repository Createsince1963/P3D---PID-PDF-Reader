"""PDF „wie angezeigt“ (1.0.63): ein Blatt mit den Ausschnitten, die der Viewer gerade zeigt - ein Feld oder die
Anordnung des Multi-Review-Fensters. Die Zeichnung bleibt Vektorgrafik; Rahmen und Eintraege werden mit eingezeichnet.
Die Originale werden nur gelesen. Ohne Qt."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import pymupdf
from main_gui_kit.theme import LIGHT

from . import mono, stamp
from .multitag import FONT_SIZE, LINE
from .redline import _rgb
from .review_store import current_user

SHEET_WIDTH = 1684.0            # Blattbreite in PDF-Punkten (A2 quer)
TITLE = 28.0                    # Hoehe der Feldueberschrift
GAP = 8.0


@dataclass
class Panel:
    """Ein Feld: Ausschnitt ``clip`` einer Seite (sichtbare Lage) an ``slot`` (Anteile 0 … 1 des Blatts)."""
    path: Path
    page: int
    clip: tuple
    slot: tuple = (0.0, 0.0, 1.0, 1.0)
    title: str = ""
    subtitle: str = ""
    rects: list = field(default_factory=list)       # (Rechteck, Randfarbe|None, Randbreite, Fuellfarbe|None, Deckkraft)
    lines: list = field(default_factory=list)       # (Punkt, Punkt, Farbe, Breite)
    texts: list = field(default_factory=list)       # (x, y, [Zeilen], Farbe) - linke obere Ecke des Eintrags
    monochrome: bool = False
    rotation: int = 0                               # Ansichtsdrehung im Uhrzeigersinn
    tab_color: str = ""                             # Reiterfarbe der PID (gruen = Review-PDF, sonst blau)


def _source(panel: Panel):
    """Kopie nur der gebrauchten Seite, ungedreht, mit den eingezeichneten Rahmen und Eintraegen."""
    doc = pymupdf.open(panel.path)
    doc.select([panel.page])
    page = doc[0]
    page.remove_rotation()                          # ab hier: Seitenkoordinaten = sichtbare Lage
    if panel.monochrome:
        mono.make_monochrome(doc)
        page = doc[0]
    under = page.new_shape()                        # Hellgelb unter die Zeichnung: Schrift bleibt schwarz
    shape = page.new_shape()                        # alles gesammelt in einem Schritt (einzeln: sehr langsam)
    for rect, stroke, width, fill, opacity in panel.rects:
        if fill and fill[2] < 0.9:                  # Hinterlegung doppelter Tags
            under.draw_rect(pymupdf.Rect(rect))
            under.finish(color=None, fill=fill)
            fill = None
            if not stroke:
                continue
        shape.draw_rect(pymupdf.Rect(rect))
        shape.finish(color=stroke, width=width, fill=fill, fill_opacity=opacity)
    for start, end, color, width in panel.lines:
        shape.draw_line(start, end)
        shape.finish(color=color, width=width)
    for x, y, rows, color in panel.texts:
        for n, text in enumerate(rows):
            shape.insert_text((x + 2, y + 1 + FONT_SIZE + n * LINE), text, fontsize=FONT_SIZE, color=color)
    under.commit(overlay=False)
    shape.commit(overlay=True)
    return doc


def write_view_pdf(path: str | Path, panels: list[Panel], aspect: float, title: str = "") -> int:
    """Blatt mit allen Feldern schreiben. ``aspect`` = Breite / Hoehe der angezeigten Flaeche. Rueckgabe: Felder."""
    if not panels:
        return 0
    head = 30.0 if title else 0.0
    width = SHEET_WIDTH
    height = width / max(0.2, aspect)
    out = pymupdf.open()
    sheet = out.new_page(width=width, height=height + head)
    navy, border, red = _rgb(LIGHT.txt), _rgb(LIGHT.border), _rgb(LIGHT.err)
    if title:
        sheet.insert_text((GAP, 20), title, fontsize=13, fontname="hebo", color=navy)
    if stamp.enabled():                             # Blatt „wie angezeigt“: Stempelzeile statt Stempelfeld
        mark = f"AUTOMATISCHER REVIEW · {stamp.WATERMARK} · {current_user()} · {datetime.now():%d.%m.%Y %H:%M}"
        wide = pymupdf.get_text_length(mark, "hebo", 11)
        sheet.insert_text((width - wide - 3 * GAP, 20), mark, fontsize=11, fontname="hebo", color=red)
    for panel in panels:
        x0, y0, x1, y1 = panel.slot
        slot = pymupdf.Rect(x0 * width + GAP / 2, head + y0 * height + GAP / 2,
                            x1 * width - GAP / 2, head + y1 * height - GAP / 2)
        top = TITLE if (panel.title or panel.subtitle) else 0.0
        if panel.title and panel.tab_color:          # Reiter wie im Viewer: farbig, weisse Schrift
            wide = pymupdf.get_text_length(panel.title, "hebo", 10) + 16
            tab = pymupdf.Rect(slot.x0, slot.y0, min(slot.x1, slot.x0 + wide), slot.y0 + 17)
            sheet.draw_rect(tab, color=_rgb(panel.tab_color), fill=_rgb(panel.tab_color), width=0.5)
            sheet.insert_text((tab.x0 + 8, tab.y0 + 12), panel.title, fontsize=10, fontname="hebo", color=(1, 1, 1))
        elif panel.title:
            sheet.insert_text((slot.x0 + 2, slot.y0 + 12), panel.title, fontsize=10, fontname="hebo", color=navy)
        if panel.subtitle:
            sheet.insert_text((slot.x0 + 2, slot.y0 + 25), panel.subtitle, fontsize=8, color=red)
        body = pymupdf.Rect(slot.x0, slot.y0 + top, slot.x1, slot.y1)
        source = _source(panel)
        try:
            clip = pymupdf.Rect(panel.clip) & source[0].rect
            if not clip.is_empty and not body.is_empty:
                sheet.show_pdf_page(body, source, 0, clip=clip, rotate=-panel.rotation, keep_proportion=True)
        finally:
            source.close()
        sheet.draw_rect(body, color=border, width=0.7)
    out.save(path, garbage=3, deflate=True)
    out.close()
    return len(panels)
