"""1.0.86: Admin-Modul (Sperren, Lizenzgrenze, Web im Admin-Dialog) und Englisch als Standardsprache."""
from __future__ import annotations

import os
from dataclasses import dataclass, field

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication, QTabWidget  # noqa: E402


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path))


def _save(function, *args):
    from p3d_pdfreader.admin import config
    con = config.connect()
    try:
        function(con, *args)
    finally:
        con.close()


@dataclass
class _Result:
    tags: list = field(default_factory=list)


def test_without_admin_entry_everything_is_allowed():
    from p3d_pdfreader.admin import config
    results = [_Result([1, 2, 3])]
    assert config.status().badge == "FULL" and config.locked_keys() == set()
    assert config.cut_results(results) is results
    assert not config.SEC.check_password("falsch")


def test_licence_limit_cuts_over_all_pdfs_and_expiry_locks_outputs():
    from p3d_pdfreader.admin import config
    _save(config.SEC.save, 4)
    cut = config.cut_results([_Result([1, 2, 3]), _Result([4, 5, 6])])
    assert [r.tags for r in cut] == [[1, 2, 3], [4]]
    assert config.cut_tags(list(range(9))) == [0, 1, 2, 3]
    _save(config.SEC.save, "ALL", "starts", 1)
    for _ in range(3):
        _save(config.SEC.register_start)
    assert config.status().expired and set(config.OUTPUTS) <= config.locked_keys()


def test_locked_areas_are_disabled_and_stay_disabled(app):
    from p3d_pdfreader.admin import config
    from p3d_pdfreader.gui import admin_ui
    from p3d_pdfreader.gui.main_window import MainWindow
    w = MainWindow(app, "test")
    try:
        assert w.ribbon.buttons["redline"].isEnabled()
        _save(config.SEC.save_locked_tabs, ["redline", "edit"])
        admin_ui.apply_locks(w)
        assert not w.ribbon.buttons["redline"].isEnabled() and not w.page.edit_button.isEnabled()
        w.page.save_button.setEnabled(True)                 # der Code schaltet selbst wieder ein
        assert not w.page.save_button.isEnabled()
        _save(config.SEC.save_locked_tabs, [])
        admin_ui.apply_locks(w)
        assert w.ribbon.buttons["redline"].isEnabled() and w.page.edit_button.isEnabled()
    finally:
        w.close()


def test_web_server_moved_into_admin_dialog(app):
    from p3d_pdfreader.admin import config
    from p3d_pdfreader.gui import admin_ui
    from p3d_pdfreader.gui.main_window import MainWindow
    w = MainWindow(app, "test")
    con = config.connect()
    try:
        assert "admin" in w.ribbon.buttons and not any(k.startswith("web_") for k in w.ribbon.buttons)
        dialog = admin_ui.AdminDialog(w, con)
        assert dialog.findChild(QTabWidget).count() == 4
        assert set(dialog.web_buttons) == {"web_server", "web_https", "web_open", "web_report"}
        assert dialog.r_all.isChecked()                     # ohne Eintrag: Vollversion vorgewaehlt
        dialog.done(0)
        assert w.web_dialog_buttons == {}
    finally:
        con.close()
        w.close()


def test_web_server_refused_when_locked():
    from p3d_pdfreader.admin import config
    from p3d_pdfreader.web.server import admin_refusal
    assert admin_refusal() == ""
    _save(config.SEC.save_locked_tabs, ["web"])
    assert admin_refusal()


def test_default_language_is_english_source_stays_german():
    from p3d_pdfreader import i18n
    assert i18n.saved_language() == "en"
    assert i18n.tr("Nur Abweichungen", "en") == "Deviations only"
    assert i18n.tr("Nur Abweichungen", "fr") == "Écarts uniquement"
    assert i18n.tr("Deviations only", "de") == "Nur Abweichungen"
