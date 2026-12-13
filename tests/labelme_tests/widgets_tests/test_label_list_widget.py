# -*- encoding: utf-8 -*-

import pytest

from labelme.widgets import LabelListWidget
from labelme.widgets import LabelListWidgetItem


@pytest.mark.gui
def test_label_list_selects_shape_and_emits_matching_item(qtbot):
    widget = LabelListWidget()
    qtbot.addWidget(widget)
    first = LabelListWidgetItem("person <font color='red'>●</font>", object())
    second = LabelListWidgetItem("dog <font color='blue'>●</font>", object())
    widget.addItem(first)
    widget.addItem(second)
    widget.show()
    qtbot.waitExposed(widget)

    with qtbot.waitSignal(widget.itemSelectionChanged, timeout=1000) as signal:
        widget.selectShapes([second.shape(), second.shape(), object()])
    assert signal.args == [[second], []]
    assert widget.selectedItems() == [second]
    assert widget.findItemByShape(first.shape()) is first
