"""Canvas draws larger shapes underneath smaller ones and hits smaller shapes first."""

from types import SimpleNamespace

import numpy as np
import pytest
from qtpy import QtCore
from qtpy import QtGui
from qtpy import QtWidgets

from labelme.dlcv import canvas as canvas_module
from labelme.dlcv import shape as shape_module
from labelme.dlcv.canvas import Canvas
from labelme.dlcv.canvas import _shape_layer_area
from labelme.dlcv.shape import Shape


@pytest.fixture(scope="module")
def layer_qapp():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


@pytest.fixture
def layer_canvas(layer_qapp, monkeypatch):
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
    for name, rgba in (
        ("line_color", (0, 255, 0, 255)),
        ("fill_color", (0, 255, 0, 64)),
        ("select_line_color", (255, 255, 255, 255)),
        ("select_fill_color", (0, 255, 0, 128)),
        ("vertex_fill_color", (0, 255, 0, 255)),
        ("hvertex_fill_color", (255, 255, 255, 255)),
    ):
        monkeypatch.setattr(Shape, name, QtGui.QColor(*rgba))
    monkeypatch.setattr(Shape, "scale", 1.0)

    canvas = Canvas()
    canvas.resize(400, 400)
    pixmap = QtGui.QPixmap(400, 400)
    pixmap.fill(QtCore.Qt.black)
    canvas.loadPixmap(pixmap)
    canvas.setEditing(True)

    def sync_selection(shapes):
        for shape in canvas.shapes:
            shape.selected = shape in shapes
        canvas.selectedShapes = list(shapes)

    canvas.selectionChanged.connect(sync_selection)
    yield canvas
    while QtWidgets.QApplication.overrideCursor() is not None:
        QtWidgets.QApplication.restoreOverrideCursor()
    canvas.close()
    canvas.deleteLater()
    QtCore.QCoreApplication.sendPostedEvents(None, QtCore.QEvent.DeferredDelete)


def _rect_polygon(x1, y1, x2, y2, label="poly", color=None):
    shape = Shape(
        label=label,
        shape_type="polygon",
        points=[[x1, y1], [x2, y1], [x2, y2], [x1, y2]],
    )
    if color is not None:
        r, g, b = color
        shape.line_color = QtGui.QColor(r, g, b, 255)
        shape.fill_color = QtGui.QColor(r, g, b, 255)
        shape.select_line_color = QtGui.QColor(r, g, b, 255)
        shape.select_fill_color = QtGui.QColor(r, g, b, 255)
    return shape


def _mouse(
    canvas,
    event_type,
    pos,
    button=QtCore.Qt.NoButton,
    buttons=QtCore.Qt.NoButton,
    modifiers=QtCore.Qt.NoModifier,
):
    ev = QtGui.QMouseEvent(event_type, QtCore.QPointF(*pos), button, buttons, modifiers)
    if event_type == QtCore.QEvent.MouseMove:
        canvas.mouseMoveEvent(ev)
    elif event_type == QtCore.QEvent.MouseButtonPress:
        canvas.mousePressEvent(ev)
    elif event_type == QtCore.QEvent.MouseButtonRelease:
        canvas.mouseReleaseEvent(ev)


def _render_canvas(canvas):
    image = QtGui.QImage(canvas.size(), QtGui.QImage.Format_ARGB32_Premultiplied)
    image.fill(QtCore.Qt.black)
    canvas.render(image)
    return image


def test_paint_order_puts_smaller_shape_on_top_and_keeps_shapes_list(
    layer_canvas, monkeypatch
):
    small = _rect_polygon(150, 150, 190, 190, label="small", color=(0, 220, 0))
    large = _rect_polygon(80, 80, 320, 320, label="large", color=(220, 0, 0))
    # Small shape is first in canvas.shapes; large shape must still be painted first.
    layer_canvas.loadShapes([small, large])
    layer_canvas.selectShapes([small, large])

    paint_order = []
    for shape in (small, large):
        orig = shape.paint

        def wrap(s, o):
            def _wrapped(*args, **kwargs):
                paint_order.append(s.label)
                return o(*args, **kwargs)
            return _wrapped

        monkeypatch.setattr(shape, "paint", wrap(shape, orig))

    rendered = _render_canvas(layer_canvas)
    assert paint_order == ["large", "small"]
    assert [s.label for s in layer_canvas.shapes] == ["small", "large"]
    assert [s.label for s in layer_canvas.shapesBackups[-1]] == ["small", "large"]

    center_pixel = rendered.pixelColor(170, 170)
    outer_pixel = rendered.pixelColor(100, 100)
    assert center_pixel.green() > center_pixel.red()
    assert outer_pixel.red() > outer_pixel.green()


