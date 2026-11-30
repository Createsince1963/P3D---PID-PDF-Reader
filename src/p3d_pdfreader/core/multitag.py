"""Multi-Tag-PDF (1.0.55): Kopie des Plots mit rotem Eintrag oberhalb jedes doppelten Tags. Ohne Qt.

Markiert werden Tags, die in der Importliste (Datenbank) auch mit „?“ stehen, und Tags, die mehrfach in der PDF
vorkommen. Der Eintrag nennt je Datenbankzeile das komplette Tag (Datenlink-2-Spalte) und die PID-Nummer
(Datenlink-1-Spalte). Eintraege lassen sich im Viewer verschieben (``placed``). In der PDF ist jeder Eintrag ein Callout-Kommentar (Text
und Linie zum Tag in einem). Das Original bleibt unveraendert."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable

import pymupdf
from main_gui_kit.theme import LIGHT

from . import emsr, free_space, list_check, mono, review_table, stamp, type_filter
from .data_link import MULTI_NOTE, DataLink, file_variants, norm, strip_mark, tag_key
from .extract import PdfResult, Tag
from .redline import AUTHOR, BORDER, DIRTY, PAD, _rgb, red_text, review_layer_enabled
from .review import positions
from .review_store import ReviewStore, marked_tags, status_hits

FONT_SIZE = 6.0
LINE = FONT_SIZE * 1.25
MAX_LINES = 6           # sichtbare Datenbankzeilen je Eintrag; alle stehen im PDF-Kommentar
NO_TAGS = ("Zeichnungsverweis",)    # Verweise auf andere Zeichnungen sind keine Tags


@dataclass
class MultiTag:
    tag: Tag
    entries: list[tuple[str, str]]      # (komplettes Tag, PID-Nummer) je Datenbankzeile
    marked: bool                        # in der Datenbank auch mit „?“ eingetragen

    def database_lines(self) -> list[str]:
        return [f"{tag}   {drawing}".rstrip() for tag, drawing in self.entries]

    def lines(self, limit: int | None = MAX_LINES) -> list[str]:
        out = self.database_lines()
        if limit is not None and len(out) > limit:
            out = out[:limit] + [f"... (+{len(out) - limit} weitere, siehe Kommentar)"]
        if self.tag.duplicate:
            out.append(f"{self.tag.tag}: {self.tag.count}× in dieser PDF")
        return out


@dataclass
class Note:
    """Ein roter (Multi Tag) oder blauer (EMSR-TAG) Eintrag. Rechtecke in PDF-Punkten der sichtbaren (gedrehten) Seite."""
    key: str                            # Typ|Tag|Seite|Fundstelle - Schluessel fuer eigene Positionen
    page: int
    tag: str
    box: tuple                          # Rahmen um das Tag
    rect: tuple                         # Textfeld
    lines: list[str]
    content: str                        # PDF-Kommentar (alle Zeilen)
    moved: bool                         # vom Nutzer verschoben
    line: bool = False                  # steht nicht direkt am Tag -> Linie zum Tag
    emsr: bool = False                  # EMSR-TAG-Eintrag (Ebene „EMSR-TAG“), blau
    alert: bool = False                 # EMSR-TAG eines doppelten bzw. Multi-Tags: rot statt blau

    @property
    def color(self) -> str:
        return LIGHT.accent if self.emsr and not self.alert else LIGHT.err


@dataclass
class Reference:
    """Eine Zeichnung, in der ein Tag laut Datenbank steht (fuer den Multi-Review-Viewer)."""
    drawing: str                        # PID-Nummer aus der Importliste
    entries: list[str]                  # Tags der Datenbank auf dieser Zeichnung (mit „?“)
    result: PdfResult | None = None     # gescannte PDF dazu
    tag: Tag | None = None              # Fundstellen in dieser PDF


def _key(value) -> str:
    return tag_key(strip_mark(norm(value)))


def find_tag(tags: list[Tag], entry: str, value_of: Callable[[Tag], str] = lambda t: t.tag) -> Tag | None:
    """Das PDF-Tag zum Datenbank-Tag: gleich oder dessen Endung ab einem Bindestrich (laengste zuerst)."""
    want = _key(entry)
    hits = [(len(have), t) for t in tags for have in [_key(value_of(t))]
            if have and (want == have or want.endswith("-" + have))]
    return max(hits, key=lambda h: h[0])[1] if hits else None


def references(link: DataLink, current: PdfResult, tag: Tag, results: list[PdfResult], file_value_of: Callable,
               value_of: Callable[[Tag], str] = lambda t: t.tag) -> tuple[Reference, list[Reference]]:
    """(Referenz der aktuellen PDF, Referenzen der anderen Zeichnungen) zu ``tag``. ``file_value_of(result)`` = Wert
    des Datenlink-1-Felds (oder None); ``link`` mit ``two_tag=True``."""
    def names(result) -> set[str]:
        values = [file_value_of(result), result.drawing_no, result.name]
        return {norm(v) for value in values if value for v in file_variants(value)}

    entries, _marked = link.entries(value_of(tag), file_value_of(current))
    by_drawing: dict[str, list[str]] = {}
    for entry, drawing in entries:
        by_drawing.setdefault(drawing, []).append(entry)
    own = names(current)
    main = Reference(current.drawing_no or current.name, [], current, tag)
    others = []
    for drawing, found in sorted(by_drawing.items()):
        if norm(drawing) in own:
            main.drawing, main.entries = drawing, found
            continue
        result = next((r for r in results if r is not current and norm(drawing) in names(r)), None)
        hit = None
        if result is not None:
            hit = next((t for t in (find_tag(result.tags, e, value_of) for e in found) if t is not None), None)
        others.append(Reference(drawing, found, result, hit))
    return main, others


def find_multi_tags(link: DataLink, tags: list[Tag], file_value=None,
                    value_of: Callable[[Tag], str] = lambda t: t.tag) -> list[MultiTag]:
    """Doppelte Tags einer PDF. ``link`` muss mit ``two_tag=True`` gebaut sein, ``value_of`` = Wert fuer Datenlink 2."""
    out = []
    for tag in tags:
        if tag.type in NO_TAGS:
            continue
        entries, marked = link.entries(value_of(tag), file_value)
        if marked or tag.duplicate:
            out.append(MultiTag(tag, entries, marked))
    return out


def _visible(result: PdfResult, store) -> tuple[list[Tag], object]:
    if store is None:
        try:
            store = ReviewStore(result.path)
        except OSError:
            store = None
    tags = type_filter.apply(result.tags)
    if callable(getattr(store, "visible", None)):
        tags = store.visible(tags)                   # aus dem Review genommene Tags nicht
    return tags, store


def has_multi_tags(result: PdfResult, link: DataLink, file_value=None,
                   value_of: Callable[[Tag], str] = lambda t: t.tag, store=None) -> bool:
    """Hat die Zeichnung mindestens ein Multi-Tag? Dieselbe Auswahl wie in der Multi-Tag-PDF, ohne die PDF zu oeffnen."""
    tags, store = _visible(result, store)
    return bool(find_multi_tags(link, marked_tags(tags, store), file_value, value_of))


def layout_notes(doc, found: list[MultiTag], placed: dict | None = None, extra: list = ()) -> list[Note]:
    """Eintraege fuer alle Fundstellen: nahe am Tag auf moeglichst freier Flaeche (ohne Linien, Texte, andere
    Eintraege) bzw. an der Position aus ``placed``
    {key: [x, y]}. Die automatischen Lagen haengen nicht von ``placed`` ab (Verschieben laesst die anderen stehen).
    ``extra`` = EMSR-TAG-Eintraege ``(Tag, Zeilen)``; sie werden nach den Multi-Tags gelegt."""
    placed = placed or {}
    multis = {(m.tag.type, m.tag.tag): m for m in found}
    labels = {(tag.type, tag.tag): lines for tag, lines, _red in extra}
    red = {(tag.type, tag.tag) for tag, _lines, is_red in extra if is_red}
    plan = [(False, p) for p in positions([m.tag for m in found])]
    plan += [(True, p) for p in positions([tag for tag, _lines, _red in extra])]
    taken: dict[int, list] = {}
    for _is_emsr, p in plan:
        taken.setdefault(p.page, []).append(pymupdf.Rect(p.rect) + (-PAD, -PAD, PAD, PAD))
    maps = {number: free_space.ink_map(doc[number]) for number in taken}      # vor den Kommentaren
    for _is_emsr, p in plan:                     # vom Nutzer gesetzte Lagen freihalten
        key = f"{p.tag.type}|{p.tag.tag}|{p.page}|{p.occurrence}"
        key = f"{emsr.LAYER}|{key}" if _is_emsr else key
        if key in placed:
            x, y = placed[key]
            taken[p.page].append(pymupdf.Rect(x, y, x + 150, y + 4 * LINE))
    out, reserved = [], False
    for is_emsr, p in sorted(plan, key=lambda h: (h[0], h[1].page, round(h[1].rect[1]), h[1].rect[0])):
        page = doc[p.page]
        box = pymupdf.Rect(p.rect) + (-PAD, -PAD, PAD, PAD)
        if is_emsr and not reserved:     # Platz der Pos.-Nr. (Redline) freihalten; die Multi-Tags liegen schon
            reserved = True
            for _kind, q in plan:
                frame = pymupdf.Rect(q.rect) + (-PAD, -PAD, PAD, PAD)
                taken[q.page].append(pymupdf.Rect(frame.x1, frame.y0 - 10, frame.x1 + 20, frame.y0))
        if is_emsr:
            full = labels[(p.tag.type, p.tag.tag)]
            gap = [""] if any("\n" in entry for entry in full) else []    # Leerzeile zwischen mehrzeiligen Eintraegen
            lines = []
            for entry in full[:MAX_LINES]:
                lines += (gap if lines else []) + entry.split("\n")
            if len(full) > MAX_LINES:
                lines.append(f"... (+{len(full) - MAX_LINES} weitere, siehe Kommentar)")
        else:
            multi = multis[(p.tag.type, p.tag.tag)]
            lines = multi.lines()
        width = max(pymupdf.get_text_length(t, "helv", FONT_SIZE) for t in lines) + 8
        height = LINE * len(lines) + 4
        x, y, near = free_space.find_spot(maps[p.page], box, width, height, page.rect, taken[p.page])
        taken[p.page].append(pymupdf.Rect(x, y, x + width, y + height))
        key = f"{p.tag.type}|{p.tag.tag}|{p.page}|{p.occurrence}"
        if is_emsr:
            key = f"{emsr.LAYER}|{key}"
        moved = key in placed
        if moved:
            x = max(0.0, min(placed[key][0], page.rect.width - width))
            y = max(0.0, min(placed[key][1], page.rect.height - height))
        if is_emsr:
            content = ("\n\n" if gap else "\n").join(full)
        else:
            content = "\n".join([MULTI_NOTE if multi.marked else "Doppelter Tag", *multi.database_lines(),
                                 *lines[len(lines) - 1:] * multi.tag.duplicate])
        out.append(Note(key, p.page, p.tag.tag, tuple(box), (x, y, x + width, y + height), lines, content, moved,
                        moved or not near, is_emsr,
                        is_emsr and (p.tag.duplicate or (p.tag.type, p.tag.tag) in multis
                                     or (p.tag.type, p.tag.tag) in red)))
    return out


def notes_for(result: PdfResult, link: DataLink, file_value=None, value_of: Callable[[Tag], str] = lambda t: t.tag,
              store=None, placed: dict | None = None, with_emsr: bool = False, checker=None) -> list[Note]:
    """Eintraege einer PDF (fuer den Viewer); ``with_emsr`` = auch die blauen EMSR-TAG-Eintraege."""
    tags, store = _visible(result, store)
    checker = list_check.bind(checker, result)
    marked = marked_tags(tags, store)
    found = find_multi_tags(link, marked, file_value, value_of)
    extra = emsr.entries(result, link, marked, file_value, value_of, store, checker) if with_emsr else []
    if not found and not extra:
        return []
    with pymupdf.open(result.path) as doc:
        return layout_notes(doc, found, placed, extra)


def leader(note: Note) -> tuple[tuple[float, float], tuple[float, float]]:
    """Linie vom Tag-Rahmen zum Textfeld (jeweils naechster Punkt)."""
    def nearest(rect, x, y):
        return min(max(x, rect[0]), rect[2]), min(max(y, rect[1]), rect[3])

    r = note.rect
    start = nearest(note.box, (r[0] + r[2]) / 2, (r[1] + r[3]) / 2)
    return start, nearest(r, *start)


def add_callout(page, note: Note, ocg: int = 0) -> None:
    """Eintrag (rot oder blau) als Callout: Text und Linie sind ein Kommentar - verschiebt man das Textfeld im PDF-Programm,
    bleibt die Linienspitze am Tag und die Linie wandert mit."""
    derotate = page.derotation_matrix
    text = "\n".join(note.lines)
    tip, end = leader(note)
    label = page.add_freetext_annot(
        pymupdf.Rect(note.rect) * derotate, text, fontsize=FONT_SIZE, text_color=_rgb(note.color), rotate=page.rotation,
        callout=(pymupdf.Point(tip) * derotate, pymupdf.Point(end) * derotate),
        line_end=pymupdf.PDF_ANNOT_LE_NONE, border_width=0.8,
        fill_color=(1, 1, 1))                          # weiss, keine Farbflaeche
    label.set_info(title=AUTHOR, subject=f"{emsr.LAYER if note.emsr else 'Multi Tag'} – {note.tag}",
                   content=note.content if note.emsr else text)
    if ocg:
        label.set_oc(ocg)
    label.update()


def database_multi(link: DataLink, tags: list[Tag], file_value=None,
                   value_of: Callable[[Tag], str] = lambda t: t.tag) -> list[MultiTag]:
    """Nur die Tags, die in der Datenbank mehrfach stehen (mit „?“) - Befund fuer Redline und Review-Excel."""
    return [m for m in find_multi_tags(link, tags, file_value, value_of) if m.marked]


def comments(link: DataLink, result: PdfResult, file_value=None,
             value_of: Callable[[Tag], str] = lambda t: t.tag) -> dict[tuple, str]:
    """{(Typ, Tag): Review-Text} der Datenbank-Multi-Tags einer PDF (Review-Excel)."""
    return {(m.tag.type, m.tag.tag): f"{MULTI_NOTE}: " + "; ".join(" ".join(line.split()) for line in m.database_lines())
            for m in database_multi(link, result.tags, file_value, value_of)}


def write_multitag_pdf(result: PdfResult, out_path: str | Path, link: DataLink, file_value=None,
                       value_of: Callable[[Tag], str] = lambda t: t.tag, store: ReviewStore | None = None,
                       layer: bool | None = None, placed: dict | None = None, table: bool | review_table.View = False,
                       monochrome: bool = False, checker=None, keep_all: bool = False) -> int | None:
    """Kopie der PDF mit rotem Rahmen und rotem Text je Fundstelle eines doppelten Tags; die uebrigen Tags wie im
    Viewer umrahmt (gruen korrekt, rot fehlerhaft). ``keep_all``: auch PDFs ohne Multi-Tag ausgeben. Aus dem Review genommene und
    „No Tag“-Eintraege bleiben frei. ``table`` haengt die Tabelle aller Reviewpunkte an. Rueckgabe: Anzahl
    Fundstellen; ``None`` = nichts zu zeigen, keine Datei geschrieben."""
    tags, store = _visible(result, store)
    checker = list_check.bind(checker, result)
    found = find_multi_tags(link, marked_tags(tags, store), file_value, value_of)
    notes_by_tag = {(m.tag.type, m.tag.tag): m.database_lines() or [f"{m.tag.count}× in dieser PDF"] for m in found}
    for k, remark in list_check.remarks(link, marked_tags(tags, store), file_value, value_of).items():
        notes_by_tag.setdefault(k, []).append(remark)
    view = table if isinstance(table, review_table.View) else None
    review = review_table.build(result, tags, store, notes_by_tag, view, checker) if table else None
    extra = emsr.entries(result, link, marked_tags(tags, store), file_value, value_of, store, checker)
    if not found and not review and not keep_all:
        return None
    red = _rgb(LIGHT.err)
    layer = review_layer_enabled() if layer is None else layer
    with pymupdf.open(result.path) as doc:
        if monochrome:
            mono.make_monochrome(doc)
        ocg = doc.add_ocg(f"MultiTag_{datetime.now():%d.%m.%Y}", on=True) if layer else 0
        notes = layout_notes(doc, found, placed, extra)
        blue_layer = doc.add_ocg(emsr.LAYER, on=True) if extra else 0
        listed = {(m.tag.type, m.tag.tag) for m in found}
        alerts = {(n, tuple(r)) for t, _lines, is_red in extra if is_red for n, r in t.hits}
        others = [t for t in marked_tags(tags, store) if (t.type, t.tag) not in listed]
        for groups, color, state in zip(status_hits(others, store, checker), (_rgb(LIGHT.ok), red),
                                        ("Tag korrekt", "Tag fehlerhaft")):
            for hits in groups:
                for number, rect in hits:
                    page = doc[number]
                    if state == "Tag fehlerhaft" or (number, tuple(rect)) in alerts:
                        red_text(page, rect, ocg)                      # Tag-Schrift rot
                    frame = page.add_rect_annot((pymupdf.Rect(rect) + (-PAD, -PAD, PAD, PAD)) * page.derotation_matrix)
                    frame.set_colors(stroke=color)
                    frame.set_border(width=BORDER)
                    frame.set_info(title=AUTHOR, subject=state, content=state)
                    if ocg:
                        frame.set_oc(ocg)
                    frame.update()
        for note in notes:
            page = doc[note.page]
            if note.emsr:                          # Rahmen ums Tag ist schon da (gruen bzw. rot)
                add_callout(page, note, blue_layer)
                continue
            derotate = page.derotation_matrix      # Positionen = sichtbare Lage, Annotationen ungedreht
            frame = page.add_rect_annot(pymupdf.Rect(note.box) * derotate)
            frame.set_colors(stroke=red, fill=_rgb(DIRTY))      # doppelte Tags: hellgelb hinterlegt
            frame.set_border(width=BORDER)
            frame.set_blendmode(pymupdf.PDF_BM_Multiply)        # Plotlinien und Schrift bleiben sichtbar
            frame.set_info(title=AUTHOR, subject=f"Multi Tag – {note.tag}", content=note.content)
            if ocg:
                frame.set_oc(ocg)
            frame.update()
            red_text(page, pymupdf.Rect(note.box) + (PAD, PAD, -PAD, -PAD), ocg)
            add_callout(page, note, ocg)
        if stamp.enabled():
            taken: dict = {}
            for note in notes:
                taken.setdefault(note.page, []).extend([pymupdf.Rect(note.rect), pymupdf.Rect(note.box)])
            stamp.apply(doc, "multi", result, taken, emsr=bool(extra), placed=placed)
        review_table.append(doc, result.name, review, ocg)
        doc.save(out_path, garbage=3, deflate=True)
    return sum(1 for note in notes if not note.emsr)
