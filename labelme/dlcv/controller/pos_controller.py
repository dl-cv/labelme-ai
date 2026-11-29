from qtpy import QtCore, QtWidgets


def ensure_window_in_screen(window: QtWidgets.QMainWindow):
    """恢复适合标注的启动尺寸，并将窗口放回所在屏幕的可用区域。"""
    screen = (QtWidgets.QApplication.screenAt(window.frameGeometry().center())
              or QtWidgets.QApplication.primaryScreen())
    if screen is None:
        return

    available = screen.availableGeometry()
    # 首次显示前窗框尺寸尚未确定，给标题栏、边框和任务栏留出空间。
    bounds = available.adjusted(24, 48, -24, -24)
    preferred = QtCore.QSize(min(1440, int(available.width() * 0.9)),
                            min(900, int(available.height() * 0.9)))
    size = preferred if window.width() < preferred.width() else window.size().expandedTo(preferred)
    window.resize(size.boundedTo(bounds.size()))
    window.move(
        max(bounds.left(), min(window.x(), bounds.right() - window.width() + 1)),
        max(bounds.top(), min(window.y(), bounds.bottom() - window.height() + 1)),
    )
