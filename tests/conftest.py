"""Nach jedem Test im Hauptthread aufraeumen.

Viele Tests lassen Hauptfenster und Dialoge liegen. Raeumt Python sie spaeter in einem anderen Thread weg (z. B. in
einem Anfrage-Thread des Web-Servers), werden Qt-Objekte ausserhalb des GUI-Threads zerstoert - der Testprozess
stuerzt dann ab (access violation). Hier werden sie sofort und im Hauptthread freigegeben."""
import gc

import pytest


@pytest.fixture(autouse=True)
def _release_qt_objects():
    yield
    from PySide6.QtCore import QEvent
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance()
    if app is not None:
        app.sendPostedEvents(None, QEvent.DeferredDelete)
    gc.collect()
