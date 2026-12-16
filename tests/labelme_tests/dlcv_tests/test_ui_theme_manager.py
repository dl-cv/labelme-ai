from unittest import mock

import pytest
from qtpy import QtCore
from qtpy import QtWidgets

from labelme.dlcv.dlcv_translator import dlcv_tr
from labelme.dlcv.ui_theme_manager import UiThemeManager


@pytest.fixture
def theme_manager(qtbot, tmp_path):
    window = QtWidgets.QMainWindow()
    qtbot.addWidget(window)
    settings = QtCore.QSettings(
        str(tmp_path / "settings.ini"), QtCore.QSettings.IniFormat
    )
    settings.clear()
    return UiThemeManager(window, settings), settings


def test_default_theme_is_modern(theme_manager):
    manager, settings = theme_manager

    assert settings.value("ui/theme") is None
    assert manager.get_saved_theme() == "modern"

    manager.set_theme = mock.Mock()
    manager.apply_from_settings()
    manager.set_theme.assert_called_once_with(
        "modern", persist=False, notify=False
    )


def test_theme_menu_uses_native_name(theme_manager, monkeypatch):
    manager, settings = theme_manager
    settings.setValue("ui/theme", "classic")
    assert manager.get_saved_theme() == "classic"
    menu = QtWidgets.QMenu()
    monkeypatch.setattr(dlcv_tr, "lang", "zh-Hans")
    theme_menu = manager.install_to_setting_menu(menu)
    actions = theme_menu.actions()
    assert [action.text() for action in actions] == ["新版UI（现代）", "原版UI（原生）"]
    assert [(action.data(), action.isChecked()) for action in actions] == [
        ("modern", False), ("classic", True),
    ]


def test_modern_titles_are_created_before_window_is_shown(theme_manager):
    manager, _ = theme_manager
    dock = QtWidgets.QDockWidget("设置面板", manager.main_window)
    dock.setWidget(QtWidgets.QListWidget())
    manager.main_window.addDockWidget(QtCore.Qt.RightDockWidgetArea, dock)
    assert not dock.isVisible()
    manager._apply_modern_dock_title_bars(True)
    title = dock.titleBarWidget()
    assert title is not None
    label = title.findChild(QtWidgets.QLabel, "dlcvDockTitleLabel")
    assert label.text() == "设置面板"
    assert title.height() >= label.fontMetrics().height() + 6
    manager._apply_modern_dock_title_bars(False)
    assert dock.titleBarWidget() is None


def test_modern_theme_skips_redundant_set_style(qapp, qtbot, tmp_path, monkeypatch):
    previous_sheet = qapp.styleSheet()
    previous_style = qapp.style().objectName()
    previous_theme_attr = getattr(qapp, "_dlcv_theme_style", None)
    try:
        window1 = QtWidgets.QMainWindow()
        window2 = QtWidgets.QMainWindow()
        qtbot.addWidget(window1)
        qtbot.addWidget(window2)
        settings = QtCore.QSettings(
            str(tmp_path / "theme.ini"), QtCore.QSettings.IniFormat
        )
        UiThemeManager(window1, settings).set_theme("modern", persist=False, notify=False)
        style = qapp.style()
        assert (
            style.objectName().lower() == "fusion"
            or (
                style.metaObject().className() == "QStyleSheetStyle"
                and qapp._dlcv_theme_style == "fusion"
            )
        )
        assert qapp.styleSheet()

        calls = []
        monkeypatch.setattr(qapp, "setStyle", lambda style: calls.append(("style", style)))
        monkeypatch.setattr(qapp, "setStyleSheet", lambda sheet: calls.append(("sheet", sheet)))

        UiThemeManager(window2, settings).set_theme("modern", persist=False, notify=False)
        assert calls == []
    finally:
        if previous_style:
            qapp.setStyle(previous_style)
        qapp.setStyleSheet(previous_sheet)
        qapp._dlcv_theme_style = previous_theme_attr
