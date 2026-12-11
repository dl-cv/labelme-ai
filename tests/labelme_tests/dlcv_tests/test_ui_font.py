from pathlib import Path

from qtpy import QtGui

from labelme.dlcv import ui_font


def test_candidate_font_dirs_order(tmp_path):
    custom = tmp_path / "fonts"
    prefix = tmp_path / "env"
    home = tmp_path / "home"

    win_dirs = ui_font.candidate_font_dirs(
        env={"DLCV_FONT_DIR": f" {custom} "},
        platform_name="win32",
        sys_prefix=prefix,
        home_dir=home,
    )
    assert win_dirs == (
        custom,
        Path(r"C:\dlcv\bin"),
        prefix / "bin",
    )

    linux_dirs = ui_font.candidate_font_dirs(
        env={"DLCV_FONT_DIR": str(custom)},
        platform_name="linux",
        sys_prefix=prefix,
        home_dir=home,
    )
    assert linux_dirs == (
        custom,
        home / "dlcv" / "bin",
        prefix / "bin",
        Path("/root/dlcv/bin"),
        Path("/usr/share/fonts/truetype/harmonyos-sans-sc"),
    )


def test_install_ui_fonts_registers_family_and_preserves_size(
    qapp, tmp_path, monkeypatch
):
    font_dir = tmp_path / "fonts"
    font_dir.mkdir()
    regular = font_dir / ui_font.HARMONYOS_REGULAR_FILENAME
    bold = font_dir / ui_font.HARMONYOS_BOLD_FILENAME
    regular.write_bytes(b"regular")
    bold.write_bytes(b"bold")

    old_font = QtGui.QFont(qapp.font())
    old_installed = qapp.property(ui_font.APP_FONT_INSTALLED_PROP)
    old_family = qapp.property(ui_font.APP_FONT_FAMILY_PROP)
    try:
        base_font = QtGui.QFont("DejaVu Sans", 11)
        qapp.setFont(base_font)

        registered_paths = []

        def fake_add(path):
            registered_paths.append(path)
            return 100 + len(registered_paths)

        monkeypatch.setattr(QtGui.QFontDatabase, "addApplicationFont", fake_add)
        monkeypatch.setattr(
            QtGui.QFontDatabase,
            "applicationFontFamilies",
            lambda font_id: ["HarmonyOS Sans SC"],
        )

        family = ui_font.install_ui_fonts(
            qapp,
            env={"DLCV_FONT_DIR": str(font_dir)},
            platform_name="linux",
            sys_prefix=tmp_path / "missing_prefix",
            home_dir=tmp_path / "missing_home",
        )
        assert family == "HarmonyOS Sans SC"
        assert registered_paths == [str(regular), str(bold)]
        assert qapp.font().family() == "HarmonyOS Sans SC"
        assert qapp.font().pointSize() == 11
    finally:
        qapp.setFont(old_font)
        qapp.setProperty(ui_font.APP_FONT_INSTALLED_PROP, old_installed)
        qapp.setProperty(ui_font.APP_FONT_FAMILY_PROP, old_family)


def test_install_ui_fonts_no_files_keeps_existing_font(qapp, tmp_path, monkeypatch):
    old_font = QtGui.QFont(qapp.font())
    old_installed = qapp.property(ui_font.APP_FONT_INSTALLED_PROP)
    old_family = qapp.property(ui_font.APP_FONT_FAMILY_PROP)
    try:
        qapp.setProperty(ui_font.APP_FONT_INSTALLED_PROP, None)
        qapp.setProperty(ui_font.APP_FONT_FAMILY_PROP, None)
        monkeypatch.setattr(Path, "is_file", lambda self: False)

        result = ui_font.install_ui_fonts(
            qapp,
            env={},
            platform_name="linux",
            sys_prefix=tmp_path / "prefix",
            home_dir=tmp_path / "home",
        )
        assert result is None
        assert qapp.font().family() == old_font.family()
        assert ui_font.install_ui_fonts(qapp) is None
    finally:
        qapp.setFont(old_font)
        qapp.setProperty(ui_font.APP_FONT_INSTALLED_PROP, old_installed)
        qapp.setProperty(ui_font.APP_FONT_FAMILY_PROP, old_family)
