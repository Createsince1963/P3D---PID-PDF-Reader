"""Review-Stempel in ausgegebenen PDF-Kopien (1.0.64). Ohne Qt.

* Stempelfeld auf freier Flaeche, wenn moeglich oben rechts (links neben der Notizspalte): „AUTOMATISCHER REVIEW“,
  Zeichnungsnummer und Rev, Name und Stand der Importliste, gepruefter Bereich (Prueftypen), Windows-Benutzer, Datum,
  eine kleine Legende und das Feld „Geprueft von / Datum / Unterschrift“ zum Ausfuellen.
* „NUR ZUM REVIEW“ schraeg ueber dem Schriftfeld (Plankopf).

Der Stempel ist ein PDF-Stempelkommentar mit Vektorinhalt: im PDF-Programm frei verschiebbar (1.0.76). „NUR ZUM
REVIEW“ bleibt Seiteninhalt. Beides liegt nicht auf der Review-Ebene, damit es nicht versehentlich ausgeblendet wird. Abschaltbar: Einstellungen › Review-Stempel (``state.json``)."""
from __future__ import annotations

import json
import math
from datetime import datetime
from pathlib import Path

import pymupdf
from main_gui_kit.theme import LIGHT

from ..paths import config_dir
from . import free_space, type_filter
from .data_link import FILE_NAME, ImportTable
from .review_store import current_user

STAMP_KEY = "review_stamp"          # config/state.json (Standard an)
ANGLE = 30.0                        # „NUR ZUM REVIEW“ steigt um 30 Grad
WATERMARK = "NUR ZUM REVIEW"
SIGN_FIELDS = ("Geprüft von:", "Datum:", "Unterschrift:")
_LIST_CACHE: dict = {}              # (Datei, Aenderungszeit) -> (Name, Stand) der Importliste


