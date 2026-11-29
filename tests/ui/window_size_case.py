"""通过正式主窗口检查启动尺寸，在隔离桌面保留窗口供采集。"""
import argparse
from contextlib import chdir
import json
from pathlib import Path
import shutil
import sys
import tempfile

import numpy as np
from qtpy import QtCore, QtGui, QtWidgets
from PIL import Image

from labelme import __appname__
from labelme.config import get_config
from labelme.dlcv import dlcv_tr
from labelme.dlcv.app import MainWindow as AppMainWindow
from labelme.dlcv.store import STORE
from labelme.utils import newIcon


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("filename", type=Path)
    parser.add_argument("--result", type=Path, required=True)
    parser.add_argument("--saved-size", nargs=2, type=int)
    parser.add_argument("--expect-size", nargs=2, type=int)
    parser.add_argument("--gray-panel", action="store_true")
    parser.add_argument("--remember-size", nargs=2, type=int)
    parser.add_argument("--remember-maximized", action="store_true")
    options = parser.parse_args()
    options.filename = options.filename.resolve(strict=True)
    options.result = options.result.resolve()
    with tempfile.TemporaryDirectory(prefix="labelme-window-", dir=Path.cwd()) as temporary, chdir(temporary):
        runtime = Path(temporary)
        copied = runtime / ("window_size_case.tif" if options.gray_panel else options.filename.name)
        if options.gray_panel:
            with Image.open(options.filename) as image:
                gray = np.asarray(image.convert("L"), dtype=np.uint16) * 257
                Image.fromarray(gray).save(copied, format="TIFF")
        else:
            shutil.copy2(options.filename, copied)
        settings = QtCore.QSettings(str(runtime / "labelme-labelme.ini"),
                                   QtCore.QSettings.IniFormat)
        if options.saved_size:
            settings.setValue("window/size", QtCore.QSize(*options.saved_size))
        settings.setValue("window/position", QtCore.QPoint(80, 80))
        settings.sync()

        class MainWindow(AppMainWindow):
            def __init__(self, *args, **kwargs):
                self.settings = self.createSettings("labelme", "labelme")
                STORE.register_main_window(self)
                dlcv_tr("设置面板")
                super().__init__(*args, **kwargs)

            def createSettings(self, organization, application):
                return QtCore.QSettings(str(runtime / f"{organization}-{application}.ini"),
                                        QtCore.QSettings.IniFormat)

            def _init_dlcv_ai_widget(self):
                pass

        translator = QtCore.QTranslator()
        STORE.q_translator = translator
        STORE.backend_ws = None
        app = QtWidgets.QApplication([sys.argv[0]])
        app.setApplicationName(__appname__)
        app.setWindowIcon(newIcon("icon"))
        app.installTranslator(translator)
        app.setFont(QtGui.QFont("Microsoft YaHei", 10))
        app.setQuitOnLastWindowClosed(False)
        config = get_config(str(runtime / ".labelmerc"), {})
        config["auto_save"] = False
        win = MainWindow(config=config)
        win.show()
        app.processEvents()
        if options.gray_panel:
            assert win.gray_window_dock is None
        win.loadFile(copied.name)
        if options.gray_panel:
            win.gray_window_dock.raise_()
            QtCore.QTimer.singleShot(500, lambda: win.gray_window_dock.widget().ensureWidgetVisible(
                win.gray_window_dock.reset_button))

        remembered = {}

        def reopen():
            nonlocal win
            win.resize(*options.remember_size)
            win.move(240, 140)
            app.processEvents()
            remembered["size"] = win.size()
            remembered["position"] = win.pos()
            assert win.size() == QtCore.QSize(*options.remember_size)
            if options.remember_maximized:
                win.showMaximized()
                app.processEvents()
            win.setClean()
            win.close()
            win.settings.sync()
            win = MainWindow(config=config)
            win.show()
            app.processEvents()
            if options.gray_panel:
                assert win.gray_window_dock is None
            win.loadFile(copied.name)
            if options.gray_panel:
                win.gray_window_dock.raise_()
                QtCore.QTimer.singleShot(500, lambda: win.gray_window_dock.widget().ensureWidgetVisible(
                    win.gray_window_dock.reset_button))
            win.setWindowTitle(win.windowTitle() + " · 窗口记忆验证")

        if options.remember_size:
            QtCore.QTimer.singleShot(500, reopen)

        def record():
            assert not win.image.isNull()
            if options.expect_size:
                assert win.size() == QtCore.QSize(*options.expect_size), win.size()
            if options.remember_size:
                assert win.isMaximized() == options.remember_maximized
                if options.remember_maximized:
                    assert win.normalGeometry().size() == remembered["size"]
                else:
                    assert win.size() == remembered["size"]
                    assert win.pos() == remembered["position"]
            if options.gray_panel:
                viewport = win.gray_window_dock.widget().viewport()
                for button in (win.gray_window_dock.auto_button, win.gray_window_dock.reset_button):
                    button_rect = QtCore.QRect(button.mapTo(viewport, QtCore.QPoint()), button.size())
                    assert viewport.rect().contains(button_rect)
            result = {
                "window": [win.width(), win.height()],
                "frame": win.frameGeometry().getRect(),
                "available": win.screen().availableGeometry().getRect(),
                "logical_dpi": win.screen().logicalDotsPerInch(),
                "device_pixel_ratio": win.screen().devicePixelRatio(),
                "memory_verified": bool(options.remember_size),
                "maximized": win.isMaximized(),
                "canvas_viewport": [win.canvas.parentWidget().width(),
                                    win.canvas.parentWidget().height()],
                "minimum": [win.minimumWidth(), win.minimumHeight()],
                "docks": [{"title": dock.windowTitle(),
                           "height": dock.height(),
                           "minimum_hint": dock.minimumSizeHint().height(),
                           "content_minimum": dock.widget().minimumHeight(),
                           "content_hint": dock.widget().minimumSizeHint().height()}
                          for dock in win.findChildren(QtWidgets.QDockWidget)
                          if dock.widget() is not None],
            }
            options.result.write_text(json.dumps(result, indent=2), encoding="utf-8")

        QtCore.QTimer.singleShot(1500, record)
        QtCore.QTimer.singleShot(60000, app.quit)
        try:
            app.exec_()
        finally:
            win.setClean()
            win.close()


if __name__ == "__main__":
    main()
