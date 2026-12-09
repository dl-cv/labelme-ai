"""标注保存设置的非交互组件验证。"""

from types import SimpleNamespace

import pytest
from qtpy import QtCore
from qtpy import QtWidgets

from labelme.config import get_config
from labelme.dlcv.store import STORE
from labelme.dlcv.widget.setting_dock import SettingDock


@pytest.fixture(autouse=True)
def isolated_main_window():
    try:
        previous = STORE.main_window
    except AssertionError:
        previous = None
    yield
    STORE.register_main_window(previous)


def make_dock():
    parent = QtWidgets.QMainWindow()
    parent.enableKeepPrevScale = lambda enabled: None
    STORE.register_main_window(parent)
    config = get_config()
    canvas = SimpleNamespace(createMode="polygon", update=lambda: None)
    dock = SettingDock(parent, config, canvas)
    return parent, dock, config


def test_external_json_setting_is_not_available(qapp):
    parent, dock, config = make_dock()
    try:
        assert [child.name() for child in dock.parameter.child("proj_setting").children()] == ["proj_type"]
        assert "save_external_json" not in config
        assert "save_external_json" not in dock.save_settings()
    finally:
        parent.close()
        parent.deleteLater()
        qapp.processEvents()


def test_slide_label_settings_are_not_available(qapp):
    parent, dock, config = make_dock()
    try:
        draw_settings = [
            child.name() for child in dock.parameter.child("draw_setting").children()
        ]
        assert "slide_label" not in draw_settings
        assert "slide_distance" not in draw_settings
    finally:
        parent.close()
        parent.deleteLater()
        qapp.processEvents()


def test_paste_follow_mouse_lives_in_draw_setting(qapp):
    parent, dock, config = make_dock()
    try:
        draw_settings = [
            child.name() for child in dock.parameter.child("draw_setting").children()
        ]
        assert "paste_follow_mouse" in draw_settings
    finally:
        parent.close()
        parent.deleteLater()
        qapp.processEvents()


def test_settings_are_split_into_purpose_groups(qapp):
    parent, dock, config = make_dock()
    try:
        assert [child.name() for child in dock.parameter.children()] == [
            "proj_setting",
            "label_display_setting",
            "canvas_display_setting",
            "aux_display_setting",
            "draw_setting",
            "ai_auto_setting",
        ]
    finally:
        parent.close()
        parent.deleteLater()
        qapp.processEvents()


def test_group_expanded_state_roundtrip(qapp, tmp_path):
    parent, dock, config = make_dock()
    second_parent = None
    try:
        def group_item(parameter_tree, name):
            def find(item):
                if hasattr(item, "param") and item.param.name() == name:
                    return item
                for index in range(item.childCount()):
                    found = find(item.child(index))
                    if found is not None:
                        return found
                return None

            found = find(parameter_tree.invisibleRootItem())
            if found is None:
                raise AssertionError(f"group item not found: {name}")
            return found

        group_item(dock.parameter_tree, "proj_setting").setExpanded(False)
        saved = dock.save_settings()
        assert saved["group_expanded"]["proj_setting"] is False
        assert saved["group_expanded"]["label_display_setting"] is True

        settings = QtCore.QSettings(
            str(tmp_path / "group_expanded.ini"), QtCore.QSettings.IniFormat
        )
        settings.setValue("setting_store", saved)
        settings.sync()

        second_parent, second_dock, _ = make_dock()
        second_dock.restore_settings(settings)
        assert group_item(
            second_dock.parameter_tree, "proj_setting"
        ).isExpanded() is False
        assert (
            group_item(second_dock.parameter_tree, "label_display_setting").isExpanded()
            is True
        )
    finally:
        if second_parent is not None:
            second_parent.close()
            second_parent.deleteLater()
        parent.close()
        parent.deleteLater()
        qapp.processEvents()


@pytest.mark.parametrize("legacy_value", [False, True])
def test_legacy_external_json_setting_is_not_restored_or_persisted(qapp, tmp_path, legacy_value):
    parent, dock, config = make_dock()
    try:
        settings = QtCore.QSettings(
            str(tmp_path / "settings.ini"), QtCore.QSettings.IniFormat
        )
        settings.setValue("setting_store", {"save_external_json": legacy_value, "display_shape_label": True})
        settings.sync()
        dock.restore_settings(settings)
        assert [child.name() for child in dock.parameter.child("proj_setting").children()] == ["proj_type"]
        assert "save_external_json" not in config
        settings.setValue("setting_store", dock.save_settings())
        settings.sync()
        assert "save_external_json" not in settings.value("setting_store")
    finally:
        parent.close()
        parent.deleteLater()
        qapp.processEvents()


def test_legacy_settings_keep_existing_display_parameters(qapp, tmp_path):
    parent, dock, config = make_dock()
    try:
        settings = QtCore.QSettings(
            str(tmp_path / "legacy.ini"), QtCore.QSettings.IniFormat
        )
        settings.setValue("setting_store", {"display_shape_label": True})
        dock.restore_settings(settings)
        assert dock.parameter.child(
            "label_display_setting", "display_shape_label"
        ).value() is True
        assert "save_external_json" not in dock.save_settings()
    finally:
        parent.close()
        parent.deleteLater()
        qapp.processEvents()


@pytest.mark.parametrize("stored_key", ["auto_highlight_shapes", "auto_select_shapes"])
def test_auto_highlight_shapes_setting_roundtrip(qapp, tmp_path, stored_key):
    parent, dock, config = make_dock()
    try:
        parameter = dock.parameter.child(
            "canvas_display_setting", "auto_highlight_shapes"
        )
        assert parameter.value() is False

        settings = QtCore.QSettings(
            str(tmp_path / f"{stored_key}.ini"), QtCore.QSettings.IniFormat
        )
        settings.setValue("setting_store", {stored_key: True})
        settings.sync()
        dock.restore_settings(settings)
        assert parameter.value() is True
    finally:
        parent.close()
        parent.deleteLater()
        qapp.processEvents()


def test_dim_background_for_focus_setting_roundtrip(qapp, tmp_path):
    parent, dock, config = make_dock()
    try:
        parameter = dock.parameter.child(
            "canvas_display_setting", "dim_background_for_focus"
        )
        assert parameter.value() is False

        settings = QtCore.QSettings(
            str(tmp_path / "dim_background.ini"), QtCore.QSettings.IniFormat
        )
        settings.setValue("setting_store", {"dim_background_for_focus": True})
        settings.sync()
        dock.restore_settings(settings)
        assert parameter.value() is True
    finally:
        parent.close()
        parent.deleteLater()
        qapp.processEvents()
