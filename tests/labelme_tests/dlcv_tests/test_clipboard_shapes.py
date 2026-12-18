import json
import tempfile
import zlib

import pytest
from qtpy import QtCore
from qtpy import QtWidgets

from labelme.dlcv.widget import clipboard as clipboard_mod


@pytest.fixture(autouse=True)
def _clear_clipboard_after_test(qapp):
    yield
    qapp.clipboard().clear()


def test_copy_paste_shapes_mime_roundtrip(qapp, tmp_path, monkeypatch):
    monkeypatch.setenv("TEMP", str(tmp_path))
    monkeypatch.setenv("TMP", str(tmp_path))
    monkeypatch.setattr(tempfile, "gettempdir", lambda: str(tmp_path))

    shapes = [
        {
            "label": "dog",
            "points": [[1.0, 2.0], [3.0, 4.0], [5.0, 6.0]],
            "shape_type": "polygon",
            "group_id": None,
            "description": "",
            "flags": {},
            "mask": None,
        }
    ]
    clipboard_mod.copy_shapes_to_clipboard(shapes, source_image_path="/img/a.png")

    mime_data = qapp.clipboard().mimeData()
    assert mime_data is not None
    assert mime_data.hasFormat(clipboard_mod.SHAPE_MIME_TYPE)
    raw_bytes = bytes(mime_data.data(clipboard_mod.SHAPE_MIME_TYPE))
    assert raw_bytes.startswith(clipboard_mod._ZLIB_MAGIC)

    loaded = clipboard_mod.paste_shapes_from_clipboard()
    assert loaded is not None
    assert loaded[0]["source_image_path"] == "/img/a.png"
    assert loaded[0]["label"] == "dog"
    assert loaded[0]["points"] == [[1.0, 2.0], [3.0, 4.0], [5.0, 6.0]]
    assert list(tmp_path.iterdir()) == []


def test_copy_paste_large_polygon_and_mask_compressed(qapp):
    points = [[float(i), float(i * 2)] for i in range(1000)]
    mask = [[1 if (r + c) % 2 == 0 else 0 for c in range(40)] for r in range(40)]
    shapes = [
        {
            "label": "large",
            "points": points,
            "shape_type": "polygon",
            "group_id": 1,
            "description": "large shape",
            "flags": {"ok": True},
            "mask": mask,
        }
    ]
    clipboard_mod.copy_shapes_to_clipboard(shapes, source_image_path="/img/big.png")

    payload = bytes(
        qapp.clipboard().mimeData().data(clipboard_mod.SHAPE_MIME_TYPE)
    )
    uncompressed_size = len(json.dumps(shapes, ensure_ascii=False).encode("utf-8"))
    assert len(payload) < uncompressed_size

    loaded = clipboard_mod.paste_shapes_from_clipboard()
    assert loaded is not None
    assert loaded[0]["points"] == points
    assert loaded[0]["mask"] == mask
    assert loaded[0]["source_image_path"] == "/img/big.png"


def test_clear_copied_shapes_only_clears_shape_mime(qapp):
    clipboard_mod.copy_shapes_to_clipboard([{"label": "dog"}], "/img/a.png")
    clipboard_mod.clear_copied_shapes()
    assert clipboard_mod.paste_shapes_from_clipboard() is None
    clipboard_mod.clear_copied_shapes()

    text_mime = QtCore.QMimeData()
    text_mime.setText("keep-me")
    qapp.clipboard().setMimeData(text_mime)
    clipboard_mod.clear_copied_shapes()
    assert qapp.clipboard().text() == "keep-me"


