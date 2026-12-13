import json
import sys

import numpy as np
from PIL import Image

from labelme.ai import get_shapes_from_annotations
from labelme.cli import export_json
from labelme.utils import shape as shape_module


def test_shapes_to_label_groups_by_class_and_group_id():
    shapes = [
        dict(
            label=label,
            group_id=group,
            shape_type="rectangle",
            points=[[x, 0], [x + 1, 1]],
        )
        for x, (label, group) in enumerate(
            [("a", 0), ("a", 0), ("b", 0), ("b", None), ("b", None)]
        )
    ]
    cls, instances = shape_module.shapes_to_label((3, 7), shapes, {"a": 3, "b": 5})
    # 后画的框覆盖重叠区域。相同类别和组号的框合并，未分组的框各自独立。
    assert cls.shape == instances.shape == (3, 7)
    np.testing.assert_array_equal(cls[0], [3, 3, 5, 5, 5, 5, 0])
    np.testing.assert_array_equal(instances[0], [1, 1, 2, 3, 4, 4, 0])
    assert not cls[2].any() and not instances[2].any()


def test_polygon_mask_clips_to_image_and_keeps_exclusive_box_end():
    points = [[-1, 1], [2, 1], [2, 3], [-1, 3]]
    mask = shape_module.shape_to_mask((4, 5), points)
    expected = np.zeros((4, 5), dtype=bool)
    expected[1:, :3] = True
    np.testing.assert_array_equal(mask, expected)
    boxes = shape_module.masks_to_bboxes(mask[None])
    np.testing.assert_array_equal(boxes, [[1, 0, 4, 3]])


def test_export_ai_shapes_preserves_class_order_and_pixels(tmp_path, monkeypatch):
    shapes = get_shapes_from_annotations(
        np.array([[10, 15, 30, 40], [20, 25, 50, 60]]),
        np.array([0.75, 0.5]),
        np.array([1, 0]),
        ["chip", "wire"],
    )
    assert json.loads(shapes[0]["description"]) == {"score": 0.75, "text": "wire"}
    image = tmp_path / "sample.png"
    Image.new("RGB", (256, 128), (20, 30, 40)).save(image)
    annotation = image.with_suffix(".json")
    annotation.write_text(
        json.dumps({"imagePath": image.name, "shapes": shapes}), encoding="utf-8"
    )
    out = tmp_path / "result"
    monkeypatch.setattr(
        sys, "argv", ["labelme_export_json", str(annotation), "-o", str(out)]
    )
    export_json.main()
    names = (out / "label_names.txt").read_text(encoding="utf-8").splitlines()
    assert names == ["_background_", "chip", "wire"]
    expected = np.zeros((128, 256), dtype=np.uint8)
    expected[15:41, 10:31] = 2
    expected[25:61, 20:51] = 1
    with Image.open(out / "label.png") as label:
        np.testing.assert_array_equal(np.asarray(label), expected)
