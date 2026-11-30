"""Redline-PDF: Kopie des Plots mit PDF-Kommentaren (Annotationen) an jeder erkannten Tag-Fundstelle.

Das Original bleibt unveraendert. Jede Fundstelle bekommt einen Rahmen mit Kommentar (Autor, Betreff "Pos. n - Tag",
Text) - in Acrobat/Bluebeam/PDF-XChange in der Kommentarliste. Die Pos.-Nr. ist dieselbe wie in der Review-Excel
(``review.positions``). Farben und Rahmen wie im Viewer der App: korrekte Tags gruen, fehlerhafte (Review "Korrektur
erforderlich" bzw. im Projektmodus Abweichung) rot, doppelte Tags (Anzahl > 1 auf der Seite) zusaetzlich gelb
hinterlegt; neben jedem Rahmen steht die Pos.-Nr. in Rahmenfarbe. Oben links steht ein Uebersichtskommentar.
Tags mit Review "No Tag" werden nicht gekennzeichnet; die Pos.-Nr. der uebrigen bleiben wie in der Review-Excel.
Mit Importliste (``multi``) gelten Tags, die in der Datenbank mehrfach stehen („?“), als fehlerhaft: rot, hellgelb,
Review-Text im Kommentar und sichtbarer Eintrag wie in der Multi-Tag-PDF - ausser der Review hat sie angenommen
(„OK“, „Nicht relevant“).

Optional (Einstellung "Layer fuer Review im PDF", Standard an) liegen alle Kommentare auf einer eigenen PDF-Ebene
(Optional Content Group) ``Review_TT.MM.JJJJ`` - in Acrobat/PDF-XChange/Bluebeam unter "Ebenen" ein- und ausblendbar."""
from __future__ import annotations

import json
from collections import Counter
from datetime import datetime
from pathlib import Path

import pymupdf
from main_gui_kit.theme import LIGHT

from ..paths import config_dir
from . import mono, review_table, type_filter
from .extract import PdfResult, Tag
from .review import positions
from .review_store import REVIEW_ACCEPTED, ReviewStore, is_dismissed, is_faulty, marked_tags, open_tags
from . import stamp

AUTHOR = "P3D PDF Reader"
DIRTY = "#FFF2CC"              # = gui.appearance.DEFAULT_DIRTY (doppelte Tags; appearance importiert Qt)
PAD = 3.0                      # Abstand des Rahmens um den Text (PDF-Punkte), wie im Web-Viewer
BORDER = 1.5                   # Rahmenbreite wie im Viewer
LAYER_KEY = "redline_review_layer"   # config/state.json (Desktop: Projekt › Einstellungen; gilt auch fuer den Web-Server)


