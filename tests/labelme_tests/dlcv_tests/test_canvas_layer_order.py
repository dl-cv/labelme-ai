"""画布按面积从大到小绘制，小目标置于顶层并优先命中。"""

from types import SimpleNamespace

import numpy as np
import pytest
from qtpy import QtCore
from qtpy import QtGui
from qtpy import QtWidgets

from labelme.dlcv import canvas as canvas_module
from labelme.dlcv import shape as shape_module
from labelme.dlcv.canvas import Canvas
from labelme.dlcv.canvas import shape_layer_area
from labelme.dlcv.shape import Shape


@pytest.fixture
def layer_canvas(monkeypatch):
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    settings = SimpleNamespace(
        canvas_brush_enabled=True,
        canvas_display_shape_label=False,
        canvas_shape_label_font_size=10,
        canvas_shape_label_position="center",
        canvas_display_rotation_arrow=True,
        canvas_points_to_crosshair=False,
        canvas_display_shape_center_cross=False,
        canvas_shape_center_cross_length=10,
        canvas_highlight_start_point=False,
    )
    monkeypatch.setattr(canvas_module, "STORE", settings)
    monkeypatch.setattr(shape_module, "STORE", settings)
    for attr in ("line_color", "fill_color", "select_line_color",
                 "select_fill_color", "vertex_fill_color", "hvertex_fill_color"):
        monkeypatch.setattr(Shape, attr, QtGui.QColor(0, 255, 0, 128))
    monkeypatch.setattr(Shape, "scale", 1.0)
    canvas = Canvas()
    canvas.resize(400, 400)
    pixmap = QtGui.QPixmap(400, 400)
    pixmap.fill(QtCore.Qt.black)
    canvas.loadPixmap(pixmap)
    canvas.setEditing(True)
    canvas.selectionChanged.connect(lambda shapes: (
        [setattr(s, "selected", s in shapes) for s in canvas.shapes],
        setattr(canvas, "selectedShapes", list(shapes)),
    ))
    yield canvas
    while QtWidgets.QApplication.overrideCursor() is not None:
        QtWidgets.QApplication.restoreOverrideCursor()
    canvas.close()
    canvas.deleteLater()
    QtCore.QCoreApplication.sendPostedEvents(None, QtCore.QEvent.DeferredDelete)
    app.processEvents()


def make_poly(x1, y1, x2, y2, label, color=None):
    shape = Shape(
        label=label, shape_type="polygon",
        points=[[x1, y1], [x2, y1], [x2, y2], [x1, y2]],
    )
    if color is not None:
        for attr in ("line_color", "fill_color",
                     "select_line_color", "select_fill_color"):
            setattr(shape, attr, QtGui.QColor(*color, 255))
    return shape


def hover(canvas, pos):
    ev = QtGui.QMouseEvent(
        QtCore.QEvent.MouseMove, QtCore.QPointF(*pos),
        QtCore.Qt.NoButton, QtCore.Qt.NoButton, QtCore.Qt.NoModifier,
    )
    canvas.mouseMoveEvent(ev)


def press(canvas, pos, btn=QtCore.Qt.LeftButton, mod=QtCore.Qt.NoModifier):
    hover(canvas, pos)
    ev = QtGui.QMouseEvent(
        QtCore.QEvent.MouseButtonPress, QtCore.QPointF(*pos), btn, btn, mod,
    )
    canvas.mousePressEvent(ev)


def paint_order_of(canvas, monkeypatch):
    order = []
    for s in canvas.shapes:
        orig = s.paint
        monkeypatch.setattr(
            s, "paint",
            lambda *a, _s=s, _o=orig, **kw: (order.append(_s.label), _o(*a, **kw))[1],
        )
    img = QtGui.QImage(canvas.size(), QtGui.QImage.Format_ARGB32_Premultiplied)
    img.fill(QtCore.Qt.black)
    canvas.render(img)
    return order, img


