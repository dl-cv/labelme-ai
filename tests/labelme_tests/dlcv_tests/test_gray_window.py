"""灰度显示窗的像素、Qt 控件及真实主窗回归。"""
import hashlib
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import cv2
import numpy as np
import pytest
from PIL import Image
from qtpy import QtCore, QtWidgets

from labelme.dlcv.widget.gray_window_dock import (
    GrayWindowDock, auto_window, window_to_uint8,
)


def test_window_clips_without_unsigned_wrap_or_mutation():
    raw = np.array([[0, 21299, 21300, 21681, 22062, 65535]], dtype=np.uint16)
    original = raw.copy()
    result = window_to_uint8(raw, 21300, 22062)
    assert result.tolist() == [[0, 0, 0, 127, 255, 255]]
    np.testing.assert_array_equal(raw, original)
    assert result.dtype == np.uint8
    with pytest.raises(ValueError):
        window_to_uint8(raw, 100, 100)


@pytest.mark.parametrize("value", [0, 21300, 65535])
def test_constant_image_has_valid_window(value):
    raw = np.full((8, 8), value, np.uint16)
    low, high = auto_window(raw)
    assert 0 <= low < high <= 65535
    assert window_to_uint8(raw, low, high).shape == raw.shape


def test_auto_ignores_dominant_flat_background():
    raw = np.full((100, 100), 40000, np.uint16)
    raw[:20] = np.arange(2000, dtype=np.uint16).reshape(20, 100) + 21000
    low, high = auto_window(raw)
    assert 21000 <= low < high < 24000


def test_auto_black_level_is_foreground_minimum():
    raw = np.full((100, 100), 40000, np.uint16)
    raw[:20] = np.arange(2000, dtype=np.uint16).reshape(20, 100) + 23317
    low, high = auto_window(raw)
    assert low == 23317
    assert high > low


def test_auto_black_level_excludes_background_below_foreground():
    raw = np.zeros((100, 100), np.uint16)
    raw[:20] = np.arange(2000, dtype=np.uint16).reshape(20, 100) + 23317
    raw[20:40] = 40000
    original = raw.copy()
    low, high = auto_window(raw)
    assert raw.min() == 0
    assert low == 23317
    assert high > low
    np.testing.assert_array_equal(raw, original)


def test_auto_uses_object_peak_instead_of_edge_tail():
    rng = np.random.default_rng(0)
    raw = np.full((400, 400), 40000, np.uint16)
    raw[:80] = np.clip(rng.normal(24500, 200, (80, 400)), 23317, 26000).astype(np.uint16)
    raw[80:100] = rng.integers(26000, 39999, (20, 400), dtype=np.uint16)
    raw[0, 0] = 23317
    low, high = auto_window(raw)
    assert low == 23317
    assert 24700 < high < 26000


def test_crossing_slider_preserves_width_and_precise_input(qtbot):
    dock = GrayWindowDock()
    qtbot.addWidget(dock)
    dock.show()
    raw = np.arange(23317, 25317, dtype=np.uint16).reshape(40, 50)
    dock.set_image(raw)
    assert dock.minimum_slider.maximum() - dock.minimum_slider.minimum() < 6000
    width = dock.maximum_spin.value() - dock.minimum_spin.value()
    dock.minimum_spin.setValue(33798)
    assert dock.maximum_spin.value() - dock.minimum_spin.value() == width
    assert dock.minimum_spin.value() == 33798
    assert dock.minimum_slider.value() == 33798
    dock.maximum_spin.setValue(10000)
    assert dock.maximum_spin.value() - dock.minimum_spin.value() == width
    dock.auto_adjust()
    assert dock.minimum_spin.value() == 23317
    assert dock.minimum_slider.maximum() < 30000


