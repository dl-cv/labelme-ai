"""通过正式主窗口检查启动尺寸，在隔离桌面保留窗口供采集。"""
import argparse
from contextlib import chdir
import json
from pathlib import Path
import shutil
import sys
import tempfile

from qtpy import QtCore, QtGui, QtWidgets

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
    options = parser.parse_args()
    options.filename = options.filename.resolve(strict=True)
    options.result = options.result.resolve()
    with tempfile.TemporaryDirectory(prefix="labelme-window-", dir=Path.cwd()) as temporary, chdir(temporary):
        runtime = Path(temporary)
        copied = runtime / options.filename.name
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
        config = get_config(str(runtime / ".labelmerc"), {})
        config["auto_save"] = False
        win = MainWindow(config=config)
        win.show()
        win.loadFile(copied.name)

        def record():
            assert not win.image.isNull()
            result = {
                "window": [win.width(), win.height()],
                "frame": win.frameGeometry().getRect(),
                "available": win.screen().availableGeometry().getRect(),
                "canvas_viewport": [win.canvas.parentWidget().width(),
                                    win.canvas.parentWidget().height()],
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
