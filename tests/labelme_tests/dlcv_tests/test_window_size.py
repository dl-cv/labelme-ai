"""主窗口启动尺寸、手动记录与屏幕位置检查。"""

import pytest
from qtpy import QtCore, QtWidgets

from labelme.dlcv.controller.pos_controller import ensure_window_in_screen


class ScreenStub:
    def __init__(self, available, dpi=96):
        self.available = available
        self.dpi = dpi

    def availableGeometry(self):
        return self.available

    def logicalDotsPerInch(self):
        return self.dpi


class SettingsStub:
    def __init__(self, **values):
        self.values = values

    def value(self, key, default=None):
        return self.values.get(key, default)

    def contains(self, key):
        return key in self.values


class WindowStub:
    def __init__(self, size, x=0, y=0, settings=None, restore_result=False):
        self.current_size = size
        self.current_x = x
        self.current_y = y
        self.settings = settings or SettingsStub()
        self.restore_result = restore_result
        self.restored_geometry = None

    def frameGeometry(self):
        return QtCore.QRect(
            self.current_x,
            self.current_y,
            self.current_size.width(),
            self.current_size.height(),
        )

    def rect(self):
        return QtCore.QRect(0, 0, self.current_size.width(), self.current_size.height())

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

    def move(self, x, y=None):
        if isinstance(x, QtCore.QPoint):
            self.current_x, self.current_y = x.x(), x.y()
        else:
            self.current_x, self.current_y = x, y

    def restoreGeometry(self, geometry):
        self.restored_geometry = geometry
        return self.restore_result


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


@pytest.mark.parametrize(
    ("dpi", "expected_size"),
    [
        (96, QtCore.QSize(1440, 900)),
        (144, QtCore.QSize(2160, 1350)),
        (192, QtCore.QSize(2304, 1440)),
    ],
)
def test_default_size_scales_with_logical_screen_dpi(monkeypatch, dpi, expected_size):
    screen = ScreenStub(QtCore.QRect(0, 0, 2560, 1600), dpi=dpi)
    set_screens(monkeypatch, selected=screen)
    window = WindowStub(QtCore.QSize(320, 240))

    ensure_window_in_screen(window)

    assert window.size() == expected_size, f"逻辑 DPI 为 {dpi} 时应按屏幕比例设置默认尺寸"


def test_96_logical_dpi_keeps_default_scale_when_qt_handles_high_dpi(monkeypatch):
    set_screens(monkeypatch, selected=ScreenStub(QtCore.QRect(0, 0, 1920, 1080), dpi=96))
    window = WindowStub(QtCore.QSize(320, 240))

    ensure_window_in_screen(window)

    assert window.size() == QtCore.QSize(1440, 900), "Qt 已按高 DPI 缩放时仍使用逻辑 DPI 计算"


def test_small_screen_limits_default_size(monkeypatch):
    set_screens(monkeypatch, selected=ScreenStub(QtCore.QRect(0, 0, 400, 300)))
    window = WindowStub(QtCore.QSize(320, 240))

    ensure_window_in_screen(window)

    assert window.size() == QtCore.QSize(352, 228), "小屏默认窗口应限制在预留边缘后的区域内"


@pytest.mark.parametrize(
    ("saved_size", "expected_size"),
    [
        (QtCore.QSize(900, 600), QtCore.QSize(900, 600)),
        (QtCore.QSize(2000, 1200), QtCore.QSize(2000, 1200)),
        (QtCore.QSize(3000, 1800), QtCore.QSize(2512, 1528)),
    ],
)
def test_saved_user_size_takes_precedence_over_default(monkeypatch, saved_size, expected_size):
    set_screens(monkeypatch, selected=ScreenStub(QtCore.QRect(0, 0, 2560, 1600)))
    window = WindowStub(
        QtCore.QSize(320, 240),
        settings=SettingsStub(**{"window/size": saved_size}),
    )

    ensure_window_in_screen(window)

    assert window.size() == expected_size, "有效的手动窗口尺寸应优先于默认尺寸"


