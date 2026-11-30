"""Ablage der Bulk-Ausgaben (1.1.1): ``Review_<Zeit>/Projekt|WPO/<Name>|Ersteller/<Name>/Redline|MultiTag|Excel``.

Jede Ausgabe wird einmal erzeugt und fuer weitere Ablagen kopiert. Ordner bleiben nur, wenn eine Datei darin liegt."""
from __future__ import annotations

import re
import shutil
from collections import Counter
from pathlib import Path
from typing import Callable, Iterable

PROJECT, WPO, AUTHOR = "Projekt", "WPO", "Ersteller"
STORES = (PROJECT, WPO, AUTHOR)                       # Reihenfolge wie im Dialog
REDLINE, MULTITAG, EXCEL = "Redline", "MultiTag", "Excel"


def safe_name(name: str, fallback: str) -> str:
    """Ordnername ohne die unter Windows verbotenen Zeichen."""
    return re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "_", str(name or "")).strip(" .") or fallback


def wpo_name(values: Iterable[str], checked: str) -> str:
    """Haeufigstes WPO der Tags; ein leeres zaehlt wie „Checked“ aus dem Schriftfeld (so fuellt es auch Autofill)."""
    checked = str(checked or "").strip()
    found = Counter(w for v in values if (w := str(v or "").strip() or checked))
    return found.most_common(1)[0][0] if found else checked


def unique_stems(paths: Iterable[Path]) -> dict:
    """``{Pfad: Namensstamm}``; gleichnamige PDFs aus verschiedenen Ordnern bekommen ``_2``, ``_3``."""
    out, used = {}, set()
    for path in paths:
        stem, n = path.stem, 1
        while stem.casefold() in used:
            n += 1
            stem = f"{path.stem}_{n}"
        used.add(stem.casefold())
        out[path] = stem
    return out


def folders(stores: Iterable[str], groups: dict, kind: str) -> list[tuple[str, Path]]:
    """``[(Ablage, relativer Ordner)]`` einer PDF. ``groups``: {Ablage: Ordnername} fuer WPO und Ersteller."""
    chosen = set(stores)
    return [(s, Path(s, kind) if s == PROJECT else Path(s, groups[s], kind)) for s in STORES if s in chosen]


def _prune(folder: Path, root: Path) -> None:
    """Leere Ordner bis unterhalb von ``root`` wieder entfernen."""
    while folder != root:
        try:
            folder.rmdir()
        except OSError:
            return
        folder = folder.parent


def deliver(write: Callable[[Path], object], targets: list[Path], root: Path) -> tuple[object, list[Path]]:
    """``write`` erzeugt die erste Datei, die uebrigen sind Kopien. Rueckgabe: (Ergebnis von ``write``, Dateien).
    Erzeugt ``write`` nichts (oder scheitert es), bleibt kein leerer Ordner zurueck."""
    first = targets[0]
    first.parent.mkdir(parents=True, exist_ok=True)
    try:
        value = write(first)
    finally:
        if not first.is_file():
            _prune(first.parent, root)
    if not first.is_file():
        return value, []
    for other in targets[1:]:
        other.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(first, other)
    return value, list(targets)
