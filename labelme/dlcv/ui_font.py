"""运行环境鸿蒙中文字体注册辅助。"""

from __future__ import annotations

import os
import sys
from collections.abc import Mapping
from pathlib import Path

from qtpy import QtGui

HARMONYOS_REGULAR_FILENAME = "HarmonyOS_Sans_SC_Regular.ttf"
HARMONYOS_BOLD_FILENAME = "HarmonyOS_Sans_SC_Bold.ttf"
APP_FONT_INSTALLED_PROP = "dlcv_ui_font_installed"
APP_FONT_FAMILY_PROP = "dlcv_ui_font_family"


def candidate_font_dirs(
    env: Mapping[str, str] | None = None,
    platform_name: str | None = None,
    sys_prefix: str | Path | None = None,
    home_dir: str | Path | None = None,
) -> tuple[Path, ...]:
    """按优先级返回运行环境鸿蒙字体查找目录。"""
    active_env = os.environ if env is None else env
    active_platform = sys.platform if platform_name is None else platform_name
    active_prefix = Path(sys.prefix) if sys_prefix is None else Path(sys_prefix)
    active_home = Path.home() if home_dir is None else Path(home_dir)

    candidates: list[Path] = []
    env_dir = str(active_env.get("DLCV_FONT_DIR", "")).strip()
    if env_dir:
        candidates.append(Path(env_dir))

    if active_platform == "win32":
        candidates.append(Path(r"C:\dlcv\bin"))
        candidates.append(active_prefix / "bin")
    else:
        candidates.append(active_home / "dlcv" / "bin")
        candidates.append(active_prefix / "bin")
        candidates.append(Path("/root/dlcv/bin"))
        candidates.append(Path("/usr/share/fonts/truetype/harmonyos-sans-sc"))

    seen: set[Path] = set()
    unique: list[Path] = []
    for path in candidates:
        if path in seen:
            continue
        seen.add(path)
        unique.append(path)
    return tuple(unique)


def discover_harmonyos_font_files(
    env: Mapping[str, str] | None = None,
    platform_name: str | None = None,
    sys_prefix: str | Path | None = None,
    home_dir: str | Path | None = None,
) -> tuple[Path, ...]:
    """查找存在的鸿蒙字体文件路径（常规优先，保留同目录粗体）。"""
    found: list[Path] = []
    seen: set[Path] = set()
    for directory in candidate_font_dirs(
        env=env,
        platform_name=platform_name,
        sys_prefix=sys_prefix,
        home_dir=home_dir,
    ):
        regular = directory / HARMONYOS_REGULAR_FILENAME
        bold = directory / HARMONYOS_BOLD_FILENAME
        for file_path in (regular, bold):
            if file_path.is_file() and file_path not in seen:
                seen.add(file_path)
                found.append(file_path)
        if regular.is_file():
            break
    return tuple(found)


def install_ui_fonts(
    app,
    env: Mapping[str, str] | None = None,
    platform_name: str | None = None,
    sys_prefix: str | Path | None = None,
    home_dir: str | Path | None = None,
) -> str | None:
    """向 Qt 应用注册并应用运行环境鸿蒙中文字体，找不到时保持默认字体。"""
    if app is None:
        return None

    use_default_lookup = (
        env is None
        and platform_name is None
        and sys_prefix is None
        and home_dir is None
    )
    if use_default_lookup and bool(app.property(APP_FONT_INSTALLED_PROP)):
        cached_family = app.property(APP_FONT_FAMILY_PROP)
        return str(cached_family) if cached_family else None

    primary_family: str | None = None
    for font_path in discover_harmonyos_font_files(
        env=env,
        platform_name=platform_name,
        sys_prefix=sys_prefix,
        home_dir=home_dir,
    ):
        font_id = QtGui.QFontDatabase.addApplicationFont(str(font_path))
        if font_id < 0:
            continue
        families = QtGui.QFontDatabase.applicationFontFamilies(font_id)
        if families and primary_family is None and families[0]:
            primary_family = families[0]

    if primary_family is not None:
        font = QtGui.QFont(app.font())
        font.setFamily(primary_family)
        app.setFont(font)

    if use_default_lookup:
        app.setProperty(APP_FONT_INSTALLED_PROP, True)
        app.setProperty(APP_FONT_FAMILY_PROP, primary_family or "")

    return primary_family