def test_empty_saved_size_uses_default_size(monkeypatch):
    set_screens(monkeypatch, selected=ScreenStub(QtCore.QRect(0, 0, 1920, 1080)))
    window = WindowStub(
        QtCore.QSize(320, 240),
        settings=SettingsStub(**{"window/size": QtCore.QSize()}),
    )

    ensure_window_in_screen(window)

    assert window.size() == QtCore.QSize(1440, 900), "空的手动尺寸应使用 DPI 默认尺寸"


def test_successful_geometry_restore_skips_default_size_adjustment(monkeypatch):
    def unexpected_screen_lookup(point):
        raise AssertionError("成功恢复窗口记录后不应再查找屏幕")

    monkeypatch.setattr(
        QtWidgets.QApplication,
        "screenAt",
        staticmethod(unexpected_screen_lookup),
    )
    window = WindowStub(
        QtCore.QSize(320, 240),
        x=42,
        y=64,
        settings=SettingsStub(**{"window/geometry": b"saved geometry"}),
        restore_result=True,
    )

    ensure_window_in_screen(window)

    assert window.restored_geometry == b"saved geometry", "应优先恢复已保存的窗口记录"
    assert window.size() == QtCore.QSize(320, 240), "成功恢复后应保留恢复结果"
    assert (window.x(), window.y()) == (42, 64), "成功恢复后应保留恢复的位置"


def test_failed_geometry_restore_continues_with_saved_size(monkeypatch):
    set_screens(monkeypatch, selected=ScreenStub(QtCore.QRect(0, 0, 1920, 1080)))
    window = WindowStub(
        QtCore.QSize(320, 240),
        settings=SettingsStub(
            **{"window/geometry": b"invalid geometry", "window/size": QtCore.QSize(900, 600)}
        ),
        restore_result=False,
    )

    ensure_window_in_screen(window)

    assert window.size() == QtCore.QSize(900, 600), "窗口记录恢复失败后应继续使用手动尺寸"


@pytest.mark.parametrize(
    ("position", "expected_position"),
    [
        (QtCore.QPoint(-1400, 120), (-1400, 120)),
        (QtCore.QPoint(-3000, -100), (-1576, 48)),
    ],
)
def test_saved_position_is_kept_or_clamped_on_negative_coordinate_screen(
    monkeypatch, position, expected_position
):
    set_screens(monkeypatch, selected=ScreenStub(QtCore.QRect(-1600, 0, 1600, 900)))
    window = WindowStub(
        QtCore.QSize(800, 600),
        x=position.x(),
        y=position.y(),
        settings=SettingsStub(
            **{"window/size": QtCore.QSize(800, 600), "window/position": position}
        ),
    )

    ensure_window_in_screen(window)

    assert (window.x(), window.y()) == expected_position, "旧窗口位置应保留在屏幕内并约束越界位置"


def test_new_window_without_saved_position_is_centered(monkeypatch):
    set_screens(monkeypatch, selected=ScreenStub(QtCore.QRect(0, 0, 1920, 1080)))
    window = WindowStub(QtCore.QSize(320, 240))

    ensure_window_in_screen(window)

    assert (window.x(), window.y()) == (240, 102), "新窗口应在预留屏幕区域内居中"


def test_no_screens_leaves_window_unchanged(monkeypatch):
    set_screens(monkeypatch, selected=None, primary=None)
    window = WindowStub(
        QtCore.QSize(500, 400),
        x=-20,
        y=30,
        settings=SettingsStub(**{"window/size": QtCore.QSize(900, 600)}),
    )

    ensure_window_in_screen(window)

    assert window.size() == QtCore.QSize(500, 400), "没有可用屏幕时应保留原窗口尺寸"
    assert (window.x(), window.y()) == (-20, 30), "没有可用屏幕时应保留原窗口位置"