def test_image_copy_invalidates_shapes_and_clear_preserves_urls(qapp, tmp_path):
    img = tmp_path / "sample.png"
    img.write_bytes(b"png-bytes")

    clipboard_mod.copy_shapes_to_clipboard([{"label": "dog"}], str(img))
    assert clipboard_mod.paste_shapes_from_clipboard() is not None

    if qapp.platformName() == "windows":
        clipboard_mod.copy_file_to_clipboard(str(img))
        clipboard_mod.clear_copied_shapes()
        assert clipboard_mod.paste_shapes_from_clipboard() is None
        mime_data = qapp.clipboard().mimeData()
        assert mime_data is not None and mime_data.hasUrls()
    else:
        url_mime = QtCore.QMimeData()
        url_mime.setUrls([QtCore.QUrl.fromLocalFile(str(img))])
        qapp.clipboard().setMimeData(url_mime)
        clipboard_mod.clear_copied_shapes()
        assert clipboard_mod.paste_shapes_from_clipboard() is None
        assert qapp.clipboard().mimeData().hasUrls()


def test_paste_missing_or_foreign_mime_returns_none(qapp):
    qapp.clipboard().clear()
    assert clipboard_mod.paste_shapes_from_clipboard() is None

    other_mime = QtCore.QMimeData()
    other_mime.setText("plain-text")
    qapp.clipboard().setMimeData(other_mime)
    assert clipboard_mod.paste_shapes_from_clipboard() is None


@pytest.mark.parametrize(
    "bad_payload",
    [
        b"{not-json",
        clipboard_mod._ZLIB_MAGIC + b"corrupt-zlib-stream",
        clipboard_mod._ZLIB_MAGIC + zlib.compress(b'[{"label":"a"}]')[:-2],
        b'{"not": "a-list"}',
        b"[null]",
        b'[{"label":"a","points":"bad"}]',
        b'[{"label":"a","points":[["x",1]]}]',
        b'[{"label":"a","points":[[true,1]]}]',
        b'[{"label":"a","mask":[1,2]}]',
        b'[{"label":"a","mask":[[1],[1,2]]}]',
        b'[{"label":"a","mask":[["bad"]]}]',
        b"",
    ],
)
def test_paste_invalid_mime_payload_returns_none(qapp, bad_payload):
    mime = QtCore.QMimeData()
    mime.setData(clipboard_mod.SHAPE_MIME_TYPE, QtCore.QByteArray(bad_payload))
    qapp.clipboard().setMimeData(mime)
    assert clipboard_mod.paste_shapes_from_clipboard() is None


def test_paste_rejects_oversized_compressed_or_decompressed_payload(qapp, monkeypatch):
    monkeypatch.setattr(clipboard_mod, "MAX_CLIPBOARD_JSON_BYTES", 64)
    big_shapes = [{"label": "a" * 200, "points": [[1.0, 2.0]]}]
    clipboard_mod.copy_shapes_to_clipboard(big_shapes, "/img/a.png")
    assert clipboard_mod.paste_shapes_from_clipboard() is None

    monkeypatch.setattr(clipboard_mod, "MAX_CLIPBOARD_JSON_BYTES", 1024 * 1024)
    monkeypatch.setattr(clipboard_mod, "MAX_CLIPBOARD_PAYLOAD_BYTES", 16)
    assert clipboard_mod.paste_shapes_from_clipboard() is None


def test_paste_uncompressed_json_mime_payload(qapp):
    mime = QtCore.QMimeData()
    mime.setData(
        clipboard_mod.SHAPE_MIME_TYPE,
        QtCore.QByteArray(b'[{"label":"x","source_image_path":"/p.png"}]'),
    )
    qapp.clipboard().setMimeData(mime)
    loaded = clipboard_mod.paste_shapes_from_clipboard()
    assert loaded == [{"label": "x", "source_image_path": "/p.png"}]


def test_no_qapplication_handling(monkeypatch):
    monkeypatch.setattr(QtWidgets.QApplication, "instance", staticmethod(lambda: None))
    assert clipboard_mod.paste_shapes_from_clipboard() is None
    clipboard_mod.clear_copied_shapes()
    with pytest.raises(RuntimeError):
        clipboard_mod.copy_shapes_to_clipboard([{"label": "x"}], "/img.png")