def test_equal_area_shapes_keep_creation_paint_and_hit_order(layer_canvas, monkeypatch):
    first = _rect_polygon(100, 100, 200, 200, label="first")
    second = _rect_polygon(120, 120, 220, 220, label="second")
    layer_canvas.loadShapes([first, second])

    paint_order = []
    for shape in (first, second):
        orig = shape.paint

        def wrap(s, o):
            def _wrapped(*args, **kwargs):
                paint_order.append(s.label)
                return o(*args, **kwargs)
            return _wrapped

        monkeypatch.setattr(shape, "paint", wrap(shape, orig))

    _render_canvas(layer_canvas)
    assert paint_order == ["first", "second"]

    _mouse(layer_canvas, QtCore.QEvent.MouseMove, (160, 160))
    assert layer_canvas.hShape is second
    _mouse(
        layer_canvas,
        QtCore.QEvent.MouseButtonPress,
        (160, 160),
        QtCore.Qt.LeftButton,
        QtCore.Qt.LeftButton,
    )
    assert layer_canvas.selectedShapes == [second]


def test_hover_click_and_ctrl_selection_prioritize_small_shape(layer_canvas):
    small = _rect_polygon(150, 150, 190, 190, label="small")
    large = _rect_polygon(80, 80, 320, 320, label="large")
    layer_canvas.loadShapes([small, large])

    # Hover inside small shape (interior, edge, vertex)
    _mouse(layer_canvas, QtCore.QEvent.MouseMove, (170, 170))
    assert layer_canvas.hShape is small
    _mouse(layer_canvas, QtCore.QEvent.MouseMove, (170, 150))
    assert layer_canvas.hShape is small
    assert layer_canvas.hEdge == 1
    _mouse(layer_canvas, QtCore.QEvent.MouseMove, (150, 150))
    assert layer_canvas.hShape is small
    assert layer_canvas.hVertex == 0

    # Left-click inside small shape selects small
    _mouse(layer_canvas, QtCore.QEvent.MouseMove, (170, 170))
    _mouse(
        layer_canvas,
        QtCore.QEvent.MouseButtonPress,
        (170, 170),
        QtCore.Qt.LeftButton,
        QtCore.Qt.LeftButton,
    )
    assert layer_canvas.selectedShapes == [small]

    # Left-click on large-only area selects large
    _mouse(layer_canvas, QtCore.QEvent.MouseMove, (100, 100))
    assert layer_canvas.hShape is large
    _mouse(
        layer_canvas,
        QtCore.QEvent.MouseButtonPress,
        (100, 100),
        QtCore.Qt.LeftButton,
        QtCore.Qt.LeftButton,
    )
    assert layer_canvas.selectedShapes == [large]

    # Ctrl+click inside small shape adds small on top of large
    _mouse(layer_canvas, QtCore.QEvent.MouseMove, (170, 170))
    _mouse(
        layer_canvas,
        QtCore.QEvent.MouseButtonPress,
        (170, 170),
        QtCore.Qt.LeftButton,
        QtCore.Qt.LeftButton,
        QtCore.Qt.ControlModifier,
    )
    assert layer_canvas.selectedShapes == [large, small]

    # Right-click inside small shape picks small when unselected
    layer_canvas.deSelectShape()
    _mouse(layer_canvas, QtCore.QEvent.MouseMove, (170, 170))
    _mouse(
        layer_canvas,
        QtCore.QEvent.MouseButtonPress,
        (170, 170),
        QtCore.Qt.RightButton,
        QtCore.Qt.RightButton,
    )
    assert layer_canvas.selectedShapes == [small]
    assert [s.label for s in layer_canvas.shapes] == ["small", "large"]