def enabled() -> bool:
    try:
        data = json.loads((config_dir() / "state.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return True
    return bool(data.get(STAMP_KEY, True)) if isinstance(data, dict) else True


def _rgb(hex_color: str) -> tuple[float, float, float]:
    h = hex_color.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def area_text(tags) -> str:
    """Gepruefter Bereich: die gewaehlten Prueftypen der PDF, ohne Vorfilter „alle Typen“."""
    if not type_filter.excluded():
        return "alle Typen"
    return ", ".join(sorted({t.type for t in type_filter.apply(tags)})) or "–"


def legend(kind: str, emsr: bool = False) -> list[tuple[str, str]]:
    """(Zeichen, Erklaerung) je Ausgabeart; Zeichen: ok / bad / dup / multi / line / emsr."""
    blue = [("emsr", "Eintrag aus der Liste (rot: doppelt / Multi)")] if emsr else []
    if kind == "multi":
        return [("ok", "Tag korrekt"), ("bad", "fehlerhaft"), ("twin", "doppelter Tag (gelb hinterlegt)"),
                ("multi", "Eintrag: Tag und PID der Datenbank"),
                ("line", "Linie: Eintrag gehört zu diesem Tag"), *blue]
    keys = [("ok", "Tag korrekt"), ("bad", "fehlerhaft / Abweichung"), ("dup", "doppelt auf dem Blatt"),
            ("multi", "Zahl = Pos.-Nr. im Review")]
    if kind == "redline_multi":
        keys.insert(2, ("twin", "Multi-Tag der Datenbank (mit Eintrag)"))
    return keys + blue


def title_block(page) -> tuple[pymupdf.Rect, bool]:
    """Schriftfeld (Plankopf) in sichtbaren Koordinaten; ``True``, wenn an den Beschriftungen erkannt."""
    to_view = page.rotation_matrix

    def find(text):
        hits = [r * to_view for r in page.search_for(text)]
        low = [r for r in hits if r.y0 > page.rect.height * 0.6 and r.x0 > page.rect.width * 0.5]
        return max(low, key=lambda r: r.y0) if low else None

    title, size, print_note = find("DRAWING TITLE"), find("SIZE:"), find("THIS PRINT")
    if title and size:
        left = title.x0 - 4
        right = min(page.rect.width, size.x0 + 0.09 * (size.x0 - left))
        bottom = min(page.rect.height, (print_note.y0 if print_note else size.y0) + 19)
        return pymupdf.Rect(left, title.y0 - 3, right, bottom), True
    width, height = page.rect.width, page.rect.height
    return pymupdf.Rect(width * 0.78, height * 0.84, width * 0.98, height * 0.98), False


def watermark(page) -> None:
    """„NUR ZUM REVIEW“ unter 30 Grad ueber dem Schriftfeld, halbtransparent rot."""
    block, _found = title_block(page)
    center = pymupdf.Point(block.x0 + 0.46 * block.width, block.y0 + 0.42 * block.height)
    font = pymupdf.Font("hebo")
    size = 0.82 * block.width / font.text_length(WATERMARK, fontsize=1)
    length = font.text_length(WATERMARK, fontsize=size)
    along = pymupdf.Point(math.cos(math.radians(ANGLE)), -math.sin(math.radians(ANGLE)))    # Leserichtung (sichtbar)
    below = pymupdf.Point(-along.y, along.x)
    start = (center - along * (length / 2) + below * (size * 0.35)) * page.derotation_matrix   # Textanfang
    shape = page.new_shape()
    shape.insert_text(start, WATERMARK, fontsize=size, fontname="hebo", color=_rgb(LIGHT.err), rotate=page.rotation,
                      morph=(start, pymupdf.Matrix(ANGLE)), fill_opacity=0.55, stroke_opacity=0.55)
    shape.commit(overlay=True)


def _free_spot(page, width: float, height: float, right: float, top: float, taken: list) -> tuple[pymupdf.Rect, bool]:
    """``(Lage, ganz frei)``: die leere Flaeche, die der rechten oberen Ecke am naechsten liegt. Gibt es keine, die
    Lage mit der geringsten Belegung (ebenfalls moeglichst oben rechts)."""
    ink = free_space.InkMap(page)                    # frisch: die schon gesetzten Kommentare zaehlen als belegt
    step = max(8.0, page.rect.width / 250)
    free, best, free_cost, best_cost = None, None, float("inf"), float("inf")
    rows = int(max(0.0, page.rect.height - height - top) / step) + 1
    columns = int(max(0.0, right - width) / step) + 1
    for row in range(rows):
        y = top + row * step
        for column in range(columns):
            x = right - width - column * step
            distance = row * step * 1.5 + column * step
            if x < 0 or distance >= free_cost:
                break
            share = ink.share(x, y, x + width, y + height)
            cost = distance + 40000.0 * share
            if share > 0 and cost >= best_cost:
                continue
            rect = pymupdf.Rect(x, y, x + width, y + height)
            if any(rect.intersects(other) for other in taken):
                continue
            if share == 0:
                free, free_cost = rect, distance
            if cost < best_cost:
                best, best_cost = rect, cost
    if free is not None:
        return free, True
    return best or pymupdf.Rect(max(0, right - width), top, right, top + height), False


def import_list_info() -> tuple[str, str] | None:
    """(Dateiname, Stand) der verknuepften Importliste; Stand = Aenderungsdatum der Excel-Datei, ist sie nicht
    erreichbar, der Zeitpunkt des Imports. ``None`` ohne Importliste."""
    stored = config_dir() / FILE_NAME
    try:
        key = (str(stored), stored.stat().st_mtime_ns)
    except OSError:
        return None
    if key not in _LIST_CACHE:
        table = ImportTable.load(config_dir())
        if table is None or not table.source:
            return None
        source = Path(table.source)
        try:
            changed = source.stat().st_mtime
        except OSError:
            changed = stored.stat().st_mtime
        _LIST_CACHE.clear()
        _LIST_CACHE[key] = (source.name, f"{datetime.fromtimestamp(changed):%d.%m.%Y %H:%M}")
    return _LIST_CACHE[key]


def lines_for(result, user: str | None = None, when: datetime | None = None) -> list[str]:
    out = []
    if result.drawing_no or result.revision:
        out.append(f"Zeichnung:  {result.drawing_no or result.name}"
                   + (f"   Rev {result.revision}" if result.revision else ""))
    listed = import_list_info()
    if listed:
        out += [f"Importliste:  {listed[0]}", f"Stand Liste:  {listed[1]}"]
    return out + [f"Bereich:  {area_text(result.tags)}", f"Erstellt:  {user or current_user()}",
                  f"Datum:  {(when or datetime.now()):%d.%m.%Y %H:%M}"]


def stamp(page, kind: str, result, taken: list | None = None, user: str | None = None,
          emsr: bool = False, at=None) -> pymupdf.Rect:
    """Stempelfeld mit Legende als verschiebbaren Kommentar setzen. ``taken`` = Rechtecke, die frei bleiben sollen
    (sichtbare Koordinaten). Passt es nirgends frei hin, wird es etwas kleiner versucht."""
    content, rect = _layout(page, kind, result, taken, user, emsr, at)
    _place(page, content, rect)
    return rect


def position_key(page_number: int) -> str:
    """Schluessel der vom Nutzer gewaehlten Stempellage (bei den Positionen der Eintraege)."""
    return f"STAMP|{page_number}"


def _layout(page, kind: str, result, taken: list | None, user: str | None, emsr: bool, at=None):
    """``(Stempel als Dokument, Lage auf der Seite)``; ``at`` = [x, y] vom Nutzer gewaehlt."""
    if at is not None:
        content, width, height = _draw(page.rect.width, 1.0, kind, result, user, emsr)
        x = max(0.0, min(float(at[0]), page.rect.width - width))
        y = max(0.0, min(float(at[1]), page.rect.height - height))
        return content, pymupdf.Rect(x, y, x + width, y + height)
    block, found = title_block(page)
    top = page.rect.height * 0.025
    high = [r * page.rotation_matrix for r in page.search_for("NOTES:")]
    high = [r for r in high if r.y0 < page.rect.height * 0.2]
    if high:
        top = high[0].y0 + 2
    right = (block.x0 - 10) if found else page.rect.width * 0.78
    first = None
    for scale in (1.0, 0.85, 0.72):
        content, width, height = _draw(page.rect.width, scale, kind, result, user, emsr)
        rect, free = _free_spot(page, width, height, right, top, taken or [])
        first = first or (content, rect)
        if free:
            return content, rect
    return first                                     # nirgends frei: normale Groesse, der Nutzer verschiebt


PREVIEW_SCALE = 3.0


def preview(result, page_number: int, taken: list, kind: str, emsr: bool, at=None) -> tuple[tuple, bytes]:
    """Stempel fuer den Viewer: ``(Rechteck in PDF-Punkten der sichtbaren Seite, PNG)``. Die PDF bleibt unveraendert."""
    with pymupdf.open(result.path) as doc:
        content, rect = _layout(doc[page_number], kind, result, taken, None, emsr, at)
        pix = content[0].get_pixmap(matrix=pymupdf.Matrix(PREVIEW_SCALE, PREVIEW_SCALE), alpha=False)
        return tuple(rect), pix.tobytes("png")


def _place(page, content, rect: pymupdf.Rect) -> None:
    """``content`` (eine Seite) als Erscheinungsbild eines Stempelkommentars an ``rect`` (sichtbare Lage)."""
    doc, number = page.parent, page.number
    scratch = doc.new_page(width=content[0].rect.width, height=content[0].rect.height)
    form = scratch.show_pdf_page(scratch.rect, content, 0)          # Vektorinhalt als Form-XObject uebernehmen
    doc.delete_page(doc.page_count - 1)
    page = doc[number]
    annot = page.add_stamp_annot(rect * page.derotation_matrix, stamp=0)
    annot.set_info(title="P3D PDF Reader", subject="Review-Stempel", content="Automatischer Review")
    annot.update()
    if page.rotation:                                               # auf gedrehten Seiten aufrecht lesbar
        turn = {90: "[0 1 -1 0 0 0]", 180: "[-1 0 0 -1 0 0]", 270: "[0 -1 1 0 0 0]"}[page.rotation]
        doc.xref_set_key(form, "Matrix", turn)
    doc.xref_set_key(annot.xref, "AP/N", f"{form} 0 R")
    doc.xref_set_key(annot.xref, "Rect", _pdf_rect(page, rect))


def _pdf_rect(page, rect: pymupdf.Rect) -> str:
    """``rect`` (sichtbare Lage) in den PDF-Koordinaten der Seite (Ursprung unten links)."""
    r = rect * page.derotation_matrix * ~page.transformation_matrix
    r.normalize()
    return f"[{r.x0:.2f} {r.y0:.2f} {r.x1:.2f} {r.y1:.2f}]"


def _draw(page_width: float, scale: float, kind: str, result, user: str | None, emsr: bool):
    """Stempel auf eine eigene Seite zeichnen: ``(Dokument, Breite, Hoehe)``."""
    size = max(4.5, min(12.0, page_width / 280)) * scale      # A3: klein genug fuer die freie Ecke
    rows, keys = lines_for(result, user), legend(kind, emsr)
    font, bold = pymupdf.Font("helv"), pymupdf.Font("hebo")
    gap = size * 1.4
    info_width = max([bold.text_length("AUTOMATISCHER REVIEW", fontsize=size * 1.25)]
                     + [font.text_length(text, fontsize=size) for text in rows])
    legend_width = max(font.text_length(text, fontsize=size * 0.85) for _k, text in keys) + size * 2.4
    label_width = max(font.text_length(text, fontsize=size) for text in SIGN_FIELDS) + size * 0.6
    sign_width = label_width + size * 11
    width = size * 0.7 + info_width + gap + legend_width + gap + sign_width + size * 0.7
    height = size * 2.2 + max(len(rows) * 1.3, len(keys) * 1.2, len(SIGN_FIELDS) * 1.9) * size + size * 0.7
    content = pymupdf.open()
    sheet = content.new_page(width=width, height=height)
    rect = pymupdf.Rect(0, 0, width, height)
    back, turn = pymupdf.Matrix(1, 1), 0
    navy, red, green, yellow = _rgb(LIGHT.txt), _rgb(LIGHT.err), _rgb(LIGHT.ok), _rgb("#FFF2CC")
    shape = sheet.new_shape()

    def box(r, color, fill=None, line=0.8):
        shape.draw_rect(pymupdf.Rect(r) * back)
        shape.finish(color=color, fill=fill, width=line)

    def write(x, y, text, fontsize, color=navy, name="helv"):
        shape.insert_text(pymupdf.Point(x, y) * back, text, fontsize=fontsize, fontname=name, color=color, rotate=turn)

    box(rect + (0.7, 0.7, -0.7, -0.7), red, (1, 1, 1), 1.4)
    x, y = rect.x0 + size * 0.7, rect.y0 + size * 1.45
    write(x, y, "AUTOMATISCHER REVIEW", size * 1.25, red, "hebo")
    top_row = y + size * 0.45
    y = top_row
    for text in rows:                                       # Spalte 1: Angaben zum Review
        y += size * 1.3
        write(x, y, text, size)

    def divider(at: float) -> None:
        shape.draw_line(pymupdf.Point(at, rect.y0 + size * 0.5) * back, pymupdf.Point(at, rect.y1 - size * 0.5) * back)
        shape.finish(color=navy, width=0.4)

    x += info_width + gap                                   # Spalte 2: Legende
    divider(x - gap / 2)
    y = top_row
    for key, text in keys:
        y += size * 1.2
        mark = pymupdf.Rect(x, y - size * 0.7, x + size * 1.6, y + size * 0.1)
        if key == "line":
            shape.draw_line(pymupdf.Point(mark.x0, y - size * 0.3) * back,
                            pymupdf.Point(mark.x1, y - size * 0.3) * back)
            shape.finish(color=red, width=1.0)
        elif key == "emsr":
            box(mark, _rgb(LIGHT.accent), None, 1.1)
        elif key == "multi":
            write(mark.x0, y, "Abc" if kind == "multi" else "12", size * 0.85, red)
        else:
            box(mark, green if key == "ok" else red if key in ("bad", "twin") else _rgb("#BF9000"),
                yellow if key in ("dup", "twin") else None, 1.1)
        write(x + size * 2.4, y, text, size * 0.85)

    x += legend_width + gap                                 # Spalte 3: Abnahme durch einen Menschen, zum Ausfuellen
    divider(x - gap / 2)
    y = top_row
    for text in SIGN_FIELDS:
        y += size * 1.9
        write(x, y, text, size)
        shape.draw_line(pymupdf.Point(x + label_width, y + 1) * back, pymupdf.Point(rect.x1 - size * 0.7, y + 1) * back)
        shape.finish(color=navy, width=0.6)
    shape.commit(overlay=True)
    return content, width, height


def apply(doc, kind: str, result, taken_by_page: dict | None = None, pages: int | None = None,
          emsr: bool = False, placed: dict | None = None) -> None:
    """Stempel und Kennzeichnung auf die Zeichnungsseiten (``pages`` = Anzahl ohne angehaengte Tabellen)."""
    taken_by_page = taken_by_page or {}
    for number in range(doc.page_count if pages is None else pages):
        page = doc[number]
        watermark(page)                                  # zuerst: ihre Flaeche ist danach belegt
        stamp(doc[number], kind, result, taken_by_page.get(number), emsr=emsr,
              at=(placed or {}).get(position_key(number)))
