from qtpy import QtCore

from labelme.dlcv import dlcv_translator
from labelme.dlcv.store import STORE


def test_language_file_uses_rfc_5646_tags(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    language_file = tmp_path / "dlcv" / "language.txt"

    assert dlcv_translator._read_language() == "zh-Hans"
    assert language_file.read_text(encoding="utf-8") == "zh-Hans"

    assert dlcv_translator._write_language("en") == "en"
    assert dlcv_translator._read_language() == "en"
    assert language_file.read_text(encoding="utf-8") == "en"

    language_file.write_text("ZH-hans", encoding="utf-8")
    assert dlcv_translator._read_language() == "zh-Hans"
    assert language_file.read_text(encoding="utf-8") == "zh-Hans"

    language_file.write_text("zh", encoding="utf-8")
    assert dlcv_translator._read_language() == "zh-Hans"
    assert language_file.read_text(encoding="utf-8") == "zh-Hans"

    language_file.write_text("zh_CN", encoding="utf-8")
    assert dlcv_translator._read_language() == "zh-Hans"
    assert language_file.read_text(encoding="utf-8") == "zh-Hans"

    language_file.write_text("en_US", encoding="utf-8")
    assert dlcv_translator._read_language() == "en"
    assert language_file.read_text(encoding="utf-8") == "en"

    language_file.write_text("zh-TW", encoding="utf-8")
    assert dlcv_translator._read_language() == "zh-Hant"
    assert language_file.read_text(encoding="utf-8") == "zh-Hant"

    language_file.write_text("ja", encoding="utf-8")
    assert dlcv_translator._read_language() == "ja"
    assert language_file.read_text(encoding="utf-8") == "ja"


def test_translator_supports_zh_hant_and_preserves_unlisted_ja(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    monkeypatch.setattr(STORE, "q_translator", None)
    language_file = tmp_path / "dlcv" / "language.txt"
    language_file.parent.mkdir(parents=True, exist_ok=True)
    language_file.write_text("zh-TW", encoding="utf-8")

    translator = dlcv_translator.DlcvTranslator()
    assert translator("使用文档") == "使用文件"
    assert translator.get_lang() == "zh-Hant"
    assert language_file.read_text(encoding="utf-8") == "zh-Hant"

    assert translator("刷新文件夹") == "重新整理資料夾"
    assert translator("加载标签文件") == "載入標籤檔案"
    assert translator("setting dock") == "設定面板"
    assert translator("AI Mask Model") == "AI 遮罩模型"

    translator.save_lang("zh-HK")
    assert language_file.read_text(encoding="utf-8") == "zh-Hant"

    language_file.write_text("ja", encoding="utf-8")
    ja_fallback_translator = dlcv_translator.DlcvTranslator()
    assert ja_fallback_translator("使用文档") == "使用文档"
    assert ja_fallback_translator.get_lang() == "zh-Hans"
    assert language_file.read_text(encoding="utf-8") == "ja"


def test_zh_hant_tr_map_covers_all_keys_with_placeholders():
    import re

    ph_re = re.compile(r"\{[a-zA-Z0-9_]*\}")
    zh_hant = dlcv_translator.tr_map["zh-Hant"]
    for source_lang in ("en", "zh-Hans"):
        missing = set(dlcv_translator.tr_map[source_lang]) - set(zh_hant)
        assert not missing, f"Missing zh-Hant keys from {source_lang}: {sorted(missing)}"

    for key, value in zh_hant.items():
        assert isinstance(value, str) and value
        if ph_re.findall(key):
            assert ph_re.findall(key) == ph_re.findall(value)


def test_zh_hant_qt_translator_lookup(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    q_translator = QtCore.QTranslator()
    monkeypatch.setattr(STORE, "q_translator", q_translator)

    language_file = tmp_path / "dlcv" / "language.txt"
    language_file.parent.mkdir(parents=True, exist_ok=True)
    language_file.write_text("zh-Hant", encoding="utf-8")

    translator = dlcv_translator.DlcvTranslator()
    assert translator("系统设置") == "系統設定"
    assert not q_translator.isEmpty()
    assert q_translator.translate("MainWindow", "Open Dir") == "開啟資料夾"
    assert q_translator.translate("MainWindow", "&Save") == "儲存(&S)"
    assert q_translator.translate("MainWindow", "&File") == "檔案(&F)"
    assert q_translator.translate("MainWindow", "&View") == "檢視(&V)"
    assert q_translator.translate("Canvas", "Click & drag to move point") == "點擊並拖曳以移動控制點"
    assert q_translator.translate("BrightnessContrastDialog", "Reset") == "重設"
    assert q_translator.translate("SettingDock", "AI Mask Model") == "AI 遮罩模型"

    translator.set_lang("en")
    assert q_translator.isEmpty()

    translator.set_lang("zh-Hant")
    assert not q_translator.isEmpty()
    assert q_translator.translate("MainWindow", "Open Dir") == "開啟資料夾"


def test_setting_menu_language_options_include_zh_hant(qtbot, tmp_path, monkeypatch):
    from qtpy import QtWidgets
    from labelme.config import get_config
    from labelme.dlcv.app import MainWindow

    monkeypatch.setenv("APPDATA", str(tmp_path))
    language_file = tmp_path / "dlcv" / "language.txt"
    language_file.parent.mkdir(parents=True, exist_ok=True)
    language_file.write_text("zh-Hant", encoding="utf-8")

    prev_lang = dlcv_translator.dlcv_tr.lang
    q_translator = QtCore.QTranslator()
    app = QtWidgets.QApplication.instance()
    app.installTranslator(q_translator)
    monkeypatch.setattr(STORE, "q_translator", q_translator)
    monkeypatch.setattr(dlcv_translator.dlcv_tr, "lang", None)

    try:
        win = MainWindow(config=get_config())
        qtbot.addWidget(win)

        lang_actions = win.menus.setting_lang.actions()
        assert [(a.text(), a.data()) for a in lang_actions] == [
            ("简体中文", "zh-Hans"),
            ("繁體中文", "zh-Hant"),
            ("English", "en"),
        ]
        assert win.actions.lang_zh_hant.isChecked()
        assert not win.actions.lang_zh.isChecked()
        assert not win.actions.lang_en.isChecked()
        assert win.menus.setting.title() == "系統設定(Setting)"
        assert win.menus.setting_lang.title() == "語言(Language)"
        assert win.setting_dock.minimumWidth() >= 265
        assert win.menus.file.title() == "檔案(&F)"
    finally:
        app.removeTranslator(q_translator)
        dlcv_translator.dlcv_tr.lang = prev_lang
        if prev_lang in ("zh-Hans", "zh-Hant", "en"):
            dlcv_translator._apply_q_translator(prev_lang)
