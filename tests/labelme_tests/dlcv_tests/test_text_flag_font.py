"""Text flags use the readable annotation font and matching edit bounds."""

from unittest.mock import Mock

import pytest
from qtpy import QtCore, QtGui, QtWidgets

from labelme.dlcv.canvas import Canvas


@pytest.fixture
def text_flag_canvas():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    window = QtWidgets.QWidget()
    window.get_text_flag = lambda: "O0o I1l| 中文"
    window.edit_text_flag = Mock()
    canvas = Canvas(parent=window)
    canvas.setFont(QtGui.QFont("Times New Roman", 12))
    yield canvas, window
    window.close()
    window.deleteLater()
    app.sendPostedEvents(None, QtCore.QEvent.DeferredDelete)


@pytest.mark.parametrize("scale", [0.5, 1, 2])
def test_text_flag_draws_with_readable_font_and_restores_painter(text_flag_canvas, scale):
    canvas, window = text_flag_canvas

    class RecordingPainter(QtGui.QPainter):
        def drawText(self, rect, alignment, text):
            self.drawn = (rect, self.font(), self.transform(), text)
            return super().drawText(rect, alignment, text)

    image = QtGui.QImage(600, 350, QtGui.QImage.Format_ARGB32_Premultiplied)
    image.fill(QtCore.Qt.white)
    painter = RecordingPainter(image)
    painter.setFont(canvas.font())
    painter.scale(scale, scale)
    original_font, original_transform = painter.font(), painter.transform()
    try:
        canvas._draw_text_flag_on_canvas(painter)
        rect, font, transform, text = painter.drawn
        assert font.families()[0] == "Consolas"
        assert font.pointSize() == 20
        assert transform.isIdentity()
        assert text == window.get_text_flag()
        metrics = QtGui.QFontMetrics(font, canvas)
        assert rect.width() == metrics.horizontalAdvance(text) + 20
        assert rect.height() == metrics.height() + 10
        assert rect.topLeft() == QtCore.QPointF(10, 200)
        assert painter.font() == original_font
        assert painter.transform() == original_transform
    finally:
        painter.end()


def test_double_click_text_flag_uses_rendered_bounds(text_flag_canvas):
    canvas, window = text_flag_canvas
    _, rect = canvas._text_flag_layout(window.get_text_flag())
    # The old hit test used a smaller font and y=10 instead of the painted y=200.
    position = QtCore.QPointF(rect.right() - 2, rect.center().y())
    event = QtGui.QMouseEvent(
        QtCore.QEvent.MouseButtonDblClick, position,
        QtCore.Qt.LeftButton, QtCore.Qt.LeftButton, QtCore.Qt.NoModifier,
    )
    assert rect.contains(event.pos()), (rect, event.pos())
    canvas.mouseDoubleClickEvent(event)
    window.edit_text_flag.assert_called_once_with()