def test_geometry_types_and_rotation_arrow_priority(layer_canvas):
    point = Shape(label="pt", shape_type="point", points=[[170, 170]])
    line = Shape(label="ln", shape_type="line", points=[[150, 170], [190, 170]])
    rect = Shape(label="rect", shape_type="rectangle", points=[[130, 130], [210, 210]])
    circle = Shape(label="cir", shape_type="circle", points=[[170, 170], [230, 170]])
    rot_small = Shape(
        label="rot_small",
        shape_type="rotation",
        direction=0.0,
        points=[[140, 140], [200, 140], [200, 200], [140, 200]],
    )
    rot_large = Shape(
        label="rot_large",
        shape_type="rotation",
        direction=0.0,
        points=[[100, 140], [200, 140], [200, 240], [100, 240]],
    )
    mask_shape = Shape(
        label="mask",
        shape_type="mask",
        points=[[10, 10], [20, 20]],
        mask=np.ones((10, 10), dtype=bool),
    )

    assert _shape_layer_area(point) == 0.0
    assert _shape_layer_area(line) == 0.0
    assert _shape_layer_area(rect) == pytest.approx(6400.0)
    assert _shape_layer_area(circle) == pytest.approx(3.141592653589793 * 3600.0)
    assert _shape_layer_area(rot_small) == pytest.approx(3600.0)
    assert _shape_layer_area(rot_large) == pytest.approx(10000.0)
    assert _shape_layer_area(mask_shape) == pytest.approx(100.0)

    # Point inside large rect is hovered first
    layer_canvas.loadShapes([point, rect])
    _mouse(layer_canvas, QtCore.QEvent.MouseMove, (170, 170))
    assert layer_canvas.hShape is point

    # Coincident right edges at x=200: both arrows start near (200, 170) / (200, 190).
    # Put rot_small before rot_large and overlap centers so their arrow shafts coincide.
    rot_small.points = [
        QtCore.QPointF(150, 150),
        QtCore.QPointF(210, 150),
        QtCore.QPointF(210, 210),
        QtCore.QPointF(150, 210),
    ]
    rot_large.points = [
        QtCore.QPointF(90, 130),
        QtCore.QPointF(210, 130),
        QtCore.QPointF(210, 230),
        QtCore.QPointF(90, 230),
    ]
    layer_canvas.loadShapes([rot_small, rot_large])
    arrow_start, arrow_end = rot_small._rotation_arrow_points()[:2]
    arrow_pos = (arrow_start + arrow_end) / 2
    _mouse(layer_canvas, QtCore.QEvent.MouseMove, (arrow_pos.x(), arrow_pos.y()))
    _mouse(
        layer_canvas,
        QtCore.QEvent.MouseButtonPress,
        (arrow_pos.x(), arrow_pos.y()),
        QtCore.Qt.LeftButton,
        QtCore.Qt.LeftButton,
    )
    assert layer_canvas.draggingArrow is True
    assert layer_canvas.hArrowShape is rot_small
    _mouse(
        layer_canvas,
        QtCore.QEvent.MouseButtonRelease,
        (arrow_pos.x(), arrow_pos.y()),
        QtCore.Qt.LeftButton,
        QtCore.Qt.NoButton,
    )


def test_direct_point_mutation_updates_layer_and_hit_order(layer_canvas, monkeypatch):
    shape_a = _rect_polygon(150, 150, 190, 190, label="a")
    shape_b = _rect_polygon(100, 100, 250, 250, label="b")
    layer_canvas.loadShapes([shape_a, shape_b])

    _mouse(layer_canvas, QtCore.QEvent.MouseMove, (170, 170))
    _mouse(
        layer_canvas,
        QtCore.QEvent.MouseButtonPress,
        (170, 170),
        QtCore.Qt.LeftButton,
        QtCore.Qt.LeftButton,
    )
    assert layer_canvas.selectedShapes == [shape_a]

    # Expand shape_a directly via QPointF mutations so it becomes larger than shape_b
    shape_a.points[0].setX(50)
    shape_a.points[0].setY(50)
    shape_a.points[1].setX(300)
    shape_a.points[1].setY(50)
    shape_a.points[2].setX(300)
    shape_a.points[2].setY(300)
    shape_a.points[3].setX(50)
    shape_a.points[3].setY(300)

    paint_order = []
    for shape in (shape_a, shape_b):
        orig = shape.paint

        def wrap(s, o):
            def _wrapped(*args, **kwargs):
                paint_order.append(s.label)
                return o(*args, **kwargs)
            return _wrapped

        monkeypatch.setattr(shape, "paint", wrap(shape, orig))

    _render_canvas(layer_canvas)
    assert paint_order == ["a", "b"]

    layer_canvas.deSelectShape()
    _mouse(layer_canvas, QtCore.QEvent.MouseMove, (170, 170))
    assert layer_canvas.hShape is shape_b
    _mouse(
        layer_canvas,
        QtCore.QEvent.MouseButtonPress,
        (170, 170),
        QtCore.Qt.LeftButton,
        QtCore.Qt.LeftButton,
    )
    assert layer_canvas.selectedShapes == [shape_b]
