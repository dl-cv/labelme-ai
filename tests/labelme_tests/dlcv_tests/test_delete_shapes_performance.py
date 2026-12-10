"""批量删除与批量选中标注同步的性能与正确性回归测试。"""

import sys
from unittest.mock import Mock

import pytest
from PIL import Image
from qtpy import QtCore

from labelme.config import get_config
from labelme.dlcv.app import MainWindow
from labelme.dlcv.shape import Shape
from labelme.dlcv.store import STORE
from labelme.widgets.label_list_widget import LabelListWidget
from labelme.widgets.label_list_widget import LabelListWidgetItem


def create_polygon_shape(index):
    x0 = float((index % 10) * 40 + 10)
    y0 = float((index // 10) * 40 + 10)
    shape = Shape(
        label=f"cls_{index % 3}",
        shape_type="polygon",
        flags={},
    )
    for x, y in (
        (x0, y0),
        (x0 + 24.0, y0),
        (x0 + 24.0, y0 + 24.0),
        (x0, y0 + 24.0),
    ):
        shape.addPoint(QtCore.QPointF(x, y))
    shape.close()
    return shape


def build_window_with_shapes(tmp_path, monkeypatch, shape_count=160):
    monkeypatch.setattr(sys, "excepthook", sys.__excepthook__)
    previous_window = getattr(STORE, "_Store__main_window", None)
    image_path = tmp_path / "board.png"
    Image.new("RGB", (600, 800), (30, 40, 50)).save(image_path)
    config = get_config()
    config.update(auto_save=True, store_data=False, keep_prev=False)
    window = MainWindow(config=config)
    window.loadFile(str(image_path))
    shapes = [create_polygon_shape(i) for i in range(shape_count)]
    window.loadShapes(shapes)
    return window, previous_window


def cleanup_window(window, previous_window):
    if window is not None:
        window.setClean()
        window.close()
        window.deleteLater()
        QtCore.QCoreApplication.sendPostedEvents(
            window, QtCore.QEvent.DeferredDelete
        )
    STORE.register_main_window(previous_window)


@pytest.mark.gui
def test_delete_non_contiguous_shapes_does_not_reselect_or_resave(
    qapp, tmp_path, monkeypatch
):
    window = None
    previous_window = None
    try:
        window, previous_window = build_window_with_shapes(
            tmp_path, monkeypatch, shape_count=160
        )
        qapp.processEvents()

        targets = window.canvas.shapes[::2]
        window.canvas.selectShapes(targets)
        assert len(window.canvas.selectedShapes) == 80
        backup_count = len(window.canvas.shapesBackups)

        save_mock = Mock(wraps=window.saveLabels)
        store_mock = Mock(wraps=window.canvas.storeShapes)
        select_mock = Mock(wraps=window.canvas.selectShapes)
        order_mock = Mock(wraps=window.labelOrderChanged)
        monkeypatch.setattr(window, "saveLabels", save_mock)
        monkeypatch.setattr(window.canvas, "storeShapes", store_mock)
        monkeypatch.setattr(window.canvas, "selectShapes", select_mock)
        monkeypatch.setattr(window, "labelOrderChanged", order_mock)

        window.deleteSelectedShape()
        qapp.processEvents()

        assert len(window.canvas.shapes) == 80
        assert len(window.labelList) == 80
        assert window.canvas.selectedShapes == []
        assert window.actions.delete.isEnabled() is False
        assert save_mock.call_count == 1
        assert store_mock.call_count == 1
        assert select_mock.call_count == 0
        assert order_mock.call_count == 0
        assert len(window.canvas.shapesBackups) == backup_count + 1

        window.undoShapeEdit()
        assert len(window.canvas.shapes) == 160
        assert len(window.labelList) == 160
    finally:
        cleanup_window(window, previous_window)


@pytest.mark.gui
def test_delete_single_shape_and_remove_item_suppress_item_dropped(
    qapp, tmp_path, monkeypatch
):
    window = None
    previous_window = None
    try:
        window, previous_window = build_window_with_shapes(
            tmp_path, monkeypatch, shape_count=12
        )
        qapp.processEvents()

        dropped_calls = []
        window.labelList.itemDropped.connect(lambda: dropped_calls.append(1))
        save_mock = Mock(wraps=window.saveLabels)
        monkeypatch.setattr(window, "saveLabels", save_mock)

        window.canvas.selectShapes([window.canvas.shapes[3]])
        window.deleteSelectedShape()
        assert len(window.canvas.shapes) == 11
        assert len(window.labelList) == 11
        assert save_mock.call_count == 1
        assert dropped_calls == []

        window.undoShapeEdit()
        assert len(window.canvas.shapes) == 12
        assert len(window.labelList) == 12

        item = window.labelList[0]
        window.labelList.removeItem(item)
        assert len(window.labelList) == 11
        assert dropped_calls == []
    finally:
        cleanup_window(window, previous_window)


@pytest.mark.gui
def test_delete_without_selection_is_noop(qapp, tmp_path, monkeypatch):
    window = None
    previous_window = None
    try:
        window, previous_window = build_window_with_shapes(
            tmp_path, monkeypatch, shape_count=6
        )
        qapp.processEvents()
        window.canvas.selectShapes([])

        save_mock = Mock(wraps=window.saveLabels)
        monkeypatch.setattr(window, "saveLabels", save_mock)
        window.deleteSelectedShape()

        assert save_mock.call_count == 0
        assert len(window.canvas.shapes) == 6
    finally:
        cleanup_window(window, previous_window)


def test_model_remove_rows_still_emits_item_dropped_for_drag_reorder():
    widget = LabelListWidget()
    for i in range(4):
        widget.addItem(LabelListWidgetItem(text=f"item_{i}"))
    dropped = []
    widget.itemDropped.connect(lambda: dropped.append(1))

    assert widget.model().removeRows(1, 1) is True
    assert dropped == [1]


@pytest.mark.gui
def test_shape_selection_changed_uses_batch_select_without_find_item_scan(
    qapp, tmp_path, monkeypatch
):
    window = None
    previous_window = None
    try:
        window, previous_window = build_window_with_shapes(
            tmp_path, monkeypatch, shape_count=160
        )
        qapp.processEvents()

        find_mock = Mock(wraps=window.labelList.findItemByShape)
        monkeypatch.setattr(window.labelList, "findItemByShape", find_mock)

        subset = window.canvas.shapes[::3]
        window.canvas.selectShapes(subset)
        selected_shapes = [item.shape() for item in window.labelList.selectedItems()]
        assert {id(s) for s in selected_shapes} == {id(s) for s in subset}
        assert find_mock.call_count == 0

        window.canvas.selectShapes(window.canvas.shapes)
        assert len(window.labelList.selectedItems()) == 160
        assert find_mock.call_count == 0
    finally:
        cleanup_window(window, previous_window)


@pytest.mark.gui
def test_canvas_delete_selected_clears_hover_state(qapp, tmp_path, monkeypatch):
    window = None
    previous_window = None
    try:
        window, previous_window = build_window_with_shapes(
            tmp_path, monkeypatch, shape_count=4
        )
        target = window.canvas.shapes[1]
        window.canvas.hShape = target
        window.canvas.hVertex = 0
        window.canvas.hEdge = 2
        window.canvas.selectShapes([target])

        deleted = window.canvas.deleteSelected()
        assert deleted == [target]
        assert window.canvas.hShape is None
        assert window.canvas.hVertex is None
        assert window.canvas.hEdge is None
    finally:
        cleanup_window(window, previous_window)


@pytest.mark.gui
def test_fix_shape_skips_redundant_validation_for_valid_polygon(
    qapp, tmp_path, monkeypatch
):
    window = None
    previous_window = None
    try:
        window, previous_window = build_window_with_shapes(
            tmp_path, monkeypatch, shape_count=1
        )
        valid_check = Mock(wraps=window.is_shape_valid)
        monkeypatch.setattr(window, "is_shape_valid", valid_check)

        valid_shape = create_polygon_shape(0)
        assert window.fix_shape(valid_shape) is valid_shape
        assert valid_check.call_count == 0

        bowtie_shape = Shape(
            label="bad",
            shape_type="polygon",
            flags={},
        )
        for x, y in ((0.0, 0.0), (20.0, 20.0), (20.0, 0.0), (0.0, 20.0)):
            bowtie_shape.addPoint(QtCore.QPointF(x, y))
        bowtie_shape.close()
        monkeypatch.setattr(window, "_repair_polygon_points_from_mask", lambda pts: None)
        repaired = window.fix_shape(bowtie_shape)
        assert repaired is not None
        assert window.is_shape_valid(repaired)
        assert valid_check.call_count == 2
    finally:
        cleanup_window(window, previous_window)
