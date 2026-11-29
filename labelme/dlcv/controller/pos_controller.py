from qtpy import QtCore, QtWidgets


def ensure_window_in_screen(window: QtWidgets.QMainWindow):
    """优先恢复窗口记录，首次启动按屏幕缩放选择尺寸。"""
    geometry = window.settings.value("window/geometry", QtCore.QByteArray())
    if geometry and window.restoreGeometry(geometry):
        return
    screen = (QtWidgets.QApplication.screenAt(window.frameGeometry().center())
              or QtWidgets.QApplication.primaryScreen())
    if screen is None:
        return

    available = screen.availableGeometry()
    scale = screen.logicalDotsPerInch() / 96.0
    # 首次显示前窗框尺寸尚未确定，给标题栏、边框和任务栏留出空间。
    margin = round(24 * scale)
    bounds = available.adjusted(margin, round(48 * scale), -margin, -margin)
    size = window.settings.value("window/size")
    if not isinstance(size, QtCore.QSize) or size.isEmpty():
        size = QtCore.QSize(min(round(1440 * scale), int(available.width() * 0.9)),
                           min(round(900 * scale), int(available.height() * 0.9)))
    window.resize(size.boundedTo(bounds.size()))
    if not window.settings.contains("window/position"):
        window.move(bounds.center() - window.rect().center())
    window.move(
        max(bounds.left(), min(window.x(), bounds.right() - window.width() + 1)),
        max(bounds.top(), min(window.y(), bounds.bottom() - window.height() + 1)),
    )