def test_paint_layer_order_and_equal_area_preserved(layer_canvas, monkeypatch):
    small = make_poly(150, 150, 190, 190, "small", (0, 220, 0))
    large = make_poly(80, 80, 320, 320, "large", (220, 0, 0))
    layer_canvas.loadShapes([small, large])
    layer_canvas.selectShapes([small, large])
    order, img = paint_order_of(layer_canvas, monkeypatch)
    assert order == ["large", "small"]
    assert [s.label for s in layer_canvas.shapes] == ["small", "large"]
    assert [s.label for s in layer_canvas.shapesBackups[-1]] == ["small", "large"]
    assert img.pixelColor(170, 170).green() > img.pixelColor(170, 170).red()
    assert img.pixelColor(100, 100).red() > img.pixelColor(100, 100).green()

    first = make_poly(100, 100, 200, 200, "a")
    second = make_poly(120, 120, 220, 220, "b")
    layer_canvas.loadShapes([first, second])
    assert paint_order_of(layer_canvas, monkeypatch)[0] == ["a", "b"]
    hover(layer_canvas, (160, 160))
    assert layer_canvas.hShape is second


def test_hover_click_ctrl_and_right_click_prefer_small_shape(layer_canvas):
    small = make_poly(150, 150, 190, 190, "small")
    large = make_poly(80, 80, 320, 320, "large")
    layer_canvas.loadShapes([small, large])
    for pos, edge, vertex in [
        ((170, 170), None, None), ((170, 150), 1, None), ((150, 150), None, 0),
    ]:
        hover(layer_canvas, pos)
        assert (layer_canvas.hShape, layer_canvas.hEdge, layer_canvas.hVertex) == (
            small, edge, vertex,
        )

    press(layer_canvas, (170, 170))
    assert layer_canvas.selectedShapes == [small]
    press(layer_canvas, (100, 100))
    assert layer_canvas.selectedShapes == [large]
    press(layer_canvas, (170, 170), mod=QtCore.Qt.ControlModifier)
    assert layer_canvas.selectedShapes == [large, small]
    layer_canvas.deSelectShape()
    press(layer_canvas, (170, 170), btn=QtCore.Qt.RightButton)
    assert layer_canvas.selectedShapes == [small]


def test_geometry_areas_point_hover_and_rotation_arrow(layer_canvas):
    pt = Shape(label="pt", shape_type="point", points=[[170, 170]])
    ln = Shape(label="ln", shape_type="line", points=[[150, 170], [190, 170]])
    rect = Shape(label="rect", shape_type="rectangle", points=[[130, 130], [210, 210]])
    cir = Shape(label="cir", shape_type="circle", points=[[170, 170], [230, 170]])
    rot_s = Shape(label="rs", shape_type="rotation", direction=0.0,
                  points=[[150, 150], [210, 150], [210, 210], [150, 210]])
    rot_l = Shape(label="rl", shape_type="rotation", direction=0.0,
                  points=[[90, 130], [210, 130], [210, 230], [90, 230]])
    msk = Shape(label="msk", shape_type="mask", points=[[10, 10], [20, 20]],
                mask=np.ones((10, 10), dtype=bool))
    assert (
        shape_layer_area(pt), shape_layer_area(ln), shape_layer_area(msk),
    ) == (0.0, 0.0, 100.0)
    assert shape_layer_area(rect) == pytest.approx(6400.0)
    assert shape_layer_area(cir) == pytest.approx(np.pi * 3600.0)
    assert shape_layer_area(rot_s) < shape_layer_area(rot_l)

    layer_canvas.loadShapes([pt, rect])
    hover(layer_canvas, (170, 170))
    assert layer_canvas.hShape is pt

    layer_canvas.loadShapes([rot_s, rot_l])
    s, e = rot_s._rotation_arrow_points()[:2]
    ap = ((s + e) / 2).x(), ((s + e) / 2).y()
    press(layer_canvas, ap)
    assert layer_canvas.draggingArrow and layer_canvas.hArrowShape is rot_s
    layer_canvas.mouseReleaseEvent(QtGui.QMouseEvent(
        QtCore.QEvent.MouseButtonRelease, QtCore.QPointF(*ap),
        QtCore.Qt.LeftButton, QtCore.Qt.NoButton, QtCore.Qt.NoModifier,
    ))


def test_point_mutation_reverses_layer_and_hit_order(layer_canvas, monkeypatch):
    a, b = make_poly(150, 150, 190, 190, "a"), make_poly(100, 100, 250, 250, "b")
    layer_canvas.loadShapes([a, b])
    for i, (x, y) in enumerate([(50, 50), (300, 50), (300, 300), (50, 300)]):
        a.points[i].setX(x)
        a.points[i].setY(y)
    assert paint_order_of(layer_canvas, monkeypatch)[0] == ["a", "b"]
    press(layer_canvas, (170, 170))
    assert layer_canvas.selectedShapes == [b]
