import json
import math
import os
import zlib

from qtpy import QtCore
from qtpy import QtWidgets

from labelme.logger import logger

SHAPE_MIME_TYPE = "application/x-dlcv-labelme-shapes"
_ZLIB_MAGIC = b"DLCVZ1\x00"
MAX_CLIPBOARD_PAYLOAD_BYTES = 8 * 1024 * 1024
MAX_CLIPBOARD_JSON_BYTES = 32 * 1024 * 1024


def copy_files_to_clipboard(file_paths):
    """
    将多个文件复制到剪贴板
    
    Args:
        file_paths (list): 文件路径列表
    """
    import ctypes
    from ctypes import wintypes

    if not file_paths:
        raise ValueError("文件路径列表不能为空")

    # 确保所有路径都存在且格式正确
    formatted_paths = []
    for path in file_paths:
        abs_path = os.path.abspath(path).replace("/", "\\")
        if not os.path.exists(abs_path):
            raise FileNotFoundError(f"文件不存在: {abs_path}")
        formatted_paths.append(abs_path)

    CF_HDROP = 15
    GMEM_MOVEABLE = 0x0002
    GMEM_ZEROINIT = 0x0040
    GHND = GMEM_MOVEABLE | GMEM_ZEROINIT

    class DROPFILES(ctypes.Structure):
        _pack_ = 1
        _fields_ = [
            ("pFiles", wintypes.DWORD),
            ("pt", wintypes.POINT),
            ("fNC", wintypes.BOOL),
            ("fWide", wintypes.BOOL),
        ]

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    user32 = ctypes.WinDLL("user32", use_last_error=True)

    kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
    kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
    kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
    user32.OpenClipboard.argtypes = [wintypes.HWND]
    user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]

    dropfiles = DROPFILES()
    dropfiles.pFiles = ctypes.sizeof(DROPFILES)
    dropfiles.pt.x = 0
    dropfiles.pt.y = 0
    dropfiles.fNC = False
    dropfiles.fWide = True

    # 将所有路径合并成一个字节串，每个路径用null分隔
    paths_bytes = b""
    for path in formatted_paths:
        paths_bytes += path.encode("utf-16le") + b"\x00\x00"
    # 添加最后的双null终止符
    paths_bytes += b"\x00\x00"

    total_size = ctypes.sizeof(DROPFILES) + len(paths_bytes)
    h_global = kernel32.GlobalAlloc(GHND, total_size)
    if not h_global:
        raise MemoryError("全局内存分配失败")

    ptr = kernel32.GlobalLock(h_global)
    if not ptr:
        kernel32.GlobalFree(h_global)
        raise RuntimeError("无法锁定内存")

    try:
        ctypes.memmove(ptr, ctypes.byref(dropfiles), ctypes.sizeof(DROPFILES))
        ctypes.memmove(ptr + ctypes.sizeof(DROPFILES), paths_bytes, len(paths_bytes))
    finally:
        kernel32.GlobalUnlock(h_global)

    if not user32.OpenClipboard(None):
        raise RuntimeError("无法打开剪贴板")
    try:
        user32.EmptyClipboard()
        user32.SetClipboardData(CF_HDROP, h_global)
    finally:
        user32.CloseClipboard()

def copy_file_to_clipboard(file_path):
    """
    将单个文件复制到剪贴板（向后兼容）
    
    Args:
        file_path (str): 文件路径
    """
    copy_files_to_clipboard([file_path])


all_temp_files = []


def copy_bytes_to_clipboard(file_bytes, file_name):
    """
    将文件字节数据复制到剪贴板

    Args:
        file_bytes (bytes): 文件的字节数据
        file_name (str): 文件名（包含扩展名）
    """
    import os
    import tempfile

    # 创建临时文件，使用指定的文件名
    temp_dir = tempfile.gettempdir()
    temp_path = os.path.join(temp_dir, file_name)
    
    # 写入文件内容
    with open(temp_path, 'wb') as temp_file:
        temp_file.write(file_bytes)

    try:
        # 使用现有的copy_file_to_clipboard函数复制临时文件
        copy_file_to_clipboard(temp_path)
    finally:
        all_temp_files.append(temp_path)


def clear_temps():
    """
    清理所有临时文件
    """
    import os

    for temp_file in all_temp_files:
        try:
            if os.path.exists(temp_file):
                os.unlink(temp_file)
        except Exception as e:
            print(f"删除临时文件 {temp_file} 失败: {e}")

    all_temp_files.clear()


def _get_clipboard():
    app = QtWidgets.QApplication.instance()
    if app is None:
        return None
    return app.clipboard()


