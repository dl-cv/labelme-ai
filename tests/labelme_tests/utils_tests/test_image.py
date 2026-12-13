import io
import json
from pathlib import Path

import numpy as np
import PIL.Image
import pytest

from labelme.utils import image as image_module

SAMPLE = Path(__file__).resolve().parents[3] / "examples/tutorial/apc2016_obj3.jpg"


def test_img_b64_to_arr():
    data = json.loads(SAMPLE.with_suffix(".json").read_text(encoding="utf-8"))
    img = image_module.img_b64_to_arr(data["imageData"])
    assert img.dtype == np.uint8
    with PIL.Image.open(SAMPLE) as original:
        np.testing.assert_array_equal(img, np.asarray(original))


@pytest.mark.parametrize("shape", [(3, 5), (3, 5, 3), (3, 5, 4)])
def test_img_arr_to_b64(shape):
    img_arr = np.arange(np.prod(shape), dtype=np.uint8).reshape(shape)
    img_b64 = image_module.img_arr_to_b64(img_arr)
    img_arr2 = image_module.img_b64_to_arr(img_b64)
    np.testing.assert_array_equal(img_arr, img_arr2)


def test_img_data_to_png_data():
    png_data = image_module.img_data_to_png_data(SAMPLE.read_bytes())
    with PIL.Image.open(io.BytesIO(png_data)) as png, PIL.Image.open(SAMPLE) as jpg:
        assert png.format == "PNG"
        np.testing.assert_array_equal(np.asarray(png), np.asarray(jpg))