def test_slider_reaches_raw_maximum_after_auto_adjust(qtbot):
    dock = GrayWindowDock()
    qtbot.addWidget(dock)
    dock.show()
    raw = np.full((100, 100), 40000, np.uint16)
    raw[:20] = np.arange(2000, dtype=np.uint16).reshape(20, 100) + 16296
    dock.set_image(raw)
    for _ in range(2):
        assert dock.maximum_spin.value() < 40000
        assert dock.maximum_slider.minimum() == 16296
        assert dock.maximum_slider.maximum() == 40000
        dock.maximum_slider.setValue(40000)
        assert dock.maximum_spin.value() == 40000
        assert dock.histogram.window[1] == 40000
        dock.auto_adjust()
    dock.maximum_spin.setValue(65535)
    assert dock.maximum_spin.value() == 65535
    assert dock.maximum_slider.value() == 65535


def test_default_histogram_zoom_focuses_window_without_limiting_controls(qtbot):
    dock = GrayWindowDock()
    qtbot.addWidget(dock)
    dock.show()
    raw = np.full((100, 100), 40000, np.uint16)
    raw[:20] = np.arange(2000, dtype=np.uint16).reshape(20, 100) + 13046
    dock.set_image(raw)
    histogram = dock.histogram
    low, high = histogram.window
    initial_range = histogram.item.getHistogramRange()
    assert initial_range[0] < low < high < initial_range[1] < 40000
    assert dock.maximum_slider.maximum() == 40000
    assert histogram.counts.sum() == raw.size
    histogram.item.setHistogramRange(12000, 16000, padding=0)
    manually_zoomed = histogram.item.getHistogramRange()
    dock.minimum_spin.setValue(low + 10)
    np.testing.assert_allclose(histogram.item.getHistogramRange(), manually_zoomed)
    dock.maximum_slider.setValue(40000)
    assert dock.maximum_spin.value() == 40000
    np.testing.assert_allclose(histogram.item.getHistogramRange(), manually_zoomed)
    dock.auto_adjust()
    np.testing.assert_allclose(histogram.item.getHistogramRange(), initial_range)
    assert histogram.window == (low, high)
    dock.reset_window()
    reset_range = histogram.item.getHistogramRange()
    assert reset_range[0] == 0
    assert reset_range[1] >= 65535


def test_histogram_counts_raw_pixels_and_caches_while_adjusting(qtbot):
    dock = GrayWindowDock()
    qtbot.addWidget(dock)
    dock.show()
    raw = np.array([[0, 0, 10], [20, 20, 20]], dtype=np.uint16)
    original = raw.copy()
    dock.set_image(raw)
    histogram = dock.histogram
    assert histogram.counts.sum() == raw.size
    assert histogram.edges[0] == 0
    assert histogram.edges[-1] == 21
    assert histogram.counts[0] == 2
    assert histogram.counts[10] == 1
    assert histogram.counts[20] == 3
    counts = histogram.counts
    dock.minimum_spin.setValue(5)
    dock.maximum_spin.setValue(18)
    assert histogram.window == (5, 18)
    assert histogram.counts is counts
    np.testing.assert_array_equal(raw, original)
    dock.set_image(None)
    assert histogram.counts is None
    assert histogram.edges is None


@pytest.mark.parametrize("image", [None, np.zeros((3, 3), np.uint8),
                                   np.zeros((3, 3, 3), np.uint8), np.zeros((3, 3, 3), np.uint16)],
                         ids=["empty", "gray8", "rgb8", "rgb16"])
def test_unsupported_image_has_no_display_adjustment(qtbot, image):
    dock = GrayWindowDock()
    qtbot.addWidget(dock)
    assert dock.set_image(image) is None
    assert dock.raw_image is None
    assert dock.histogram is None
    assert dock.info.text() == ""
    assert not dock.controls.isEnabled()


