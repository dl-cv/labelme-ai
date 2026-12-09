"""在独立桌面运行正式主窗，记录算法切换的截图与视频。"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import traceback
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    parser.add_argument('second_image', type=Path)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--capture-tools', type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    def save_error(error_type, error, trace):
        (args.output_dir / 'error.txt').write_text(''.join(traceback.format_exception(error_type, error, trace)), encoding='utf-8')
    sys.excepthook = save_error
    def phase(text):
        (args.output_dir / 'phase.txt').write_text(text, encoding='utf-8')
    phase('加载模块')
    sys.path.insert(0, str(args.capture_tools))
    import capture
    import av
    import numpy as np
    from qtpy import QtCore, QtGui, QtWidgets
    from dlcv_core.image.nonlinear import NonlinearPreprocessor
    import dlcv_core.image.nonlinear as nonlinear
    from labelme import __appname__
    from labelme.config import get_config
    from labelme.dlcv.app import MainWindow
    from labelme.dlcv import dlcv_tr
    from labelme.dlcv.store import STORE
    from labelme.utils import newIcon

    desktop = capture.USER32.GetThreadDesktop(capture.KERNEL32.GetCurrentThreadId())
    desktop_name = capture.object_name(desktop)
    assert desktop_name.startswith('DLCV_capture_')
    input_desktop = capture.ensure_desktop(desktop, desktop_name)
    job = capture.KERNEL32.OpenJobObjectW(capture.JOB_OBJECT_QUERY, False, 'Local\\' + desktop_name)
    assert job and capture.in_job(os.getpid(), job)
    runtime = Path(os.environ['XDG_CACHE_HOME']) / 'nonlinear-evidence-inputs'
    runtime.mkdir()
    sources = [args.image, args.second_image]
    digests = [hashlib.sha256(p.read_bytes()).hexdigest() for p in sources]
    copies = []
    for number, source in enumerate(sources, 1):
        target = runtime / f'16位灰度图{number}.tif'
        shutil.copy2(source, target)
        annotation = source.with_suffix('.json')
        if annotation.exists():
            content = json.loads(annotation.read_text(encoding='utf-8'))
            content['imagePath'] = target.name
            content['imageData'] = None
            target.with_suffix('.json').write_text(json.dumps(content, ensure_ascii=False), encoding='utf-8')
        copies.append(target)

    os.chdir(runtime)
    sys.argv = [sys.argv[0]]
    translator = QtCore.QTranslator()
    STORE.q_translator = translator
    app = QtWidgets.QApplication(sys.argv)
    app.setApplicationName(__appname__)
    app.setWindowIcon(newIcon('icon'))
    app.installTranslator(translator)
    app.setFont(QtGui.QFont('Microsoft YaHei', 10))
    dlcv_tr('设置面板')
    config = get_config()
    config['auto_save'] = False
    config['keep_prev'] = False
    win = MainWindow(config=config)
    win.ui_theme_manager.set_theme('modern', persist=False, notify=False)
    win.resize(2300, 1400)
    win.show()
    win.importDirImages(str(runtime), load=False)
    def load_image(number):
        blocker = QtCore.QSignalBlocker(win.fileListWidget)
        win.fileListWidget.setCurrentRow(number)
        del blocker
        assert win.loadFile(copies[number].name) is not False

    load_image(0)
    dock = win.gray_window_dock
    phase('设置面板')
    for other in (win.flag_dock, win.label_dock, win.label_count_dock, win.setting_dock):
        other.hide()
    win.shape_dock.show()
    win.splitDockWidget(win.shape_dock, dock, QtCore.Qt.Vertical)
    dock.show()
    dock.raise_()
    win.resizeDocks([dock], [390], QtCore.Qt.Horizontal)
    win.resizeDocks([win.shape_dock, dock], [180, 640], QtCore.Qt.Vertical)
    available = win.screen().availableGeometry()
    frame_extra = win.frameGeometry().size() - win.size()
    win.resize(win.size().boundedTo(available.size() - frame_extra))
    frame = win.frameGeometry()
    frame.moveCenter(available.center())
    win.move(frame.topLeft())
    phase('隐藏标注轮廓')
    win.togglePolygons(False)
    phase('调整视口')
    win.adjustScale(initial=True)
    win.paintCanvas()

    records = []
    count = 0
    stream = None
    container = av.open(str(args.output_dir / 'algorithm-switch.mp4'), mode='w')
    phase('等待录制')
    original_shapes = list(win.canvas.shapes)
    original_scale = win.canvas.scale
    video_timer = QtCore.QTimer(win)
    video_timer.setInterval(80)
    capture_pool = ThreadPoolExecutor(max_workers=1)
    capture_future = None
    window_handle = int(win.winId())

    def read_frame():
        capture.USER32.SetThreadDpiAwarenessContext(capture.PTR(-4))
        details = capture.window_details(window_handle, desktop_name, job)
        assert details
        image = capture.capture_window(window_handle, details['width'], details['height'])
        visible = details['dwm_frame_rect']
        image = image.crop(capture.visible_frame_box(details['rect'], visible))
        result = dict(width=image.width, height=image.height, visible_frame_rect=visible)
        assert not capture.capture_quality(details, result, image.size)
        return image, details

    def record_frame():
        nonlocal count, stream, original_shapes, original_scale, capture_future
        try:
            assert capture.ensure_desktop(desktop, desktop_name) == input_desktop
            if capture_future is not None:
                if not capture_future.done():
                    return
                image, details = capture_future.result()
                capture_future = None
            else:
                update_state()
                if count < 102:
                    capture_future = capture_pool.submit(read_frame)
                return
            visible = details['dwm_frame_rect']
            if count in (12, 36):
                name = 'default' if count == 12 else 'nonlinear'
                if count == 12:
                    original_shapes = list(win.canvas.shapes)
                    original_scale = win.canvas.scale
                image.save(args.output_dir / f'{name}.png')
                point = dock.algorithm_combo.mapToGlobal(QtCore.QPoint(0, 0))
                ratio = win.devicePixelRatioF()
                bounds = [round(point.x() * ratio - visible[0]), round(point.y() * ratio - visible[1]),
                          round(dock.algorithm_combo.width() * ratio), round(dock.algorithm_combo.height() * ratio)]
                records.append(dict(event=name, frame=count, image_size=list(image.size),
                                    selector=bounds, window=details, annotations=len(win.canvas.shapes)))
            if stream is None:
                stream = container.add_stream('libx264', rate=6)
                stream.width = image.width + image.width % 2
                stream.height = image.height + image.height % 2
                stream.pix_fmt = 'yuv420p'
                stream.options = {'crf': '18', 'preset': 'veryfast'}
            video_frame = av.VideoFrame.from_image(image)
            for packet in stream.encode(video_frame):
                container.mux(packet)
            count += 1
            if count % 12 == 0:
                phase(f'已录制{count}帧')
        except Exception as error:
            video_timer.stop()
            container.close()
            (args.output_dir / 'error.txt').write_text(traceback.format_exc(), encoding='utf-8')
            raise

    def update_state():
        if count == 0:
            win.parameter.child('label_display_setting', 'display_shape_label').setValue(False)
            win.togglePolygons(False)
            win.setClean()
        elif count == 24:
            dock.algorithm_combo.setCurrentIndex(1)
            assert dock.nonlinear_selected and dock.algorithm_error.isHidden()
            assert win.canvas.shapes == original_shapes and win.canvas.scale == original_scale
            processor = NonlinearPreprocessor()
            try:
                np.testing.assert_array_equal(dock.display_image(), processor(dock.raw_image))
            finally:
                processor.close()
            records.append(dict(event='选择非线性', frame=count, annotations=len(win.canvas.shapes)))
        elif count == 48:
            load_image(1)
            win.togglePolygons(False)
            win.setClean()
            assert dock.nonlinear_selected and dock.algorithm_combo.currentText() == '非线性'
            records.append(dict(event='切图保持非线性', frame=count, annotations=len(win.canvas.shapes)))
        elif count == 66:
            dock.reset_button.click()
            assert dock.algorithm_combo.currentText() == '默认'
            records.append(dict(event='重置回默认', frame=count))
        elif count == 84:
            load_image(0)
            win.togglePolygons(False)
            win.setClean()
            dock.algorithm_combo.setCurrentIndex(1)
        if count == 102:
            video_timer.stop()
            for packet in stream.encode():
                container.mux(packet)
            container.close()
            capture_pool.shutdown()
            assert digests == [hashlib.sha256(p.read_bytes()).hexdigest() for p in sources]
            report = dict(core_module=nonlinear.__file__, image_shape=list(dock.raw_image.shape),
                          image_dtype=str(dock.raw_image.dtype), original_annotations=len(original_shapes),
                          frames=count, fps=6, records=records, input_desktop_unchanged=True,
                          source_images_unchanged=True)
            (args.output_dir / 'evidence.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
            return


    video_timer.timeout.connect(record_frame)
    QtCore.QTimer.singleShot(1800, video_timer.start)
    QtCore.QTimer.singleShot(60000, app.quit)
    try:
        app.exec_()
    finally:
        capture.KERNEL32.CloseHandle(job)
        win.setClean()
        win.close()


if __name__ == '__main__':
    main()
