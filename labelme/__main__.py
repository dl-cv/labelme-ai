# ruff: noqa: I001
import os
import sys
from pathlib import Path

# 判断是否是 python 启动
if sys.argv[-1].endswith('.py'):
    labelme_path = str(Path(__file__).parent.parent)
    print(f"labelme_path: {labelme_path}")
    sys.path.insert(0, labelme_path)

import argparse
import codecs
import logging


def prepare_window_text(QtCore, QtGui):
    # QImageReader 在 Qt 中排第一行字时会释放 GIL，主线程可以同时导入窗口模块。
    data = QtCore.QBuffer()
    data.setData(b'<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16">'
                 b'<text y="12">1</text></svg>')
    data.open(QtCore.QIODevice.ReadOnly)
    QtGui.QImageReader(data, b"svg").read()


def main():
    if any(arg == "--ui-test" or arg.startswith("--ui-test=") for arg in sys.argv[1:]):
        from labelme.cli.screenshot import main as screenshot_main
        return screenshot_main()

    parser = argparse.ArgumentParser()
    parser.add_argument("--version", "-V", action="store_true", help="show version")
    parser.add_argument("--reset-config", action="store_true", help="reset qt config")
    parser.add_argument(
        "--logger-level",
        default="debug",
        choices=["debug", "info", "warning", "fatal", "error"],
        help="logger level",
    )
    parser.add_argument("filename", nargs="?", help="image or label filename")
    parser.add_argument(
        "--output",
        "-O",
        "-o",
        help="output file or directory (if it ends with .json it is "
             "recognized as file, else as directory)",
    )
    default_config_file = os.path.join(os.path.expanduser("~"), ".labelmerc")
    parser.add_argument(
        "--config",
        dest="config",
        help="config file or yaml-format string (default: {})".format(
            default_config_file
        ),
        default=default_config_file,
    )
    # config for the gui
    parser.add_argument(
        "--nodata",
        dest="store_data",
        action="store_false",
        help="stop storing image data to JSON file",
        default=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--autosave",
        dest="auto_save",
        action="store_true",
        help="auto save",
        default=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--nosortlabels",
        dest="sort_labels",
        action="store_false",
        help="stop sorting labels",
        default=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--flags",
        help="comma separated list of flags OR file containing flags",
        default=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--labelflags",
        dest="label_flags",
        help=r"yaml string of label specific flags OR file containing json "
             r"string of label specific flags (ex. {person-\d+: [male, tall], "
             r"dog-\d+: [black, brown, white], .*: [occluded]})",  # NOQA
        default=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--labels",
        help="comma separated list of labels OR file containing labels",
        default=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--validatelabel",
        dest="validate_label",
        choices=["exact"],
        help="label validation types",
        default=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--keep-prev",
        action="store_true",
        help="keep annotation of previous frame",
        default=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--epsilon",
        type=float,
        help="epsilon to find nearest vertex on canvas",
        default=argparse.SUPPRESS,
    )
    args = parser.parse_args()
    if args.version:
        from labelme import __appname__, __version__
        print("{0} {1}".format(__appname__, __version__))
        sys.exit(0)

    from concurrent.futures import ThreadPoolExecutor
    from importlib import import_module

    with ThreadPoolExecutor(max_workers=2, thread_name_prefix="window-startup") as pool:
        if sys.platform == "win32" and "PIL.Image" not in sys.modules:
            # Pillow 会加载 NumPy，两者都不需要 Qt，可以和 Qt 同时加载。
            pool.submit(import_module, "PIL.Image")
        from qtpy import QtCore, QtGui, QtWidgets

        app = QtWidgets.QApplication(sys.argv)
        if sys.platform == "win32":
            pool.submit(prepare_window_text, QtCore, QtGui)
        from labelme.logger import logger
        from labelme import __appname__
        from labelme.config import get_config
        from labelme.dlcv.app import MainWindow
        from labelme.utils import newIcon

    logger.setLevel(getattr(logging, args.logger_level.upper()))

    if hasattr(args, "flags"):
        if os.path.isfile(args.flags):
            with codecs.open(args.flags, "r", encoding="utf-8") as f:
                args.flags = [line.strip() for line in f if line.strip()]
        else:
            args.flags = [line for line in args.flags.split(",") if line]

    if hasattr(args, "labels"):
        if os.path.isfile(args.labels):
            with codecs.open(args.labels, "r", encoding="utf-8") as f:
                args.labels = [line.strip() for line in f if line.strip()]
        else:
            args.labels = [line for line in args.labels.split(",") if line]

    if hasattr(args, "label_flags"):
        import yaml
        if os.path.isfile(args.label_flags):
            with codecs.open(args.label_flags, "r", encoding="utf-8") as f:
                args.label_flags = yaml.safe_load(f)
        else:
            args.label_flags = yaml.safe_load(args.label_flags)

    config_from_args = args.__dict__
    config_from_args.pop("version")
    reset_config = config_from_args.pop("reset_config")

    # extra 支持 dva 文件
    filename = config_from_args.pop("filename")
    if filename:
        if filename.endswith(".dva"):
            filename = None
        elif os.path.isdir(filename):
            filename = None
        # https://bbs2.dlcv.com.cn/t/topic/1532
        elif len(filename) == 3 and filename[1] == ':' and filename[0].isalpha():
            filename = None
    # extra End
    output = config_from_args.pop("output")
    config_file_or_yaml = config_from_args.pop("config")
    config = get_config(config_file_or_yaml, config_from_args)

    if not config["labels"] and config["validate_label"]:
        logger.error(
            "--labels must be specified with --validatelabel or "
            "validate_label: true in the config file "
            "(ex. ~/.labelmerc)."
        )
        sys.exit(1)

    output_file = None
    output_dir = None
    if output is not None:
        if output.endswith(".json"):
            output_file = output
        else:
            output_dir = output

    # 更新翻译文件
    # with open('translate/zh_CN.qm', 'rb') as f:
    #     x = f.read()
    #     with open('translate/zh_CN.py', 'w') as tf:
    #         tf.write(f"translate_data = {repr(x)}")

    from labelme.dlcv.store import STORE
    translator = QtCore.QTranslator()
    STORE.q_translator = translator

    app.setApplicationName(__appname__)
    app.setWindowIcon(newIcon("icon"))
    app.installTranslator(translator)
    win = MainWindow(
        config=config,
        filename=filename,
        output_file=output_file,
        output_dir=output_dir,
    )

    if reset_config:
        logger.info("Resetting Qt config: %s" % win.settings.fileName())
        win.settings.clear()
        sys.exit(0)

    win.show()
    win.raise_()

    import asyncio
    from qasync import QEventLoop

    loop = QEventLoop(app)
    asyncio.set_event_loop(loop)
    # 主窗口显示后再自动启动 AI，避免后端进程与主窗口同时加载依赖。
    loop.call_soon(start_backend)

    with loop:
        loop.run_forever()
    
    sys.exit()


def start_backend():
    """启动后端服务"""
    import threading
    from labelme.logger import logger
    from labelme.dlcv.app import init_backend_ws

    try:
        from labelme.private.dlcv_ai_widget import start_server
    except Exception as e:
        logger.debug(f"后端启动失败: {e}")
        start_server = None

    def start_services():
        if start_server is not None:
            try:
                start_server()
            except Exception as e:
                logger.debug(f"后端启动失败: {e}")
        init_backend_ws()

    threading.Thread(target=start_services, daemon=True).start()


# this main block is required to generate executable by pyinstaller
if __name__ == "__main__":
    main()
