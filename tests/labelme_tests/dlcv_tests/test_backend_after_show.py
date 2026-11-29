"""启动服务时主窗口已经显示，Qt 的事件循环已经开始处理回调。"""
import asyncio
import sys

import pytest
from qtpy import QtWidgets

from labelme import __main__ as entry


def test_backend_starts_with_window_visible(qtbot, monkeypatch):
    app = QtWidgets.QApplication.instance()
    window = QtWidgets.QMainWindow()
    qtbot.addWidget(window)
    observed = []
    monkeypatch.setattr(sys, "argv", ["labelme"])
    monkeypatch.setattr(entry.QtWidgets, "QApplication", lambda argv: app)
    monkeypatch.setattr("labelme.dlcv.app.MainWindow", lambda **kwargs: window)

    def check_backend():
        loop = asyncio.get_running_loop()
        observed.append(window.isVisible() and loop.is_running())
        loop.stop()

    monkeypatch.setattr(entry, "start_backend", check_backend)
    try:
        with pytest.raises(SystemExit):
            entry.main()
    finally:
        asyncio.set_event_loop(None)
    assert observed == [True]
