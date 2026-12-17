"""Taiwan Traditional Chinese (zh-Hant) Qt translation data."""

import struct

_QM_MAGIC = b"\x3c\xb8\x64\x18\xca\xef\x9c\x95\xcd\x21\x1c\xbf\x60\xa1\xbd\xdd"
_TAG_END = 1
_TAG_TRANSLATION = 3
_TAG_SOURCE_TEXT = 6
_TAG_CONTEXT = 7
_TAG_COMMENT = 8
_SECTION_HASHES = 0x42
_SECTION_MESSAGES = 0x69
_SECTION_LANGUAGE = 0xA7


def _elf_hash(data: bytes) -> int:
    value = 0
    for byte in data:
        value = (value << 4) + byte
        high = value & 0xF0000000
        if high:
            value ^= high >> 24
        value &= ~high
    if value == 0:
        value = 1
    return value & 0xFFFFFFFF


def build_qm_data(messages: dict, locale: str = "zh_Hant") -> bytes:
    """Build a Qt .qm binary payload from a {(context, source): translation} dict."""
    msg_buf = bytearray()
    hash_entries = []

    for (context, source), translation in messages.items():
        offset = len(msg_buf)
        src_bytes = source.encode("utf-8")
        ctx_bytes = context.encode("utf-8")
        trn_bytes = translation.encode("utf-16-be")

        msg_buf.append(_TAG_TRANSLATION)
        msg_buf.extend(struct.pack(">I", len(trn_bytes)))
        msg_buf.extend(trn_bytes)

        msg_buf.append(_TAG_COMMENT)
        msg_buf.extend(struct.pack(">I", 0))

        msg_buf.append(_TAG_SOURCE_TEXT)
        msg_buf.extend(struct.pack(">I", len(src_bytes)))
        msg_buf.extend(src_bytes)

        msg_buf.append(_TAG_CONTEXT)
        msg_buf.extend(struct.pack(">I", len(ctx_bytes)))
        msg_buf.extend(ctx_bytes)

        msg_buf.append(_TAG_END)

        hash_entries.append((_elf_hash(src_bytes), offset))

    hash_entries.sort()
    hash_buf = bytearray()
    for hash_val, offset in hash_entries:
        hash_buf.extend(struct.pack(">II", hash_val, offset))

    lang_bytes = locale.encode("utf-8")
    sections = (
        (_SECTION_LANGUAGE, lang_bytes),
        (_SECTION_HASHES, bytes(hash_buf)),
        (_SECTION_MESSAGES, bytes(msg_buf)),
    )

    out = bytearray(_QM_MAGIC)
    for tag, payload in sections:
        out.append(tag)
        out.extend(struct.pack(">I", len(payload)))
        out.extend(payload)
    return bytes(out)


