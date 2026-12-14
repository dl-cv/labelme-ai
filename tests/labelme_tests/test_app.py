"""正式主窗的外部标注读取、切图及保存检查。"""

import json
import shutil
from pathlib import Path

import pytest
from qtpy.QtWidgets import QMessageBox

from labelme.config import get_config
from labelme.dlcv.app import MainWindow
from labelme.testing import assert_labelfile_sanity


@pytest.fixture
def sample_data(tmp_path):
    examples = Path(__file__).resolve().parents[2] / "examples"
    annotated = tmp_path / "annotated"
    shutil.copytree(examples / "instance_segmentation" / "data_annotated", annotated)
    tutorial = tmp_path / "tutorial"
    tutorial.mkdir()
    for name in ("apc2016_obj3.jpg", "apc2016_obj3.json"):
        shutil.copy2(examples / "tutorial" / name, tutorial / name)
    # 仓库教程 JSON 自带图片数据，但 imagePath 误指向 JSON；引用临时原图。
    tutorial_json = tutorial / "apc2016_obj3.json"
    data = json.loads(tutorial_json.read_text(encoding="utf-8"))
    data["imagePath"] = "apc2016_obj3.jpg"
    tutorial_json.write_text(json.dumps(data), encoding="utf-8")
    raw = tmp_path / "raw"
    raw.mkdir()
    for image_path in annotated.glob("*.jpg"):
        shutil.copy2(image_path, raw / image_path.name)
    return tmp_path


@pytest.fixture
def create_window(qtbot):
    windows = []

    def create(**kwargs):
        config = get_config()
        config["auto_save"] = False
        config["keep_prev"] = False
        window = MainWindow(config=config, **kwargs)
        window.actions.saveAuto.setChecked(False)
        qtbot.addWidget(window)
        windows.append(window)
        return window

    yield create
    for window in windows:
        window.setClean()


def _show_and_wait_image(qtbot, window):
    window.show()
    qtbot.waitUntil(lambda: not window.image.isNull())
    window.setClean()


@pytest.mark.gui
def test_MainWindow_open(create_window):
    window = create_window()
    window.show()
    assert not window.actions.save.isEnabled()
    assert not window.canvas.shapes
    assert window.close()


@pytest.mark.gui
def test_MainWindow_open_img(qtbot, create_window, sample_data):
    image_path = sample_data / "raw" / "2011_000003.jpg"
    window = create_window(filename=str(image_path))
    _show_and_wait_image(qtbot, window)
    assert window.filename == str(image_path)
    assert window.canvas.shapes == []


@pytest.mark.gui
def test_MainWindow_open_json(qtbot, create_window, sample_data):
    for image_path in (
        sample_data / "tutorial" / "apc2016_obj3.jpg",
        sample_data / "annotated" / "2011_000003.jpg",
    ):
        assert_labelfile_sanity(str(image_path.with_suffix(".json")))
        window = create_window(filename=str(image_path.with_suffix(".json")))
        _show_and_wait_image(qtbot, window)
        assert window.labelFile is not None
        assert window.canvas.shapes
        expected = json.loads(
            image_path.with_suffix(".json").read_text(encoding="utf-8")
        )
        assert Path(window.imagePath).resolve() == image_path.resolve()
        assert (window.image.width(), window.image.height()) == (
            expected["imageWidth"],
            expected["imageHeight"],
        )
        assert [
            [[p.x(), p.y()] for p in shape.points] for shape in window.canvas.shapes
        ] == [shape["points"] for shape in expected["shapes"]]
        window.setClean()
        window.close()


@pytest.mark.gui
def test_MainWindow_delete_all_shapes_is_single_undo_step(
    qtbot, create_window, sample_data
):
    image_path = sample_data / "tutorial" / "apc2016_obj3.jpg"
    window = create_window(filename=str(image_path))
    _show_and_wait_image(qtbot, window)

    shape_count = len(window.canvas.shapes)
    assert shape_count > 1
    window.canvas.selectShapes(window.canvas.shapes)
    backup_count = len(window.canvas.shapesBackups)

    window.deleteSelectedShape()

    assert window.canvas.shapes == []
    assert len(window.labelList) == 0
    assert len(window.canvas.shapesBackups) == backup_count + 1

    window.undoShapeEdit()

    assert len(window.canvas.shapes) == shape_count
    assert len(window.labelList) == shape_count
    window.setClean()


@pytest.mark.gui
def test_MainWindow_next_and_previous_images(
    qtbot, create_window, sample_data, monkeypatch
):
    directory = sample_data / "raw"
    window = create_window()
    window.importDirImages(str(directory), load=False)
    first_path, second_path = window.imageList[:2]
    window.loadFile(first_path)
    _show_and_wait_image(qtbot, window)
    window.openNextImg()
    assert window.filename == second_path
    assert not window.image.isNull()
    # 手动保存模式下，取消应保留当前图片，放弃修改后才允许后退。
    window.setDirty()
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.Cancel)
    window.openPrevImg()
    assert window.filename == second_path and window.dirty
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.Discard)
    window.openPrevImg()
    assert window.filename == first_path
    assert not window.image.isNull()
    assert not Path(second_path).with_suffix(".json").exists()


@pytest.mark.gui
def test_MainWindow_annotate_jpg(qtbot, create_window, sample_data):
    image_path = sample_data / "raw" / "2011_000003.jpg"
    output_path = image_path.with_suffix(".json")
    window = create_window(filename=str(image_path), output_file=str(output_path))
    _show_and_wait_image(qtbot, window)
    window.loadLabels(
        [
            dict(
                label="whole",
                group_id=None,
                points=[(100, 100), (100, 238), (400, 238), (400, 100)],
                shape_type="polygon",
                mask=None,
                flags={},
                other_data={},
            )
        ]
    )
    window.saveFile()
    assert_labelfile_sanity(str(output_path))
    saved = json.loads(output_path.read_text(encoding="utf-8"))
    (shape,) = saved["shapes"]
    assert (shape["label"], shape["shape_type"]) == ("whole", "polygon")
    assert shape["points"] == [[100, 100], [100, 238], [400, 238], [400, 100]]
