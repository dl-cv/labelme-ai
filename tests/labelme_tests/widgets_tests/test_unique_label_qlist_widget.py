import pytest
from qtpy import QtCore

from labelme.widgets.unique_label_qlist_widget import UniqueLabelQListWidget


@pytest.fixture
def widget(qtbot):
    widget = UniqueLabelQListWidget()
    for label in ("person", "dog"):
        item = widget.createItemFromLabel(label)
        widget.addItem(item)
        widget.setItemLabel(item, label, (255, 0, 0))
    widget.resize(200, 200)
    widget.show()
    qtbot.addWidget(widget)
    qtbot.waitExposed(widget)
    return widget


@pytest.mark.gui
def test_clearing_selection_by_clicking_blank_area_resets_current_item(
    widget, qtbot
):
    widget.setCurrentRow(1)
    assert widget.currentRow() == 1

    blank_point = QtCore.QPoint(10, widget.viewport().height() - 10)
    qtbot.mouseClick(widget.viewport(), QtCore.Qt.LeftButton, pos=blank_point)

    assert widget.selectedItems() == []
    assert widget.currentRow() == -1


@pytest.mark.gui
def test_clearing_selection_with_escape_resets_current_item(widget, qtbot):
    widget.setCurrentRow(1)
    assert widget.currentRow() == 1

    qtbot.keyClick(widget, QtCore.Qt.Key_Escape)

    assert widget.selectedItems() == []
    assert widget.currentRow() == -1


def test_style_change_before_delete_does_not_fire_on_deleted_widget(qapp, monkeypatch):
    refreshes = []
    monkeypatch.setattr(
        UniqueLabelQListWidget, "_refresh_item_sizes",
        lambda self: refreshes.append(self),
    )
    widget = UniqueLabelQListWidget()
    destroyed = []
    widget.destroyed.connect(lambda: destroyed.append(True))
    item = widget.createItemFromLabel("person")
    widget.addItem(item)
    widget.setItemLabel(item, "person", (255, 0, 0))
    qapp.sendEvent(widget, QtCore.QEvent(QtCore.QEvent.StyleChange))
    assert widget._refresh_timer.isActive()
    widget.deleteLater()
    QtCore.QCoreApplication.sendPostedEvents(widget, QtCore.QEvent.DeferredDelete)
    qapp.processEvents()
    assert destroyed
    assert not refreshes