def test_unselected_tab_defers_histogram_import_until_opened(qtbot, monkeypatch):
    window = QtWidgets.QMainWindow()
    qtbot.addWidget(window)
    dock = GrayWindowDock()
    settings = QtWidgets.QDockWidget("设置")
    for panel in (dock, settings):
        window.addDockWidget(QtCore.Qt.RightDockWidgetArea, panel)
    window.tabifyDockWidget(dock, settings)
    window.show()
    settings.raise_()
    qtbot.waitUntil(lambda: dock.visibleRegion().isEmpty() and not settings.visibleRegion().isEmpty())
    first = np.array([[10, 12]], np.uint16)
    second = np.array([[0, 30, 40]], np.uint16)
    with monkeypatch.context() as imports:
        # 即使前面的用例已加载绘图模块，也检查此处没有提前导入。
        imports.setitem(sys.modules, "labelme.dlcv.widget.gray_histogram", None)
        dock.set_image(first)
        dock.set_image(second)
        dock.minimum_spin.setValue(5)
        dock.maximum_spin.setValue(35)
        QtWidgets.QApplication.processEvents()
        assert dock.histogram is None
        np.testing.assert_array_equal(dock.display_image(), window_to_uint8(second, 5, 35))
    dock.raise_()
    qtbot.waitUntil(lambda: dock.histogram is not None)
    histogram = dock.histogram
    np.testing.assert_array_equal(histogram.source_image.image, second)
    assert histogram.counts.sum() == second.size
    assert histogram.window == (5, 35)
    assert histogram.item.getHistogramRange()[1] >= auto_window(second)[1]


def test_visible_histogram_updates_on_grayscale_image_and_is_reused(qtbot):
    import pyqtgraph as pg

    dock = GrayWindowDock()
    qtbot.addWidget(dock)
    dock.show()
    image = np.array([[0, 0, 10], [20, 20, 20]], dtype=np.uint16)

    dock.set_image(image)
    histogram = dock.histogram
    assert isinstance(histogram, pg.HistogramLUTWidget)
    assert histogram.counts.sum() == image.size

    dock.set_image(None)
    assert dock.histogram is histogram
    assert histogram.counts is None

    dock.set_image(image)
    assert dock.histogram is histogram
    assert histogram.counts.sum() == image.size


def test_imagej_histogram_peak_limit_does_not_modify_counts():
    from labelme.dlcv.widget.gray_histogram import histogram_heights

    counts = np.array([0, 10, 1000, 8, 2], dtype=np.int64)
    original = counts.copy()
    np.testing.assert_array_equal(histogram_heights(counts), [0, 10, 15, 8, 2])
    np.testing.assert_array_equal(counts, original)
    np.testing.assert_array_equal(histogram_heights(np.array([10, 20, 8])), [10, 20, 8])
    np.testing.assert_array_equal(histogram_heights(np.array([0, 0, 64])), [0, 0, 64])


def test_official_histogram_handles_sync_with_controls_and_raw_image(qtbot):
    import pyqtgraph as pg
    from qtpy import QtWidgets

    dock = GrayWindowDock()
    qtbot.addWidget(dock)
    dock.show()
    raw = np.arange(23317, 25317, dtype=np.uint16).reshape(40, 50)
    dock.set_image(raw)
    histogram = dock.histogram
    assert isinstance(histogram, pg.HistogramLUTWidget)
    assert isinstance(histogram.item, pg.HistogramLUTItem)
    assert histogram.item.orientation == "horizontal"
    assert histogram.item.imageItem().image.dtype == np.uint16
    assert np.shares_memory(histogram.item.imageItem().image, raw)
    np.testing.assert_array_equal(histogram.item.imageItem().image, raw)
    assert histogram.minimumHeight() >= 260
    assert not dock.findChildren(QtWidgets.QCheckBox)
    assert histogram.item.region.lines[0].movable
    assert histogram.item.region.lines[1].movable
    assert histogram.item.region.lines[0].markers
    assert histogram.item.region.lines[1].markers
    counts = histogram.counts
    original = raw.copy()
    dock.minimum_spin.setValue(23600)
    dock.maximum_spin.setValue(24600)
    assert histogram.item.getLevels() == (23600, 24600)
    assert tuple(histogram.source_image.getLevels()) == (23600, 24600)
    with qtbot.waitSignal(dock.imageChanged, timeout=1000):
        histogram.item.region.lines[0].setValue(23800)
    assert dock.minimum_spin.value() == 23800
    assert dock.minimum_slider.value() == 23800
    with qtbot.waitSignal(dock.imageChanged, timeout=1000):
        histogram.item.region.lines[1].setValue(24900)
    assert dock.maximum_spin.value() == 24900
    assert dock.maximum_slider.value() == 24900
    assert histogram.window == (23800, 24900)
    assert histogram.counts is counts
    np.testing.assert_array_equal(raw, original)
    dock.set_image(None)
    assert histogram.source_image.image is None
    assert not histogram.item.region.isVisible()


