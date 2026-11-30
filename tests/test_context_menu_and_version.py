"""测试系统设置“修复打开方式”与菜单栏版本号显示。"""

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import sys

from qtpy import QtWidgets

from labelme import __version__
from labelme.dlcv import context_menu_repair


def test_repair_context_menu_win11_success(tmp_path):
    exe = tmp_path / "Labelme AI.exe"
    dll = tmp_path / "LabelmeShell.dll"
    exe.write_bytes(b"exe")
    dll.write_bytes(b"dll")

    written = []
    with (
        patch.object(context_menu_repair, "is_windows_admin", return_value=False),
        patch.object(
            context_menu_repair,
            "write_classic_folder_menu",
            side_effect=lambda p, title, use_hklm: written.append((p, title, use_hklm)),
        ),
        patch.object(context_menu_repair, "run_regsvr32_register", return_value=0) as reg_mock,
        patch.object(context_menu_repair, "notify_shell_associations") as notify_mock,
        patch.object(sys, "getwindowsversion", return_value=SimpleNamespace(build=26200), create=True),
    ):
        result = context_menu_repair.repair_labelme_context_menu(executable_path=exe)

    assert result.ok is True
    assert result.level == "success"
    assert written == [(exe, "使用 LabelmeAI 打开", False)]
    reg_mock.assert_called_once_with(dll)
    notify_mock.assert_called_once()


def test_repair_context_menu_win11_missing_dll_warns(tmp_path):
    exe = tmp_path / "Labelme AI.exe"
    exe.write_bytes(b"exe")

    with (
        patch.object(context_menu_repair, "DEFAULT_LABELME_DIR", tmp_path),
        patch.object(context_menu_repair, "is_windows_admin", return_value=True),
        patch.object(context_menu_repair, "write_classic_folder_menu") as write_mock,
        patch.object(context_menu_repair, "notify_shell_associations") as notify_mock,
        patch.object(sys, "getwindowsversion", return_value=SimpleNamespace(build=26200), create=True),
    ):
        result = context_menu_repair.repair_labelme_context_menu(executable_path=exe)

    assert result.ok is True
    assert result.level == "warning"
    write_mock.assert_called_once()
    notify_mock.assert_called_once()


def test_repair_context_menu_win11_regsvr_error(tmp_path):
    exe = tmp_path / "Labelme AI.exe"
    dll = tmp_path / "LabelmeShell.dll"
    exe.write_bytes(b"exe")
    dll.write_bytes(b"dll")

    with (
        patch.object(context_menu_repair, "is_windows_admin", return_value=False),
        patch.object(context_menu_repair, "write_classic_folder_menu"),
        patch.object(context_menu_repair, "run_regsvr32_register", return_value=5),
        patch.object(sys, "getwindowsversion", return_value=SimpleNamespace(build=26200), create=True),
    ):
        result = context_menu_repair.repair_labelme_context_menu(executable_path=exe)

    assert result.ok is False
    assert result.level == "error"
    assert "5" in result.message


def test_menubar_version_and_setting_repair_action(qtbot):
    from labelme.config import get_config
    from labelme.dlcv.app import MainWindow

    win = MainWindow(config=get_config())
    qtbot.addWidget(win)

    bar_actions = win.menuBar().actions()
    setting_index = next(
        idx for idx, act in enumerate(bar_actions) if act.menu() is win.menus.setting
    )
    assert setting_index + 1 < len(bar_actions)
    version_action = bar_actions[setting_index + 1]
    assert version_action is win.actions.menu_version
    assert version_action.menu() is None
    assert not version_action.isEnabled()
    expected = str(__version__) if str(__version__).startswith(("v", "V")) else f"v{__version__}"
    assert version_action.text() == expected

    if sys.platform == "win32":
        setting_texts = [act.text() for act in win.menus.setting.actions() if not act.isSeparator()]
        assert win.actions.repair_open_with in win.menus.setting.actions()
        assert any("修复打开方式" in text or "Repair Context Menu" in text for text in setting_texts)
