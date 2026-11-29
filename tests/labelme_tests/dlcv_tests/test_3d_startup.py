"""二维项目不初始化三维视图，首次使用时恢复已有布局。"""
from qtpy import QtCore

from labelme.config import get_config
from labelme.dlcv.app import MainWindow, ProjEnum


def test_3d_pane_created_only_for_3d_project(qtbot):
    settings = QtCore.QSettings("labelme", "labelme")
    settings.setValue("o3d_widget_splitter_sizes", [300, 600])
    window = MainWindow(config=get_config())
    qtbot.addWidget(window)
    assert window.o3d_widget is None
    assert window.centralWidget().count() == 1
    window.close()
    assert list(map(int, settings.value("o3d_widget_splitter_sizes"))) == [300, 600]

    settings.setValue("proj_type", ProjEnum.O3D)
    window = MainWindow(config=get_config())
    qtbot.addWidget(window)
    window.resize(1800, 900)
    window.show()
    splitter = window.centralWidget()
    pane = window.o3d_widget
    assert pane is not None and splitter.widget(0) is pane
    assert pane.isVisible()
    left, right = splitter.sizes()
    assert left > 0 and abs(left / right - 0.5) < 0.1
    project = window.parameter.child("proj_setting", "proj_type")
    project.setValue(ProjEnum.O2_5D)
    assert pane.isHidden()
    project.setValue(ProjEnum.O3D)
    assert pane is window.o3d_widget and pane.isVisible()