def test_histogram_keeps_background_and_handles_constant_image(qtbot):
    dock = GrayWindowDock()
    qtbot.addWidget(dock)
    dock.show()
    raw = np.full((100, 100), 40000, np.uint16)
    raw[:20] = np.arange(2000, dtype=np.uint16).reshape(20, 100) + 23317
    dock.set_image(raw)
    assert dock.histogram.counts.sum() == raw.size
    assert dock.histogram.counts[-1] >= 8000
    for value in (0, 65535):
        dock.set_image(np.full((8, 8), value, np.uint16))
        assert dock.histogram.counts.sum() == 64
        assert np.isfinite(dock.histogram._heights).all()
    dock.set_image(np.zeros((3, 3, 3), np.uint8))
    assert dock.histogram.counts is None


def test_dock_controls_and_image_switch(qtbot):
    dock = GrayWindowDock()
    qtbot.addWidget(dock)
    dock.show()
    assert not dock.controls.isEnabled()
    raw = np.array([[0, 21300, 22062, 65535]], np.uint16)
    dock.set_image(raw)
    assert dock.raw_image is raw
    dock.minimum_spin.setValue(21300)
    with qtbot.waitSignal(dock.imageChanged, timeout=1000):
        dock.maximum_spin.setValue(22062)
    assert dock.minimum_slider.value() == 21300
    assert dock.maximum_slider.value() == 22062
    assert dock.display_image().tolist() == [[0, 0, 255, 255]]
    dock.minimum_spin.setValue(65535)
    assert dock.minimum_spin.value() < dock.maximum_spin.value()
    dock.maximum_spin.setValue(0)
    assert dock.minimum_spin.value() < dock.maximum_spin.value()
    dock.reset_window()
    assert (dock.minimum_spin.value(), dock.maximum_spin.value()) == (0, 65535)
    dock.set_image(np.zeros((3, 3, 3), np.uint8))
    assert dock.raw_image is None
    assert not dock.controls.isEnabled()
    assert not dock._timer.isActive()


def test_nonlinear_selection_caches_and_keeps_algorithm_across_images(qtbot, monkeypatch):
    nonlinear = pytest.importorskip("dlcv_core.image.nonlinear")
    reference = nonlinear.NonlinearPreprocessor(workers=1)
    calls = []
    closed = []

    class TrackedProcessor(nonlinear.NonlinearPreprocessor):
        def __call__(self, image):
            calls.append(image)
            return super().__call__(image)

        def close(self):
            super().close()
            closed.append(True)

    monkeypatch.setattr(nonlinear, "NonlinearPreprocessor", TrackedProcessor)
    dock = GrayWindowDock()
    qtbot.addWidget(dock)
    dock.show()
    raw = np.full((96, 96), 40000, np.uint16)
    raw[10:74] = np.random.default_rng(42).integers(20600, 21100, (64, 96))
    original = raw.copy()
    assert [dock.algorithm_combo.itemText(i) for i in range(2)] == ["默认", "非线性"]
    default = dock.set_image(raw)
    np.testing.assert_array_equal(default, window_to_uint8(raw, *auto_window(raw)))
    assert not calls
    with qtbot.waitSignal(dock.imageChanged, timeout=1000) as signal:
        dock.algorithm_combo.setCurrentIndex(1)
    expected = reference(raw)
    np.testing.assert_array_equal(signal.args[0], expected)
    assert np.any(expected != default)
    assert dock.display_image() is signal.args[0]
    assert dock.display_image() is signal.args[0]
    assert dock.raw_image is raw
    assert dock.histogram.counts.sum() == raw.size
    assert not dock.minimum_spin.isEnabled()
    assert not dock.histogram.item.region.isVisible()
    assert len(calls) == 1 and calls[0] is raw
    assert closed == [True]

    dock.auto_button.click()
    np.testing.assert_array_equal(dock.display_image(), expected)
    assert len(calls) == 2 and calls[1] is raw
    assert closed == [True, True]
    np.testing.assert_array_equal(raw, original)

    gray8 = np.array([[0, 10, 255]], np.uint8)
    assert dock.set_image(gray8) is None
    assert not dock.algorithm_combo.isEnabled()
    assert dock.algorithm_combo.currentText() == "默认"
    assert not dock.controls.isEnabled()
    assert not dock.histogram.item.region.isVisible()
    assert dock.set_image(np.zeros((32, 32, 3), np.uint8)) is None
    assert not dock.controls.isEnabled()
    assert len(calls) == 2

    next_raw = raw.copy()
    next_raw[10:74] += 800
    np.testing.assert_array_equal(dock.set_image(next_raw), reference(next_raw))
    assert dock.algorithm_combo.currentText() == "非线性"
    assert len(calls) == 3 and calls[2] is next_raw
    assert closed == [True, True, True]
    dock.reset_button.click()
    assert dock.algorithm_combo.currentText() == "默认"
    assert dock.minimum_spin.isEnabled()
    assert dock.histogram.item.region.isVisible()
    np.testing.assert_array_equal(dock.display_image(), window_to_uint8(next_raw, 0, 65535))