def review_layer_enabled() -> bool:
    """Einstellung "Layer fuer Review im PDF" (Standard an); ohne Qt lesbar, damit auch der Web-Server sie nutzt."""
    try:
        data = json.loads((config_dir() / "state.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return True
    return bool(data.get(LAYER_KEY, True)) if isinstance(data, dict) else True


def review_layer_name(when: datetime | None = None) -> str:
    return f"Review_{(when or datetime.now()):%d.%m.%Y}"


def _rgb(hex_color: str) -> tuple[float, float, float]:
    h = hex_color.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def red_text(page, rect, ocg: int = 0) -> None:
    """Tag-Schrift der Zeichnung rot: die Zeichen im Bereich werden an gleicher Stelle rot nachgeschrieben (1.0.94).
    Ohne Flaeche und Fuellmodus - eine rote Flaeche im Modus „Aufhellen“ verdeckte die Tags z. B. in PDF-XChange
    komplett. Steht im Seiteninhalt (nicht als Kommentar). ``rect`` = Textrechteck in sichtbarer Lage; Schrift ohne
    Textebene (nur Linien) bleibt unveraendert."""
    area = pymupdf.Rect(rect) * page.derotation_matrix             # Textlage und Einfuegen: ungedrehte Seite
    area.normalize()
    chars = []
    for block in page.get_text("rawdict", flags=pymupdf.TEXTFLAGS_RAWDICT & ~pymupdf.TEXT_PRESERVE_IMAGES)["blocks"]:
        for line in block.get("lines", []):
            dx, dy = line["dir"]
            turn = (0 if dx > 0 else 180) if abs(dx) >= abs(dy) else (90 if dy < 0 else 270)
            for span in line["spans"]:
                font = "hebo" if span["flags"] & pymupdf.TEXT_FONT_BOLD else "helv"     # masshaltig zu Arial
                for char in span["chars"]:
                    box = pymupdf.Rect(char["bbox"])
                    if char["c"].strip() and pymupdf.Point((box.x0 + box.x1) / 2, (box.y0 + box.y1) / 2) in area:
                        chars.append((char["origin"], char["c"], span["size"], font, turn))
    if not chars:
        return
    if not page.is_wrapped:
        page.wrap_contents()
    red = _rgb(LIGHT.err)
    shape = page.new_shape()
    for origin, text, size, font, turn in chars:
        shape.insert_text(origin, text, fontsize=size, fontname=font, color=red, fill=red, rotate=turn,
                          render_mode=2, border_width=0.03, oc=ocg)     # leichte Kontur deckt das Schwarz ab
    shape.commit()


def write_redline(result: PdfResult, out_path: str | Path, tags: list[Tag] | None = None,
                  store: ReviewStore | None = None, checker=None, layer: bool | None = None,
                  table: bool | review_table.View = False, monochrome: bool = False, multi: tuple | None = None,
                  placed: dict | None = None, emsr_input: tuple | None = None) -> int:
    """Redline-PDF schreiben. ``tags`` = Auswahl (z. B. gefilterte Tabelle), sonst alle Tags. ``store`` = Review-Eintraege
    der PDF (sonst der gespeicherte Stand), ``checker`` = Projektpruefung (Projektmodus). ``layer`` = Kommentare auf die
    Ebene ``Review_TT.MM.JJJJ`` legen (``None`` = Einstellung). ``multi`` = (Datenlink mit „?“, Dateiwert, Wert je Tag), ``placed`` = eigene Positionen der Eintraege.
    ``emsr_input`` = dieselben Angaben nur fuer die blauen EMSR-TAG-Eintraege (``None`` = wie ``multi``).
    Rueckgabe: Anzahl Rahmen."""
    tags = type_filter.apply(result.tags if tags is None else tags)
    out_path = Path(out_path)
    if store is None:
        try:
            store = ReviewStore(result.path)
        except OSError:
            store = None
    if callable(getattr(store, "visible", None)):
        tags = store.visible(tags)                   # aus dem Review genommene Tags nicht markieren (1.0.43)
    from . import emsr, list_check, multitag         # erst hier: multitag nutzt Funktionen dieses Moduls
    checker = list_check.bind(checker, result)       # Projektmodus: auch „?“ im Listenwert ist ein Befund
    forced = getattr(checker, "is_forced", None)

    def accepted(tag) -> bool:                       # „OK“ nimmt einen erzwungenen Befund nicht an
        return (store is not None and store.values(tag.type, tag.tag)[0] in REVIEW_ACCEPTED
                and (is_dismissed(store, tag) or not (forced and forced(tag.type, tag.tag))))

    found = []
    if multi is not None:
        link, file_value, value_of = multi
        found = [m for m in multitag.database_multi(link, open_tags(tags, store), file_value, value_of)
                 if not accepted(m.tag)]
    database = {(m.tag.type, m.tag.tag): m.database_lines() for m in found}
    linked = emsr_input or multi
    remarks = list_check.remarks(linked[0], marked_tags(tags, store), linked[1], linked[2]) if linked else {}
    table_notes = {k: list(v) for k, v in database.items()}
    for k, remark in remarks.items():
        table_notes.setdefault(k, []).append(remark)
    review = review_table.build(result, tags, store, table_notes, view=table if isinstance(table, review_table.View)
                                else None, checker=checker) if table else None   # vor „No Tag“ weglassen
    ok, bad, dirty = _rgb(LIGHT.ok), _rgb(LIGHT.err), _rgb(DIRTY)
    marked = marked_tags(tags, store)                # Review "No Tag": nicht kennzeichnen
    shown = {(t.type, t.tag) for t in marked}
    faulty = {(t.type, t.tag) for t in marked if is_faulty(t, store, checker)} | set(database)
    dismissed = {(t.type, t.tag) for t in marked if is_dismissed(store, t)}
    # Pos.-Nr. ueber alle Tags vergeben (gleich wie in der Review-Excel), erst danach "No Tag" weglassen
    items = [p for p in positions(tags) if (p.tag.type, p.tag.tag) in shown]
    unmarked = len(tags) - len(marked)
    tags = marked
    extra = emsr.entries(result, linked[0], marked, linked[1], linked[2], store, checker) if linked else []
    layer = review_layer_enabled() if layer is None else layer
    with pymupdf.open(result.path) as doc:
        if monochrome:
            mono.make_monochrome(doc)                    # vor den Kommentaren: diese behalten ihre Farben
        ocg = doc.add_ocg(review_layer_name(), on=True) if layer else 0
        notes = multitag.layout_notes(doc, found, placed, extra)   # vor den Rahmen: freie Flaechen der Zeichnung
        blue_layer = doc.add_ocg(emsr.LAYER, on=True) if extra else 0
        alerts = {(t.type, t.tag) for t, _lines, red in extra if red}      # „?“ im Listenwert, nicht in der Liste

        def done(annot) -> None:
            if ocg:
                annot.set_oc(ocg)
            annot.update()

        for p in items:
            page = doc[p.page]                          # Fundstelle auf ihrer Seite (mehrseitige Plots)
            # Tag-Positionen liegen in der sichtbaren (gedrehten) Lage, Annotationen erwartet PyMuPDF ungedreht
            derotate = page.derotation_matrix
            wrong = (p.tag.type, p.tag.tag) in faulty
            color = bad if wrong else ok                # gruen = Pruefung bestanden (auch mit EMSR-TAG)
            box = pymupdf.Rect(p.rect) + (-PAD, -PAD, PAD, PAD)
            annot = page.add_rect_annot(box * derotate)
            listed = database.get((p.tag.type, p.tag.tag))
            double = p.total > 1 and (p.tag.type, p.tag.tag) not in dismissed
            annot.set_colors(stroke=color, fill=dirty if double or listed is not None else None)
            annot.set_border(width=BORDER)
            if double or listed is not None:
                annot.set_blendmode(pymupdf.PDF_BM_Multiply)     # gelb hinterlegt, Plotlinien bleiben sichtbar
            text = f"Pos. {p.pos}\nTyp: {p.tag.type}\nTag: {p.tag.tag}"
            if doc.page_count > 1:
                text += f"\nSeite: {p.page + 1}"
            if wrong:
                text += "\nStatus: fehlerhaft"
            if listed is not None:
                text += "\n" + "\n".join([multitag.MULTI_NOTE, *listed])
            if (p.tag.type, p.tag.tag) in remarks:
                text += "\n" + remarks[(p.tag.type, p.tag.tag)]
            if p.total > 1:
                text += f"\nDoppelter Tag: Fundstelle {p.occurrence} / {p.total} auf dieser Seite"
            annot.set_info(title=AUTHOR, subject=f"Pos. {p.pos} – {p.tag.tag}", content=text)
            done(annot)
            if wrong or double or listed is not None or (p.tag.type, p.tag.tag) in alerts:
                red_text(page, p.rect, ocg)
            label = page.add_freetext_annot(
                pymupdf.Rect(box.x1 + 1, box.y0 - 9, box.x1 + 1 + 8 + 5 * len(str(p.pos)), box.y0) * derotate,
                str(p.pos), fontsize=6, text_color=color, rotate=page.rotation)
            label.set_info(title=AUTHOR, subject=f"Pos. {p.pos}")      # content = angezeigter Text (die Nummer)
            done(label)
        for note in notes:
            multitag.add_callout(doc[note.page], note, blue_layer if note.emsr else ocg)
        per_type = Counter(t.type for t in tags)
        dups = sum(1 for t in tags if t.duplicate)
        summary = (f"{AUTHOR} – Redline\nDatei: {result.name}\nErstellt: {datetime.now():%Y-%m-%d %H:%M}\n"
                   f"Tags: {len(tags)} ({', '.join(f'{k} {v}' for k, v in sorted(per_type.items()))})\n"
                   f"Positionen: {len(items)} (Pos.-Nr. wie in der Review-Excel)\n"
                   f"Rahmen grün = korrekt, rot = fehlerhaft: {len(faulty)} Tag(s)\n"
                   f"Doppelte Tags (gelb hinterlegt): {dups}"
                   + (f"\nMulti-Tag in der Datenbank (rot, mit Eintrag): {len(found)}" if multi is not None else "")
                   + (f"\nEMSR-TAG (blau, Ebene „{emsr.LAYER}“): {len(extra)} Tag(s)" if extra else "")
                   + (f"\nReview „No Tag“ (nicht markiert): {unmarked}" if unmarked else "")
                   + (f"\nEbene: {review_layer_name()}" if ocg else ""))
        page = doc[0]
        note = page.add_text_annot(pymupdf.Point(20, 20) * page.derotation_matrix, summary, icon="Note")
        note.set_info(title=AUTHOR, subject="Übersicht")
        done(note)
        if stamp.enabled():                          # Stempel und „NUR ZUM REVIEW“ (vor den Tabellenseiten)
            taken: dict = {}
            for n in notes:
                taken.setdefault(n.page, []).extend([pymupdf.Rect(n.rect), pymupdf.Rect(n.box)])
            stamp.apply(doc, "redline_multi" if found else "redline", result, taken, emsr=bool(extra), placed=placed)
        review_table.append(doc, result.name, review, ocg)
        doc.save(out_path, garbage=3, deflate=True)
    return len(items)
