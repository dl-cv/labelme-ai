"""Windows 右键菜单（打开方式）修复逻辑。"""

from dataclasses import dataclass
from pathlib import Path
import ctypes
import os
import subprocess
import sys


DEFAULT_LABELME_DIR = Path(r"C:\dlcv\Lib\site-packages\dlcv_labelme_ai")
LABELME_EXE_NAME = "Labelme AI.exe"
SHELL_DLL_NAME = "LabelmeShell.dll"
CLASSIC_MENU_ENTRIES = (
    (r"Directory\Background\shell\Open with LabelmeAI", r"%V\."),
    (r"Directory\shell\Open with LabelmeAI", r"%1\."),
)


@dataclass(frozen=True)
class MenuRepairResult:
    ok: bool
    level: str
    message: str


def is_windows_admin() -> bool:
    if sys.platform != "win32":
        return False
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def resolve_menu_paths(executable_path=None):
    """定位 Labelme AI.exe 与 LabelmeShell.dll 路径。"""
    candidates = []
    current = Path(executable_path) if executable_path else Path(sys.executable)
    if current.name.lower() == LABELME_EXE_NAME.lower() and current.is_file():
        candidates.append(current.parent)
    candidates.append(DEFAULT_LABELME_DIR)

    labelme_exe = None
    shell_dll = None
    for directory in candidates:
        exe_candidate = directory / LABELME_EXE_NAME
        if labelme_exe is None and exe_candidate.is_file():
            labelme_exe = exe_candidate
        dll_candidate = directory / SHELL_DLL_NAME
        if shell_dll is None and dll_candidate.is_file():
            shell_dll = dll_candidate
    return labelme_exe, shell_dll


def write_classic_folder_menu(labelme_exe: Path, title: str, use_hklm: bool) -> None:
    import winreg

    root = winreg.HKEY_LOCAL_MACHINE if use_hklm else winreg.HKEY_CURRENT_USER
    exe_str = str(labelme_exe)
    icon_value = f'"{exe_str}",0'
    for relative_key, arg_placeholder in CLASSIC_MENU_ENTRIES:
        subkey = rf"Software\Classes\{relative_key}"
        with winreg.CreateKeyEx(root, subkey, 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, "", 0, winreg.REG_SZ, title)
            winreg.SetValueEx(key, "Icon", 0, winreg.REG_SZ, icon_value)
        with winreg.CreateKeyEx(root, rf"{subkey}\command", 0, winreg.KEY_SET_VALUE) as cmd_key:
            winreg.SetValueEx(cmd_key, "", 0, winreg.REG_SZ, f'"{exe_str}" "{arg_placeholder}"')


def run_regsvr32_register(shell_dll: Path) -> int:
    system_root = os.environ.get("SystemRoot", r"C:\Windows")
    regsvr32 = Path(system_root) / "System32" / "regsvr32.exe"
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    completed = subprocess.run(
        [str(regsvr32), "/s", str(shell_dll)],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        creationflags=creationflags,
        timeout=120,
    )
    return completed.returncode


def notify_shell_associations() -> None:
    try:
        ctypes.windll.shell32.SHChangeNotify(0x08000000, 0x0000, None, None)
    except Exception:
        pass


def repair_labelme_context_menu(
    title: str = "使用 LabelmeAI 打开",
    executable_path=None,
    translate=None,
) -> MenuRepairResult:
    tr = translate if callable(translate) else (lambda text: text)
    if sys.platform != "win32":
        return MenuRepairResult(False, "warning", tr("当前系统不支持 Windows 右键菜单修复。"))

    labelme_exe, shell_dll = resolve_menu_paths(executable_path=executable_path)
    if labelme_exe is None:
        return MenuRepairResult(
            False,
            "error",
            tr("未找到 Labelme AI.exe，无法修复文件夹右键打开方式。"),
        )

    use_hklm = is_windows_admin()
    try:
        write_classic_folder_menu(labelme_exe, title=title, use_hklm=use_hklm)
    except PermissionError:
        if use_hklm:
            write_classic_folder_menu(labelme_exe, title=title, use_hklm=False)
        else:
            raise
    except Exception as error:
        return MenuRepairResult(
            False,
            "error",
            tr("写入经典右键菜单失败：{error}").format(error=error),
        )

    windows_build = getattr(sys.getwindowsversion(), "build", 0)
    if windows_build >= 22000:
        if shell_dll is None:
            notify_shell_associations()
            return MenuRepairResult(
                True,
                "warning",
                tr("已修复经典右键菜单；未找到 Windows 11 原生菜单组件，请更新到新版 LabelmeAI。"),
            )
        try:
            exit_code = run_regsvr32_register(shell_dll)
        except subprocess.TimeoutExpired:
            return MenuRepairResult(
                False,
                "error",
                tr("Windows 11 原生右键菜单注册超时。"),
            )
        except Exception as error:
            return MenuRepairResult(
                False,
                "error",
                tr("Windows 11 原生右键菜单注册失败：{error}").format(error=error),
            )
        if exit_code != 0:
            return MenuRepairResult(
                False,
                "error",
                tr("Windows 11 原生右键菜单注册失败（返回码：{code}）。").format(code=exit_code),
            )

    notify_shell_associations()
    return MenuRepairResult(
        True,
        "success",
        tr("已修复文件夹右键「使用 LabelmeAI 打开」菜单。"),
    )
