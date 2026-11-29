"""标注模块可独立导入，实际处理掩码时才需要图像运算库。"""

import importlib
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import Mock

import numpy as np
import pytest


@pytest.mark.parametrize('entries', [
    ('labelme.shape', 'labelme.dlcv.shape', 'labelme.ai', 'labelme.dlcv.ai', 'labelme.dlcv.canvas'),
    ('labelme.__main__', 'labelme.dlcv.app'),
])
def test_annotation_module_imports_in_clean_process(tmp_path, entries):
    code = """
import importlib, sys
try:
    for entry in sys.argv[1:]:
        importlib.import_module(entry)
        loaded = [name for name in sys.modules if name.partition('.')[0] in {'cv2', 'shapely', 'skimage'}]
        assert not loaded, (entry, loaded)
        assert not {'PIL.ImageOps', 'PIL.ImageDraw', 'PIL.ImageEnhance'}.intersection(sys.modules), entry
finally:
    sys.excepthook = sys.__excepthook__
"""
    result = subprocess.run(
        [sys.executable, '-B', '-c', code, *entries], cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, 'APPDATA': str(tmp_path), 'LABELME_LOG_DIR': str(tmp_path)},
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize('module', ['efficient_sam', 'segment_anything_model'])
def test_mask_postprocessing(module):
    from labelme.ai._utils import compute_polygon_from_mask

    expected = np.zeros((12, 12), dtype=bool)
    expected[2:8, 3:9] = True
    scores = expected.astype(np.float32)
    scores[10, 10] = 1
    efficient = module == 'efficient_sam'
    decoder = Mock()
    output = scores[None, None, None] if efficient else scores[None, None]
    decoder.run.return_value = (output, None, None)
    model = importlib.import_module('labelme.ai.' + module)
    mask = model._compute_mask_from_points(
        decoder_session=decoder, image=np.zeros((12, 12, 3), dtype=np.uint8),
        image_embedding=None, points=[[4, 4]], point_labels=[1],
        **({} if efficient else {'image_size': 12}),
    )
    np.testing.assert_array_equal(mask, expected)
    polygon = compute_polygon_from_mask(mask)
    np.testing.assert_array_equal(polygon.min(axis=0), [3, 2])
    np.testing.assert_array_equal(polygon.max(axis=0), [9, 8])
