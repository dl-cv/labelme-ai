"""主窗口启动尺寸与屏幕位置边界检查。"""

from qtpy import QtCore, QtWidgets

from labelme.dlcv.controller.pos_controller import ensure_window_in_screen


class ScreenStub:
    def __init__(self, available):
        self.available = available

    def availableGeometry(self):
        return self.available


class WindowStub:
    def __init__(self, size, x=0, y=0):
        self.current_size = size
        self.current_x = x
        self.current_y = y

    def frameGeometry(self):
        return QtCore.QRect(self.current_x, self.current_y, self.current_size.width(), self.current_size.height())

    def size(self):
        return self.current_size

    def width(self):
        return self.current_size.width()

    def height(self):
        return self.current_size.height()

    def x(self):
        return self.current_x

    def y(self):
        return self.current_y

    def resize(self, size):
        self.current_size = size

    def move(self, x, y):
        self.current_x, self.current_y = x, y


def set_screens(monkeypatch, selected=None, primary=None):
    monkeypatch.setattr(
        QtWidgets.QApplication,
        "screenAt",
        staticmethod(lambda point: selected),
    )
    monkeypatch.setattr(
        QtWidgets.QApplication,
        "primaryScreen",
        staticmethod(lambda: primary),
    )


def test_tiny_window_grows_to_preferred_size(monkeypatch):
    set_screens(monkeypatch, selected=ScreenStub(QtCore.QRect(0, 0, 1920, 1080)))
    window = WindowStub(QtCore.QSize(320, 240))

    ensure_window_in_screen(window)

    assert window.size() == QtCore.QSize(1440, 900), "窄小窗口应恢复到合适的启动尺寸"


def test_larger_window_keeps_its_size_within_screen(monkeypatch):
    set_screens(monkeypatch, selected=ScreenStub(QtCore.QRect(0, 0, 1920, 1080)))
    window = WindowStub(QtCore.QSize(1700, 950))

    ensure_window_in_screen(window)

    assert window.size() == QtCore.QSize(1700, 950), "原窗口大于推荐尺寸时应保留原尺寸"


def test_narrow_tall_window_returns_to_preferred_proportions(monkeypatch):
    set_screens(monkeypatch, selected=ScreenStub(QtCore.QRect(0, 0, 1920, 1080)))
    window = WindowStub(QtCore.QSize(800, 1000))

    ensure_window_in_screen(window)

    assert window.size() == QtCore.QSize(1440, 900)


def test_small_screen_limits_window_size(monkeypatch):
    set_screens(monkeypatch, selected=ScreenStub(QtCore.QRect(0, 0, 400, 300)))
    window = WindowStub(QtCore.QSize(1000, 700))

    ensure_window_in_screen(window)

    assert window.size() == QtCore.QSize(352, 228), "小屏幕应限制尺寸并预留窗口边缘"


def test_removed_screen_uses_primary_screen(monkeypatch):
    primary = ScreenStub(QtCore.QRect(0, 0, 1600, 900))
    set_screens(monkeypatch, selected=None, primary=primary)
    window = WindowStub(QtCore.QSize(500, 400), x=2000, y=1200)

    ensure_window_in_screen(window)

    assert window.size() == QtCore.QSize(1440, 810), "原屏幕消失后应按主屏幕调整尺寸"
    assert (window.x(), window.y()) == (136, 66), "窗口应移回主屏幕可用区域"


def test_negative_coordinate_screen_is_selected_and_used(monkeypatch):
    left_screen = ScreenStub(QtCore.QRect(-1600, 0, 1600, 900))
    set_screens(monkeypatch, selected=left_screen)
    window = WindowStub(QtCore.QSize(800, 600), x=-3000, y=-100)

    ensure_window_in_screen(window)

    assert (window.x(), window.y()) == (-1576, 48), "多屏布局应保留负坐标屏幕并限制到可用区域"


def test_window_respects_available_area_origin(monkeypatch):
    set_screens(monkeypatch, selected=ScreenStub(QtCore.QRect(100, 50, 1000, 800)))
    window = WindowStub(QtCore.QSize(500, 400), x=0, y=0)

    ensure_window_in_screen(window)

    assert (window.x(), window.y()) == (124, 98), "窗口位置应从可用区域原点预留边缘"


def test_no_screens_leaves_window_unchanged(monkeypatch):
    set_screens(monkeypatch, selected=None, primary=None)
    window = WindowStub(QtCore.QSize(500, 400), x=-20, y=30)

    ensure_window_in_screen(window)

    assert window.size() == QtCore.QSize(500, 400), "没有可用屏幕时应保留窗口尺寸"
    assert (window.x(), window.y()) == (-20, 30), "没有可用屏幕时应保留窗口位置"