QT_ZH_HANT_MESSAGES = {
    ("Canvas", "Image"): "影像",
    ("Canvas", "Click & drag to move point"): "點擊並拖曳以移動控制點",
    ("Canvas", "Click to create point"): "點擊以建立控制點",
    ("Canvas", "Click & drag to move shape '%s'"): "點擊並拖曳以移動形狀 '%s'",
    ("MainWindow", "Flags"): "文字標記",
    ("MainWindow", "Polygon Labels"): "多邊形標籤",
    ("MainWindow", "Select label to start annotating for it."): "選取標籤類別以開始進行標註。",
    ("MainWindow", "Label List"): "標籤清單（點擊標籤後設定標註名稱）",
    ("MainWindow", "Search Filename"): "搜尋檔案名稱",
    ("MainWindow", "File List"): "檔案清單",
    ("MainWindow", "&Quit"): "結束(&Q)",
    ("MainWindow", "Quit application"): "結束應用程式",
    ("MainWindow", "&Open\n"): "開啟(&O)",
    ("MainWindow", "Open image or label file"): "開啟影像或標籤檔案",
    ("MainWindow", "Open Dir"): "開啟資料夾",
    ("MainWindow", "&Next Image"): "下一張(&N)",
    ("MainWindow", "Open next (hold Ctl+Shift to copy labels)"): "開啟下一張（按住 Ctrl+Shift 複製標籤）",
    ("MainWindow", "&Prev Image"): "上一張(&P)",
    ("MainWindow", "Open prev (hold Ctl+Shift to copy labels)"): "開啟上一張（按住 Ctrl+Shift 複製標籤）",
    ("MainWindow", "&Save"): "儲存(&S)",
    ("MainWindow", "&Save\n"): "儲存(&S)",
    ("MainWindow", "Save labels to file"): "將標籤儲存至檔案",
    ("MainWindow", "&Save As"): "另存新檔(&S)",
    ("MainWindow", "Save labels to a different file"): "將標籤另存為其他檔案",
    ("MainWindow", "&Delete File"): "刪除(&D)",
    ("MainWindow", "Delete current label file"): "刪除目前標籤檔案",
    ("MainWindow", "&Change Output Dir"): "變更輸出資料夾(&C)",
    ("MainWindow", "Change where annotations are loaded/saved"): "變更載入與儲存標註的路徑",
    ("MainWindow", "Save &Automatically"): "自動儲存(&A)",
    ("MainWindow", "Save automatically"): "自動儲存",
    ("MainWindow", "Save With Image Data"): "同時儲存影像資料",
    ("MainWindow", "Save image data in label file"): "將影像資料儲存在標籤檔案中",
    ("MainWindow", "&Close"): "關閉(&C)",
    ("MainWindow", "Close current file"): "關閉目前檔案",
    ("MainWindow", "Keep Previous Annotation"): "保留上一次的標註",
    ("MainWindow", 'Toggle "keep previous annotation" mode'): "切換「保留上一次的標註」模式",
    ("MainWindow", 'Toggle "keep pevious annotation" mode'): "切換「保留上一次的標註」模式",
    ("MainWindow", "Create Polygons"): "建立多邊形",
    ("MainWindow", "Start drawing polygons"): "開始繪製多邊形",
    ("MainWindow", "Create Rectangle"): "建立矩形",
    ("MainWindow", "Start drawing rectangles"): "開始繪製矩形",
    ("MainWindow", "Create Circle"): "建立圓形",
    ("MainWindow", "Start drawing circles"): "開始繪製圓形",
    ("MainWindow", "Create Line"): "建立直線",
    ("MainWindow", "Start drawing lines"): "開始繪製直線",
    ("MainWindow", "Create Point"): "建立控制點",
    ("MainWindow", "Start drawing points"): "開始繪製控制點",
    ("MainWindow", "Create LineStrip"): "建立折線",
    ("MainWindow", "Start drawing linestrip. Ctrl+LeftClick ends creation."): "開始繪製折線。按 Ctrl+左鍵結束繪製。",
    ("MainWindow", "Create AI-Polygon"): "建立 AI 多邊形",
    ("MainWindow", "Start drawing ai_polygon. Ctrl+LeftClick ends creation."): "開始繪製 AI 多邊形。按 Ctrl+左鍵結束繪製。",
    ("MainWindow", "Create AI-Mask"): "建立 AI 遮罩",
    ("MainWindow", "Start drawing ai_mask. Ctrl+LeftClick ends creation."): "開始繪製 AI 遮罩。按 Ctrl+左鍵結束繪製。",
    ("MainWindow", "Edit Polygons"): "編輯多邊形",
    ("MainWindow", "Move and edit the selected polygons"): "移動並編輯選取的多邊形",
    ("MainWindow", "Delete Polygons"): "刪除多邊形",
    ("MainWindow", "Delete the selected polygons"): "刪除選取的多邊形",
    ("MainWindow", "Duplicate Polygons"): "建立多邊形副本",
    ("MainWindow", "Create a duplicate of the selected polygons"): "為選取的多邊形建立副本",
    ("MainWindow", "Copy Images"): "複製圖片",
    ("MainWindow", "Copy selected polygons to clipboard"): "將選取的多邊形複製到剪貼簿",
    ("MainWindow", "Paste Polygons"): "貼上多邊形",
    ("MainWindow", "Paste copied polygons"): "貼上已複製的多邊形",
    ("MainWindow", "Undo last point"): "復原最後一個控制點",
    ("MainWindow", "Undo last drawn point"): "復原最後一次繪製的控制點",
    ("MainWindow", "Remove Selected Point"): "移除選取的控制點",
    ("MainWindow", "Remove selected point from polygon"): "從多邊形中移除選取的控制點",
    ("MainWindow", "Undo"): "復原",
    ("MainWindow", "Undo last add and edit of shape"): "復原最近一次的新增與編輯",
    ("MainWindow", "&Hide\nPolygons"): "隱藏多邊形(&H)",
    ("MainWindow", "Hide all polygons"): "隱藏所有多邊形",
    ("MainWindow", "&Show\nPolygons"): "顯示多邊形(&S)",
    ("MainWindow", "Show all polygons"): "顯示所有多邊形",
    ("MainWindow", "&Toggle\nPolygons"): "切換顯示多邊形(&T)",
    ("MainWindow", "Toggle all polygons"): "切換顯示所有多邊形",
    ("MainWindow", "&Tutorial"): "教學(&T)",
    ("MainWindow", "Show tutorial page"): "顯示教學網頁",
    ("MainWindow", "Zoom"): "縮放",
    ("MainWindow", "Zoom in or out of the image. Also accessible with {} and {} from the canvas."): "放大或縮小影像。亦可於畫布使用 {} 與 {} 操作。",
    ("MainWindow", "Ctrl+Wheel"): "Ctrl+滾輪",
    ("MainWindow", "Zoom &In"): "放大(&I)",
    ("MainWindow", "Increase zoom level"): "增加縮放比例",
    ("MainWindow", "&Zoom Out"): "縮小(&Z)",
    ("MainWindow", "Decrease zoom level"): "減少縮放比例",
    ("MainWindow", "&Original size"): "原始大小(&O)",
    ("MainWindow", "Zoom to original size"): "縮放至原始大小",
    ("MainWindow", "&Keep Previous Scale"): "維持上次縮放比例(&K)",
    ("MainWindow", "Keep previous zoom scale"): "維持上一次的縮放比例",
    ("MainWindow", "&Fit Window"): "符合視窗大小(&F)",
    ("MainWindow", "Zoom follows window size"): "依視窗大小縮放",
    ("MainWindow", "Fit &Width"): "符合視窗寬度(&W)",
    ("MainWindow", "Zoom follows window width"): "依視窗寬度縮放",
    ("MainWindow", "&Brightness Contrast"): "亮度與對比(&B)",
    ("MainWindow", "Adjust brightness and contrast"): "調整亮度與對比",
    ("MainWindow", "&Edit Label"): "編輯標籤(&E)",
    ("MainWindow", "Modify the label of the selected polygon"): "修改選取多邊形的標籤",
    ("MainWindow", "Fill Drawing Polygon"): "填滿繪製中的多邊形",
    ("MainWindow", "Fill polygon while drawing"): "繪製時填滿多邊形",
    ("MainWindow", "&File"): "檔案(&F)",
    ("MainWindow", "&Edit"): "編輯(&E)",
    ("MainWindow", "&View"): "檢視(&V)",
    ("MainWindow", "&Help"): "說明(&H)",
    ("MainWindow", "Open &Recent"): "最近開啟(&R)",
    ("MainWindow", "AI Model"): "AI 模型",
    ("MainWindow", "AI Mask Model"): "AI 遮罩模型",
    ("MainWindow", "%s started."): "%s 已啟動",
    ("MainWindow", "Invalid label"): "無效的標籤",
    ("MainWindow", "Invalid label '{}' with validation type '{}'"): "無效的標籤 '{}'，驗證類型 '{}'",
    ("MainWindow", "Error saving label data"): "儲存標籤資料時發生錯誤",
    ("MainWindow", "<b>%s</b>"): "<b>%s</b>",
    ("MainWindow", "Error opening file"): "開啟檔案時發生錯誤",
    ("MainWindow", "No such file: <b>%s</b>"): "檔案不存在：<b>%s</b>",
    ("MainWindow", "Loading %s..."): "正在載入 %s...",
    ("MainWindow", "<p><b>%s</b></p><p>Make sure <i>%s</i> is a valid label file."): "<p><b>%s</b></p><p>請確認 <i>%s</i> 為有效的標籤檔案。",
    ("MainWindow", "Error reading %s"): "讀取檔案時發生錯誤：%s",
    ("MainWindow", "<p>Make sure <i>{0}</i> is a valid image file.<br/>Supported image formats: {1}</p>"): "<p>請確認 <i>{0}</i> 為有效的影像檔案。<br/>支援的影像格式：{1}</p>",
    ("MainWindow", "Loaded %s"): "已載入 %s",
    ("MainWindow", "Image & Label files (%s)"): "影像與標籤檔案 (%s)",
    ("MainWindow", "%s - Choose Image or Label file"): "%s - 選擇影像或標籤檔案",
    ("MainWindow", "%s - Save/Load Annotations in Directory"): "%s - 儲存與載入標註的資料夾",
    ("MainWindow", "%s . Annotations will be saved/loaded in %s"): "%s。標註將載入並儲存於 %s",
    ("MainWindow", "%s - Choose File"): "%s - 選擇檔案",
    ("MainWindow", "Label files (*%s)"): "標籤檔案 (*%s)",
    ("MainWindow", "Choose File"): "選擇檔案",
    ("MainWindow", "You are about to permanently delete this label file, proceed anyway?"): "即將永久刪除此標籤檔案，確定要繼續嗎？",
    ("MainWindow", "Attention"): "注意",
    ("MainWindow", 'Save annotations to "{}" before closing?'): '關閉前是否將標註儲存至「{}」？',
    ("MainWindow", "Save annotations?"): "是否儲存標註？",
    ("MainWindow", "You are about to permanently delete {} polygons, proceed anyway?"): "即將永久刪除 {} 個多邊形，確定要繼續嗎？",
    ("MainWindow", "%s - Open Directory"): "%s - 開啟資料夾",
    ("BrightnessContrastDialog", "Brightness:"): "亮度：",
    ("BrightnessContrastDialog", "Contrast:"): "對比：",
    ("BrightnessContrastDialog", "Reset"): "重設",
    ("SettingDock", "AI Mask Model"): "AI 遮罩模型",
    ("_TextPromptWidget", "AI Prompt"): "AI 提示",
    ("_TextPromptWidget", "e.g., dog,cat,bird"): "例如：狗、貓、鳥",
    ("_ScoreThresholdWidget", "Score Threshold"): "分數閾值",
    ("_IouThresholdWidget", "IoU Threshold"): "IoU 閾值",
}

translate_data = build_qm_data(QT_ZH_HANT_MESSAGES, locale="zh_Hant")
