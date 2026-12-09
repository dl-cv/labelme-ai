from types import SimpleNamespace

from qtpy import QtWidgets

from labelme.config import get_config
from labelme.dlcv.dlcv_translator import tr_map
from labelme.dlcv.store import STORE
from labelme.dlcv.widget.setting_dock import SettingDock


def test_keep_cross_category_overlap_setting_and_translation(qapp):
    try:
        previous = STORE.main_window
    except AssertionError:
        previous = None

    parent = QtWidgets.QMainWindow()
    parent.enableKeepPrevScale = lambda enabled: None
    STORE.register_main_window(parent)
    canvas = SimpleNamespace(createMode="polygon", update=lambda: None)
    dock = SettingDock(parent, get_config(), canvas)
    try:
        parameter = dock.parameter.child(
            "ai_auto_setting", "keep_cross_category_overlap")
        assert parameter is not None
        assert parameter.value() is False
        parameter.setValue(True)
        assert parameter.value() is True

        children = [
            child.name() for child in dock.parameter.child("ai_auto_setting").children()
        ]
        assert children.index("keep_cross_category_overlap") < children.index(
            "category_filter_list"
        )

        assert tr_map["en_US"]["不同类别的重叠框都保留"] == (
            "Keep overlapping boxes of different classes")
        assert "Off: only the highest-scoring box is kept." in tr_map[
            "en_US"]["不同类别的重叠框都保留提示"]
    finally:
        parent.close()
        parent.deleteLater()
        STORE.register_main_window(previous)
        qapp.processEvents()
