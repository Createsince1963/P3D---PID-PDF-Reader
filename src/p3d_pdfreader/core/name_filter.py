"""Filter aus den PDF-Namen (1.0.71): der Name wird an „-“ und „_“ geteilt, je Teil gibt es eine Werteliste - nur
fuer Teile, in denen mehr als ein Wert vorkommt. ``.pdf`` und ein Kopie-Zusatz „ (2)“ zaehlen nicht. Ohne Qt."""
from __future__ import annotations

import re
from collections import Counter

NONE = "(ohne)"                        # der Name hat diesen Teil nicht
_COPY = re.compile(r"\s*\(\d+\)$")
_SPLIT = re.compile(r"[-_]")


def parts(name: str) -> list[str]:
    text = str(name)
    if text.casefold().endswith(".pdf"):
        text = text[:-4]
    return [p.strip() for p in _SPLIT.split(_COPY.sub("", text))]


def value(split: list[str], position: int) -> str:
    return split[position] if position < len(split) and split[position] else NONE


def segments(names: list[str]) -> list[tuple[int, list[tuple[str, int]]]]:
    """[(Position ab 0, [(Wert, Anzahl PDFs)])] - nur Positionen mit mindestens zwei verschiedenen Werten."""
    split = [parts(n) for n in names]
    out = []
    for position in range(max((len(s) for s in split), default=0)):
        counts = Counter(value(s, position) for s in split)
        if len(counts) > 1:
            out.append((position, sorted(counts.items(), key=lambda kv: (kv[0] == NONE, kv[0].casefold()))))
    return out


def matches(name: str, selection: dict[int, set]) -> bool:
    """Passt der Name zur Auswahl ``{Position: erlaubte Werte}``? Positionen ohne Auswahl sind frei."""
    if not selection:
        return True
    split = parts(name)
    return all(value(split, position) in allowed for position, allowed in selection.items())


def prune(selection: dict[int, set], names: list[str]) -> dict[int, set]:
    """Auswahl auf vorhandene Werte begrenzen (nach neuem Scan); leer gewordene Positionen fallen weg."""
    present = {position: {v for v, _n in values} for position, values in segments(names)}
    out = {position: set(allowed) & present.get(position, set()) for position, allowed in selection.items()}
    return {position: allowed for position, allowed in out.items() if allowed}
