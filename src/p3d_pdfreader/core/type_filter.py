"""Prueftypen (1.0.58): Vorfilter fuer die gesamte Pruefung - nicht gewaehlte Tag-Typen erscheinen in keiner Tabelle,
Markierung und Ausgabe. Gemerkt werden die **abgewaehlten** Typen (``state.json``), damit neue Typen (eigene Muster)
mitgeprueft werden. Wirkt nur in dem Prozess, der ``activate`` aufruft (Desktop-App; der Web-Server waehlt je Anfrage mit ``using``).
Ohne Qt."""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar

STATE_KEY = "check_types_excluded"      # config/state.json
_excluded: frozenset[str] = frozenset()
_override: ContextVar["frozenset[str] | None"] = ContextVar("check_types_excluded", default=None)


def activate(excluded) -> None:
    global _excluded
    _excluded = frozenset(str(t) for t in (excluded or []))


@contextmanager
def using(names):
    """Prueftypen nur fuer diesen Aufruf bzw. Thread (Web-Server: jede Anfrage hat ihre eigene Auswahl)."""
    token = _override.set(frozenset(str(t) for t in (names or [])))
    try:
        yield
    finally:
        _override.reset(token)


def excluded() -> frozenset[str]:
    own = _override.get()
    return _excluded if own is None else own


def apply(tags) -> list:
    """Nur die Tags der gewaehlten Prueftypen."""
    off = excluded()
    return [t for t in tags if t.type not in off] if off else list(tags)


def dropped(tags) -> list:
    """Die abgewaehlten Tags (z. B. damit ihre Importzeilen nicht als „fehlt im PDF“ gelten)."""
    off = excluded()
    return [t for t in tags if t.type in off] if off else []