@pytest.mark.parametrize("available", [False, True])
def test_nonlinear_error_reports_default_and_closes_processor(qtbot, monkeypatch, available):
    closed = []

    class FailingProcessor:
        def __init__(self, background_value, workers):
            assert background_value == 40000
            assert workers == 8

        def __call__(self, image):
            raise RuntimeError("测试处理错误")

        def close(self):
            closed.append(True)

    module = SimpleNamespace(NonlinearPreprocessor=FailingProcessor) if available else None
    monkeypatch.setitem(sys.modules, "dlcv_core.image.nonlinear", module)
    dock = GrayWindowDock()
    qtbot.addWidget(dock)
    dock.show()
    raw = np.array([[0, 21000, 23000, 40000]], np.uint16)
    default = dock.set_image(raw)
    assert dock.algorithm_error.isHidden()
    with qtbot.waitSignal(dock.imageChanged, timeout=1000) as signal:
        dock.algorithm_combo.setCurrentIndex(1)
    assert dock.algorithm_combo.currentText() == "默认"
    assert not dock.algorithm_error.isHidden()
    reason = "测试处理错误" if available else "请更新 dlcv_core"
    assert reason in dock.algorithm_error.text()
    assert dock.minimum_spin.isEnabled()
    assert dock.histogram.item.region.isVisible()
    assert closed == ([True] if available else [])
    np.testing.assert_array_equal(signal.args[0], default)


