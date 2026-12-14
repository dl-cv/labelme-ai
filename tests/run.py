"""从仓库根目录运行智能标注的离屏测试。"""

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = Path("tests/labelme_tests/dlcv_tests")

# 小改动直接向 pytest 传入相关文件，避免收集全部测试和启动截图子进程。
SUITES = {
    "frontend": [
        "tests/labelme_tests/widgets_tests",
        "tests/test_dlcv_language_file.py",
        "tests/test_dlcv_language_file_unwritable.py",
        *(
            CASES / f"test_{name}.py"
            for name in (
                "about",
                "annotation_storage_settings",
                "auto_label_overlap_setting",
                "canvas_gesture_performance",
                "canvas_layer_order",
                "canvas_viewport_performance",
                "canvas_zoom_performance",
                "delete_shapes_performance",
                "drag_drop",
                "file_tree_refresh",
                "gray_window",
                "image_filter",
                "label_navigator",
                "resume_position",
                "shape_render_performance",
                "text_flag_font",
                "ui_font",
                "ui_theme_manager",
                "window_size",
                "zoom_preview_render",
            )
        ),
    ],
    "backend": [
        "tests/labelme_tests/utils_tests",
        "tests/labelme_tests/test_logger.py",
        "tests/test_ai_startup_imports.py",
        CASES / "test_clip_paste.py",
        CASES / "test_clipboard_shapes.py",
        CASES / "test_copy_paste_gherkin.py",
        CASES / "test_image_json.py",
    ],
    "full": ["tests"],
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suite", choices=SUITES)
    parser.add_argument("-k", help="按 pytest 名称筛选相关用例")
    parser.add_argument("--collect-only", action="store_true", help="只列出测试")
    args = parser.parse_args()
    cmd = [sys.executable, "-B", "-m", "pytest", "-p", "no:cacheprovider", "-q"]
    if args.k:
        cmd.extend(["-k", args.k])
    if args.collect_only:
        cmd.append("--collect-only")
    timeout = 300 if args.suite == "full" else 180
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1")
    if args.suite != "full":
        # 局部组仅需 Qt 和行为场景，避免加载本机其他项目的插件。
        env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
        cmd.extend(["-p", "pytestqt.plugin", "-p", "pytest_bdd.plugin"])
    with subprocess.Popen([*cmd, *SUITES[args.suite]], cwd=ROOT, env=env) as child:
        try:
            return child.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            print(f"测试运行超过 {timeout} 秒，停止执行。", file=sys.stderr)
            try:
                if os.name == "nt":
                    subprocess.run(
                        ["taskkill", "/T", "/F", "/PID", str(child.pid)],
                        timeout=15,
                        check=True,
                    )
            except (OSError, subprocess.SubprocessError) as error:
                print(f"停止子进程失败，单独结束 pytest。{error}", file=sys.stderr)
            finally:
                child.kill()
            return 124


if __name__ == "__main__":
    sys.exit(main())