def _encode_shapes_payload(shapes_data, source_image_path=None):
    shapes_data_with_source = []
    for shape_data in shapes_data:
        shape_with_source = shape_data.copy()
        shape_with_source["source_image_path"] = source_image_path
        shapes_data_with_source.append(shape_with_source)
    raw = json.dumps(
        shapes_data_with_source,
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")
    return _ZLIB_MAGIC + zlib.compress(raw)


def _is_valid_number(value):
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def _is_valid_shape_item(item):
    if not isinstance(item, dict):
        return False
    points = item.get("points")
    if points is not None:
        if not isinstance(points, list):
            return False
        for point in points:
            if (
                not isinstance(point, (list, tuple))
                or len(point) < 2
                or not _is_valid_number(point[0])
                or not _is_valid_number(point[1])
            ):
                return False
    mask = item.get("mask")
    if mask is not None:
        if not isinstance(mask, list) or not mask:
            return False
        row_len = None
        for row in mask:
            if not isinstance(row, list) or not row:
                return False
            if row_len is None:
                row_len = len(row)
            elif len(row) != row_len:
                return False
            if not all(isinstance(v, (bool, int, float)) for v in row):
                return False
    return True


def _decode_shapes_payload(payload_bytes):
    if not payload_bytes or len(payload_bytes) > MAX_CLIPBOARD_PAYLOAD_BYTES:
        return None
    if payload_bytes.startswith(_ZLIB_MAGIC):
        decompressor = zlib.decompressobj()
        raw = decompressor.decompress(
            payload_bytes[len(_ZLIB_MAGIC):],
            max_length=MAX_CLIPBOARD_JSON_BYTES,
        )
        if decompressor.unconsumed_tail or not decompressor.eof:
            return None
    else:
        if len(payload_bytes) > MAX_CLIPBOARD_JSON_BYTES:
            return None
        raw = payload_bytes
    shapes_data = json.loads(raw.decode("utf-8"))
    if not isinstance(shapes_data, list):
        return None
    if not all(_is_valid_shape_item(item) for item in shapes_data):
        return None
    return shapes_data


def copy_shapes_to_clipboard(shapes_data, source_image_path=None):
    """
    将形状数据写入系统剪贴板（通过 QMimeData 自定义 MIME 类型，不写临时文件）。

    Args:
        shapes_data (list): 形状数据列表，每个形状是一个字典
        source_image_path (str): 源图像路径，用于判断是否在同一张图片上粘贴
    """
    clipboard = _get_clipboard()
    if clipboard is None:
        raise RuntimeError("无法获取系统剪贴板: QApplication 未初始化")
    payload = _encode_shapes_payload(shapes_data, source_image_path)
    mime_data = QtCore.QMimeData()
    mime_data.setData(SHAPE_MIME_TYPE, QtCore.QByteArray(payload))
    clipboard.setMimeData(mime_data)


def clear_copied_shapes():
    """仅当系统剪贴板当前持有形状数据时清除，避免误清 CF_HDROP 等其他剪贴板内容。"""
    clipboard = _get_clipboard()
    if clipboard is None:
        return
    mime_data = clipboard.mimeData()
    if mime_data is not None and mime_data.hasFormat(SHAPE_MIME_TYPE):
        clipboard.clear()


def paste_shapes_from_clipboard():
    """
    从系统剪贴板读取形状数据。

    Returns:
        list: 形状数据列表，如果失败返回 None
    """
    try:
        clipboard = _get_clipboard()
        if clipboard is None:
            return None
        mime_data = clipboard.mimeData()
        if mime_data is None or not mime_data.hasFormat(SHAPE_MIME_TYPE):
            return None
        payload_bytes = bytes(mime_data.data(SHAPE_MIME_TYPE))
        return _decode_shapes_payload(payload_bytes)
    except Exception as e:
        logger.info(f"=== DEBUG: 从剪贴板读取形状数据失败: {e} ===")
        return None


if __name__ == "__main__":
    # 测试单文件复制
    # file_path = r"C:\dlcv\datasets\dogs_vs_cats\狗\dog.0.jpg"
    # copy_file_to_clipboard(file_path)

    # 测试多文件复制
    file_paths = [
        r"C:\dlcv\datasets\dogs_vs_cats\狗\dog.0.jpg",
        r"C:\dlcv\datasets\dogs_vs_cats\狗\dog.1.jpg",
        r"C:\dlcv\datasets\dogs_vs_cats\狗\dog.2.jpg"
    ]
    copy_files_to_clipboard(file_paths)

    # 测试文件字节复制
    # with open(file_path, "rb") as f:
    #     file_bytes = f.read()
    # copy_bytes_to_clipboard(file_bytes, "test.jpg")