@pytest.mark.gui
def test_real_window_switches_gray_panel_and_preserves_8bit_canvas(qtbot, monkeypatch, tmp_path):
    from labelme.config import get_config
    from labelme.dlcv.app import MainWindow
    from labelme.dlcv.store import STORE

    monkeypatch.setattr(sys, "argv", ["pytest"])
    monkeypatch.setattr(STORE, "brightness_contrast_values", (1.0, 1.0))
    gray8 = np.array([[0, 17, 128], [255, 92, 33]], np.uint8)
    color = np.stack([gray8, 255 - gray8, gray8 // 2], axis=2)
    first = gray8.astype(np.uint16) + 2000
    latest = first + 10000
    for name, data in (("gray.png", gray8), ("color.png", color),
                       ("first.tif", first), ("latest.tif", latest)):
        Image.fromarray(data).save(tmp_path / name)

    def open_image(name):
        assert window.loadFile(str(tmp_path / name)) is not False
        QtWidgets.QApplication.processEvents()

    def check_canvas(rgb):
        image = window.canvas.pixmap.toImage()
        assert image.size() == QtCore.QSize(rgb.shape[1], rgb.shape[0])
        pixels = [[image.pixelColor(x, y).getRgb()[:3] for x in range(image.width())]
                  for y in range(image.height())]
        np.testing.assert_array_equal(pixels, rgb)

    gray_rgb = np.repeat(gray8[:, :, None], 3, axis=2)
    with monkeypatch.context() as imports:
        imports.setitem(sys.modules, "labelme.dlcv.widget.gray_histogram", None)
        window = MainWindow(config=get_config())
        qtbot.addWidget(window)
        window.show()
        QtWidgets.QApplication.processEvents()
        assert window.gray_window_dock is None
        for name, rgb in (("gray.png", gray_rgb), ("color.png", color)):
            open_image(name)
            assert window.gray_window_dock is None
            check_canvas(rgb)

    open_image("first.tif")
    dock = window.gray_window_dock
    assert isinstance(dock, GrayWindowDock)
    assert dock in window.tabifiedDockWidgets(window.setting_dock)
    for ordinary in ("gray.png", "color.png", None):
        if ordinary is None:
            window.closeFile()
            QtWidgets.QApplication.processEvents()
        else:
            open_image(ordinary)
            check_canvas(gray_rgb if ordinary == "gray.png" else color)
        assert window.gray_window_dock is dock and dock.isHidden()
        assert dock.raw_image is None and dock.info.text() == ""
        if dock.histogram is not None:
            assert dock.histogram.source_image.image is None and dock.histogram.counts is None
        open_image("latest.tif")
        assert window.gray_window_dock is dock and not dock.isHidden()
        dock.raise_()
        qtbot.waitUntil(lambda: dock.histogram is not None)
        np.testing.assert_array_equal(dock.histogram.source_image.image, latest)


@pytest.mark.gui
def test_next_uint16_image_keeps_selected_tab_and_defers_histogram(qtbot, monkeypatch, tmp_path):
    from labelme.config import get_config
    from labelme.dlcv.app import MainWindow

    monkeypatch.setattr(sys, "argv", ["pytest"])
    raw = np.arange(24, dtype=np.uint16).reshape(4, 6)
    images = [raw + offset for offset in (1000, 2000, 3000)]
    paths = [tmp_path / f"{index}.tif" for index in range(len(images))]
    for path, image in zip(paths, images):
        Image.fromarray(image).save(path)
    window = MainWindow(config=get_config())
    qtbot.addWidget(window)
    window.show()
    window.importDirImages(str(tmp_path), restore=False)
    window.fileListWidget.select_file_path(str(paths[0]))
    qtbot.waitUntil(lambda: window.gray_window_dock is not None)
    dock = window.gray_window_dock
    dock.raise_()
    qtbot.waitUntil(lambda: dock.histogram is not None)
    histogram = dock.histogram
    np.testing.assert_array_equal(histogram.source_image.image, images[0])

    window.setting_dock.raise_()
    qtbot.waitUntil(lambda: dock.visibleRegion().isEmpty())
    with patch.object(histogram, "set_image", wraps=histogram.set_image) as update:
        for path, image in zip(paths[1:], images[1:]):
            window.openNextImg()
            qtbot.waitUntil(lambda: Path(window.filename or "") == path)
            QtWidgets.QApplication.processEvents()
            assert not dock.isHidden() and dock.visibleRegion().isEmpty()
            assert not window.setting_dock.visibleRegion().isEmpty()
            np.testing.assert_array_equal(dock.raw_image, image)
            assert all(call.args[0] is None for call in update.call_args_list)
        dock.raise_()
        qtbot.waitUntil(lambda: np.array_equal(histogram.source_image.image, images[-1]))
        rendered = [call.args[0] for call in update.call_args_list if call.args[0] is not None]
        assert len(rendered) == 1
        np.testing.assert_array_equal(rendered[0], images[-1])


@pytest.mark.gui
@pytest.mark.parametrize("nonlinear", [False, True])
def test_real_window_preserves_annotations_view_and_raw_tiff(qtbot, monkeypatch, tmp_path, nonlinear):
    if nonlinear:
        pytest.importorskip("dlcv_core.image.nonlinear")
    from labelme.config import get_config
    from labelme.dlcv.app import MainWindow
    from labelme.dlcv.shape import Shape
    from labelme.dlcv.store import STORE

    monkeypatch.setattr(sys, "argv", ["pytest"])
    monkeypatch.setattr(STORE, "brightness_contrast_values", (1.5, 1.5))
    raw = np.linspace(21000, 23000, 256 * 256).reshape(256, 256).astype(np.uint16)
    path = tmp_path / "窄范围.tif"
    Image.fromarray(raw).save(path)
    original_hash = hashlib.sha256(path.read_bytes()).digest()
    config = get_config()
    config["auto_save"] = False
    config["keep_prev"] = False
    window = MainWindow(config=config)
    qtbot.addWidget(window)
    try:
        assert window.loadFile(str(path)) is not False
        assert window.gray_window_dock is None
        assert window.canvas.pixmap.size() == QtCore.QSize(256, 256)
        preview = window.canvas.pixmap.toImage()
        assert preview.pixelColor(0, 0).red() == 0
        assert preview.pixelColor(255, 255).red() == 255
        window.show()
        qtbot.waitUntil(lambda: window.gray_window_dock is not None)
        dock = window.gray_window_dock

        assert not dock.features() & QtWidgets.QDockWidget.DockWidgetClosable
        assert dock.features() & QtWidgets.QDockWidget.DockWidgetMovable
        assert dock.features() & QtWidgets.QDockWidget.DockWidgetFloatable
        assert dock.toggleViewAction() not in window.menus.view.actions()
        assert not dock.isHidden()
        np.testing.assert_array_equal(dock.raw_image, raw)
        shape = Shape(label="defect", shape_type="rectangle")
        shape.addPoint(QtCore.QPointF(10, 20))
        shape.addPoint(QtCore.QPointF(50, 60))
        shape.close()
        window.loadShapes([shape])
        window.canvas.selectShapes([shape])
        window.canvas.storeShapes()
        window.setDirty()
        window.canvas.scale = 1.5
        window.canvas.offset = QtCore.QPointF(7, 9)
        shapes = window.canvas.shapes[:]
        selected = window.canvas.selectedShapes[:]
        backups = list(window.canvas.shapesBackups)
        dirty = window.dirty
        if nonlinear:
            previous = window.image.copy()
            with qtbot.waitSignal(dock.imageChanged, timeout=1000):
                dock.algorithm_combo.setCurrentIndex(1)
            assert dock.algorithm_combo.currentText() == "非线性"
            assert window.image != previous
            assert window.image.pixelColor(122, 127).red() == dock.display_image()[127, 122]
        else:
            dock.minimum_spin.setValue(21300)
            with qtbot.waitSignal(dock.imageChanged, timeout=1000):
                dock.maximum_spin.setValue(22062)
            assert window.image.pixelColor(0, 0).red() == 0
            assert window.image.pixelColor(255, 255).red() == 255
        assert window.canvas.shapes == shapes
        assert window.canvas.shapes[0] is shape
        assert window.canvas.selectedShapes == selected
        assert window.canvas.shapesBackups == backups
        assert window.canvas.scale == 1.5
        assert window.canvas.offset == QtCore.QPointF(7, 9)
        assert window.dirty == dirty
        assert window.canvas.pixmap.size() == window.image.size()
        assert hashlib.sha256(path.read_bytes()).digest() == original_hash
        np.testing.assert_array_equal(dock.raw_image, raw)

        # 沿用既有标注保存机制，但不能把显示副本写回 TIFF 像素。
        window.saveLabels(str(path.with_suffix(".json")))
        decoded = cv2.imdecode(np.fromfile(str(path), np.uint8), -1)
        np.testing.assert_array_equal(decoded, raw)
        assert decoded.dtype == np.uint16
        window.setClean()
        color = tmp_path / "color.png"
        Image.new("RGB", (32, 32), (20, 40, 60)).save(color)
        window.loadFile(str(color))
        assert dock.raw_image is None
        assert not dock.controls.isEnabled()
        window.resetState()
        assert not dock.controls.isEnabled()
    finally:
        window.setClean()
        window.close()
