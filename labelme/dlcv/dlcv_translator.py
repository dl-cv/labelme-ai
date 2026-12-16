import importlib
import os
from pathlib import Path


SIMPLIFIED_CHINESE_TAG = "zh-Hans"
TRADITIONAL_CHINESE_TAG = "zh-Hant"
ENGLISH_TAG = "en"
JAPANESE_TAG = "ja"

UI_LANGUAGE_SPECS = (
    {"code": SIMPLIFIED_CHINESE_TAG, "label": "简体中文", "action_attr": "lang_zh"},
    {"code": TRADITIONAL_CHINESE_TAG, "label": "繁體中文", "action_attr": "lang_zh_hant"},
    {"code": ENGLISH_TAG, "label": "English", "action_attr": "lang_en"},
)
_SUPPORTED_UI_LANGS = tuple(spec["code"] for spec in UI_LANGUAGE_SPECS)
_QT_TRANSLATE_MODULES = {
    SIMPLIFIED_CHINESE_TAG: "labelme.translate.zh_CN",
    TRADITIONAL_CHINESE_TAG: "labelme.translate.zh_Hant",
}

_TRADITIONAL_CHINESE_TAGS = {"zh-hant", "zh-tw", "zh-hk", "zh-mo"}
_SIMPLIFIED_CHINESE_TAGS = {"zh", "zh-cn", "zh-sg", "zh-hans"}


def _canonicalize_language(language):
    """将常见语言编码别名归一为 BCP 47 标准标签（繁体优先于简体）。"""
    cleaned = str(language or "").strip().lower().replace("_", "-")
    if not cleaned:
        return None
    if cleaned in _TRADITIONAL_CHINESE_TAGS or cleaned.startswith("zh-hant-"):
        return TRADITIONAL_CHINESE_TAG
    if cleaned in _SIMPLIFIED_CHINESE_TAGS or cleaned.startswith("zh-hans-"):
        return SIMPLIFIED_CHINESE_TAG
    if cleaned == JAPANESE_TAG or cleaned.startswith("ja-"):
        return JAPANESE_TAG
    if cleaned == ENGLISH_TAG or cleaned.startswith("en-"):
        return ENGLISH_TAG
    return None


def _language_file_path():
    appdata = os.environ.get("APPDATA")
    if appdata:
        return Path(appdata) / "dlcv" / "language.txt"
    return Path.home() / "AppData" / "Roaming" / "dlcv" / "language.txt"


def _write_language(language):
    """写入公共语言文件，返回实际使用的标签。

    语言文件不可写（目录被占用、只读或被拦截）时只跳过写入，不中断调用方：
    界面以本次运行内存中的语言继续，由用户再次切换语言来重试写入。
    """
    value = _canonicalize_language(language) or SIMPLIFIED_CHINESE_TAG
    path = _language_file_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value, encoding="utf-8")
    except OSError:
        pass
    return value


def _read_language():
    path = _language_file_path()
    try:
        saved = path.read_text(encoding="utf-8").strip()
        canonical = _canonicalize_language(saved)
        if canonical is not None:
            if saved != canonical:
                _write_language(canonical)
            return canonical
    except (OSError, UnicodeError):
        pass
    return _write_language(SIMPLIFIED_CHINESE_TAG)


class DlcvTrObject:
    # 2025年11月25日 已弃用，直接使用 dlcv_tr(text) 即可

    # 兼容成类似 qt 的 tr 函数
    @staticmethod
    def tr(text):
        from labelme.dlcv import dlcv_tr
        return dlcv_tr(text)


def _resolve_ui_lang(language):
    canonical = _canonicalize_language(language)
    return canonical if canonical in _SUPPORTED_UI_LANGS else SIMPLIFIED_CHINESE_TAG


def _apply_q_translator(lang):
    from labelme.dlcv.store import STORE

    if not STORE.q_translator:
        return
    module_path = _QT_TRANSLATE_MODULES.get(lang)
    if module_path:
        module = importlib.import_module(module_path)
        STORE.q_translator.loadFromData(module.translate_data)
    else:
        STORE.q_translator.loadFromData(b"")


class DlcvTranslator:
    lang = None

    def __call__(self, *args, **kwargs):
        if self.lang is None:
            self.__lazy_init()
            print(f'@@@当前语言设置为: {self.lang}')
        text = args[0]
        return tr_map.get(self.lang, {}).get(text, text)

    def set_lang(self, lang):
        self.lang = _resolve_ui_lang(lang)
        _apply_q_translator(self.lang)

    def save_lang(self, lang):
        tag = _resolve_ui_lang(lang)
        _write_language(tag)

    def get_lang(self):
        return self.lang

    def __lazy_init(self):
        """从 DLCV 公共语言文件初始化界面语言。"""
        self.lang = _resolve_ui_lang(_read_language())
        _apply_q_translator(self.lang)


tr_map = {
    'en': {
        # ======菜单栏======
        'ai processing...':
        'ai processing...',
        'ai process done':
        'ai process done',
        '使用文档':
        'Documentation',
        '关于':
        'About',
        '版本：{version}':
        'Version: {version}',
        '复制图片':
        'Copy Image',
        '复制':
        'Copy',
        '复制多边形跟随鼠标':
        'Copied polygon follows mouse',
        '启用后，粘贴时多边形左上角跟随鼠标，超出图像边界则裁切':
        'When enabled, pasted polygon top-left follows the mouse; shapes outside the image are clipped.',
        '切换到下一张图片后，自动选中该图片的全部标注，等同于 Ctrl+A':
        'Automatically select all shapes after switching images, same as Ctrl+A.',
        '压暗底图以突出标注，绘制和编辑不受影响':
        'Dim the image to make annotations stand out; drawing and editing are unaffected.',
        '图像已复制':
        'Image copied',
        '多边形已复制':
        'Polygon copied',
        '开发者模式':
        'Developer Mode',
        '开发者密码':
        'Developer Password',
        '确定':
        'Confirm',
        '加载标签文件':
        'Load Label File',
        '保存标签文件':
        'Save Label File',
        '刷新(F5)':
        'Refresh (F5)',
        '刷新文件夹':
        'Refresh Folder',
        '创建旋转框':
        'Create Rotated Box',
        '开始绘制旋转框 (R)':
        'Start Drawing Rotated Box (R)',
        '创建画笔':
        'Create Brush',
        '开始使用画笔绘制':
        'Start Drawing with Brush',
        '查看属性':
        'View Attributes',
        '系统设置':
        'System Settings',
        '系统设置(Setting)':
        'System Settings',
        '语言(Language)':
        'Language',
        '语言':
        'Language',
        '简体中文':
        'Simplified Chinese',
        '简体中文 (Simplified Chinese)':
        'Simplified Chinese',
        '繁體中文':
        'Traditional Chinese',
        '英文':
        'English',
        '字体大小':
        'Font Size',
        '修复打开方式':
        'Repair Context Menu',
        '使用 LabelmeAI 打开':
        'Open with LabelmeAI',
        '当前系统不支持 Windows 右键菜单修复。':
        'Windows context menu repair is not supported on this OS.',
        '未找到 Labelme AI.exe，无法修复文件夹右键打开方式。':
        'Labelme AI.exe not found; unable to repair folder context menu.',
        '写入经典右键菜单失败：{error}':
        'Failed to write classic context menu: {error}',
        '已修复经典右键菜单；未找到 Windows 11 原生菜单组件，请更新到新版 LabelmeAI。':
        'Classic context menu repaired; Windows 11 native menu component not found, please update LabelmeAI.',
        'Windows 11 原生右键菜单注册超时。':
        'Registering Windows 11 native context menu timed out.',
        'Windows 11 原生右键菜单注册失败：{error}':
        'Failed to register Windows 11 native context menu: {error}',
        'Windows 11 原生右键菜单注册失败（返回码：{code}）。':
        'Failed to register Windows 11 native context menu (exit code: {code}).',
        '已修复文件夹右键「使用 LabelmeAI 打开」菜单。':
        'Repaired the "Open with LabelmeAI" folder context menu.',
        '修复打开方式失败：{error}':
        'Failed to repair context menu: {error}',
        '已切换为 English':
        'Switched to English',
        '已切换为 简体中文':
        'Switched to Simplified Chinese',
        '已切换为 繁體中文':
        'Switched to Traditional Chinese',
        '已设置为':
        'Set to',
        '重置所有视图位置':
        'Reset all view positions',
        '重启软件':
        'Restart software',
        '是否重启软件以应用修改？':
        'Would you like to restart the software to apply the changes?',

        # ======工具栏======
        '标签文件为空':
        'Label file is empty',
        '该标签文件没有任何标签。':
        'This label file does not contain any labels.',
        '标签加载完成':
        'Labels loaded',
        '成功加载 {count} 个新标签。':
        'Successfully loaded {count} new labels.',
        '未发现新标签，所有标签已存在。':
        'No new labels found; all labels already exist.',
        '加载标签文件失败':
        'Failed to load label file',
        '存在不合法多边形':
        'Invalid polygons detected',
        '存在不合法多边形,是否切换图片?':
        'Invalid polygons detected. Do you want to switch image?',
        '获取标签文件失败':
        'Failed to obtain label file',
        '代码不应该运行到这里':
        'Code should not reach here.',
        '文件大小为0':
        'File size is 0',
        '选择要加载的标签txt文件':
        'Choose a label txt file to load',
        '标签文件 (*.txt)':
        'Label files (*.txt)',
        '保存标签文件':
        'Save label file',

        # ===AI widget 自动标注模块===
        '加载模型':
        'Load model',
        '标注所有':
        'Label all',
        '选择模型文件':
        'Select model file',
        '加载模型失败':
        'Load model failed',
        '加载模型出错(unknow error) 请检查是否开启了代理软件':
        'Load model error (unknown error). Please check whether the proxy software is enabled.',
        '预测失败':
        'Prediction failed',
        '未获取到预测结果':
        'No prediction result',
        '自动标注提示':
        'Auto labeling prompt',
        '是否覆盖原始标注?':
        'Whether to overwrite the original annotation?',
        '自动标注完成':
        'Auto labeling completed',
        '自动标注失败':
        'Auto labeling failed',
        '请检查标注结果':
        'Please review the labeling result.',
        '请检查模型文件是否正确':
        'Please check whether the model files are correct.',
        '预测完成, 开始自动标注':
        'Prediction completed, starting auto labeling.',
        '请稍等...':
        'Please wait...',

        # ======文件树======
        "展开所有子文件夹":
        "Expand all subfolders",
        "输入关键字过滤 - Enter键搜索":
        "Input keywords to filter - Enter to search",
        "Enter键搜索":
        "Enter to search",
        "已标注":
        "Annotated",
        "未标注":
        "Unannotated",
        "显示已有标注文件(JSON)的图片":
        "Show images with annotation files (JSON)",
        "显示没有标注文件的图片":
        "Show images without annotation files",
        "图像筛选":
        "Image Filter",
        "按标注类别筛选图片":
        "Filter images by annotation category",
        "取消筛选":
        "Clear Filter",
        "应用筛选":
        "Apply Filter",
        "正在统计类别…（已扫描 {count} 张图片）":
        "Collecting categories… ({count} images scanned)",
        "共 {images} 张图片，{categories} 个类别":
        "{images} images, {categories} categories",
        "（{failed} 个标注文件读取失败）":
        " ({failed} annotation files failed to read)",
        "（{dirs} 个目录无法读取）":
        " ({dirs} folders could not be read)",
        "统计类别失败：{error}":
        "Failed to collect categories: {error}",
        "当前文件夹没有图片":
        "No images in the current folder",
        "请先打开图片文件夹":
        "Open an image folder first",
        "无法读取项目配置":
        "Cannot read project settings",
        "{count} 张":
        "{count} image(s)",
        "已选类别：{names}":
        "Selected categories: {names}",
        "图像筛选：{summary}":
        "Image filter: {summary}",
        "复制文件到剪贴板成功":
        "Copy file to clipboard successfully",
        "已将文件复制到剪贴板":
        "The file has been copied to the clipboard",
        "打开文件":
        "Open file",
        "打开所在目录":
        "Open directory",
        "复制文件名":
        "Copy file name",
        "复制路径":
        "Copy path",
        "复制文件到剪贴板":
        "Copy file to clipboard",
        "删除图片及标注":
        "Delete image and annotation",
        "确认删除":
        "Confirm deletion",
        "你将要删除选中的 {count} 张图片及其标注文件，是否继续？":
        "You are about to delete {count} selected images and their annotation files. Continue?",
        "二次确认":
        "Second confirmation",
        "该操作不可恢复，是否确认删除？":
        "This action cannot be undone. Confirm deletion?",
        "删除完成":
        "Deletion completed",
        "已删除 {count} 张图片。":
        "Deleted {count} image(s).",
        "删除部分失败":
        "Partial deletion failed",
        "成功删除 {success} 张，失败 {failed} 张。":
        "Successfully deleted {success}, failed {failed}.",
        "未找到 {text} 文件路径":
        "File path not found: {text}",
        "代码不应该运行到这里":
        "Code should not reach here.",

        # ======画布======
        '提示':
        'Notice',
        '请先选中一张图片。':
        'Please select an image first.',
        '复制成功':
        'Copy successful',
        '图片已复制到剪贴板，可直接粘贴为文件。':
        'Image copied to clipboard; paste it directly as a file.',
        '复制失败':
        'Copy failed',
        '请先选中要复制的形状':
        'Please select shapes to copy first.',
        '已复制 {count} 个形状到剪贴板':
        'Copied {count} shapes to the clipboard.',
        '粘贴的形状超出当前图像边界，已自动调整':
        'Pasted shapes exceeded the current image boundary and were adjusted automatically.',
        '粘贴的形状超出图像边界，已全部裁切':
        'Pasted shapes were fully outside the image and were discarded.',
        '粘贴成功':
        'Paste successful',
        '已粘贴 {count} 个形状':
        'Pasted {count} shapes.',
        '剪贴板中没有可粘贴的内容':
        'The clipboard does not contain any content to paste.',
        '粘贴失败':
        'Paste failed',
        '无法打开图片，请检查文件是否已损坏':
        'Unable to open image. Please check whether the file is corrupted.',
        'Json 文件数据错误！':
        'JSON file data error!',
        '当前 Json 文件中的 imagePath 与图片路径不一致，请检查！':
        'imagePath inside the current JSON does not match the image path. Please check!',
        '显示RGB值失败!':
        'Failed to display RGB values!',
        '请先进行一次标注':
        'Please complete at least one annotation first.',
        '请先进行一次标注后再切换编辑模式':
        'Please finish an annotation before switching to edit mode.',
        '3D 视图提示':
        '3D View Notice',
        '当前图片不是3D数据，无法显示3D视图':
        'The current image is not 3D data, so the 3D view cannot be displayed.',
        '创建文本标记':
        'Create text flag',

        # ======right_widget 右侧dock模块======
        # ===flags 文本标记===
        '删除':
        'Delete',

        # ===标签列表===
        '删除标签':
        'Delete label',
        '是否确定要删除选中的 {count} 个标签？\n注意：这只会从标签列表中删除，不会影响已经标注的形状。':
        'Are you sure you want to delete the selected {count} labels? \nNote: This will only remove them from the label list and will not affect the already annotated shapes.',
        '确认删除':
        'Confirm deletion',

        # ===多边形标签===
        '选择颜色':
        'Select color',

        # ===label_count 标签/文本标记数量统计===
        '标签/文本标记数量统计':
        'Label/Text Flag Statistics',
        '统计当前文件夹标签/文本标记总数':
        'Count labels/text flags in the current folder',
        '未检测到有效的图片文件夹，请先导入文件夹。':
        'No valid image folder detected. Please import a folder first.',
        '未找到任何JSON文件，请先进行标注。':
        'No JSON files were found. Please annotate first.',
        '找到 {count} 个JSON文件，但未统计到任何标签。':
        'Found {count} JSON files but no labels were counted.',
        '统计结果（共扫描 {count} 个JSON文件）：\n':
        'Statistics (scanned {count} JSON files):\n',
        '\n文本标记统计:\n':
        '\nText flag statistics:\n',
        '文本标记总数: {count}\n':
        'Total text flags: {count}\n',
        '\n标签统计:\n':
        '\nLabel statistics:\n',
        '标签总数: {count}':
        'Total labels: {count}',
        '\n\n总数: {count}':
        '\n\nTotal: {count}',
        '当前文件统计结果：\n':
        'Current file statistics:\n',
        '\n总数: {count}':
        '\nTotal: {count}',
        '\n当前文件暂无标注数据':
        '\nNo annotation data in the current file.',
        '未找到任何标注，请先进行标注。':
        'No annotations found. Please annotate first.',
        '找到 {count} 份标注，但未统计到任何标签或文本标记。':
        'Found {count} annotation(s), but no labels or text flags were counted.',
        '统计结果（共扫描 {count} 份标注）：\n':
        'Statistics (scanned {count} annotation(s)):\n',
        '\n读取失败: {count} 份标注':
        '\nFailed to read: {count} annotation(s)',
        '读取文件夹标注失败：{error}':
        'Failed to read folder annotations: {error}',
        '读取标注失败':
        'Failed to read annotation',

        # ===设置面板===
        '功能互斥':
        'Conflicting features',
        '已禁用画笔标注功能':
        'Brush annotation has been disabled.',
        '画笔功能提示':
        'Brush feature notice',
        '画笔标注功能仅在多边形标注模式下可用，将在下次进入多边形模式时自动启用':
        'Brush annotation is only available in polygon mode and will be enabled the next time you enter it.',
        '已禁用滑动标注功能':
        'Slide annotation has been disabled.',
        '显示标签名称':
        'Display shape label',
        '标签字体大小':
        'Shape label font size',
        '标签显示位置':
        'Label position',
        '中心':
        'Center',
        '左上角':
        'Top left',
        '右下角':
        'Bottom right',
        'top_left':
        'Top left',
        'bottom_right':
        'Bottom right',
        '将标注图片转换为灰度图':
        'Convert annotated image to grayscale',
        '图片缩放':
        'Image scaling',
        '将点转换为十字线':
        'Convert points to crosshair',
        '显示标注中心十字':
        'Display shape center cross',
        '中心十字长度':
        'Shape center cross length',
        '更改颜色':
        'Change color',
        '更改选中形状的标注颜色':
        'Change the color of the selected polygon',
        '启用画笔标注（按+/-调整大小）':
        'Enable brush annotation (adjust size with +/-)',
        '填充闭合区域':
        'Fill closed region',
        "常规":
        "Normal",
        "保持上次缩放比例":
        "Keep previous scale",
        "3D":
        "3D",
        "自动缩放":
        "Auto scale",
        "保持缩放比例":
        "Keep scale",
        "蓝色线段标注":
        "Blue line annotation",
        "显示旋转框箭头与角度":
        "Display rotation box arrow and angle",
        "启用滑动标注将禁用画笔标注功能，两者互斥":
        "Enabling slide annotation will disable brush annotation and they are mutually exclusive",
        "滑动标注距离":
        "Slide annotation distance",
        "启用后，将高亮标注线段为蓝色":
        "Enabled, the highlighted annotation line will be blue",
        "启用后，闭合区域内部将被填充，否则仅保留轮廓":
        "Enabled, the closed region will be filled, otherwise only the outline will be retained",
        "画笔大小":
        "Brush size",
        "启用后，将点转换为十字线":
        "Enabled, the points will be converted to crosshair",
        "启用后，将点转换为十字线":
        "Enabled, the points will be converted to crosshair",
        "启用后，在标注中心显示十字点":
        "Enabled, draw a cross at the center of each shape",
        'AI多边形点数简化设置':
        'AI polygon simplify epsilon setting',
        '简化程度说明：':
        'Simplification degree description:',
        '0.001: 轻微简化':
        '0.001: Mild simplification',
        '0.005: 默认简化':
        '0.005: Default simplification',
        '0.01: 较多简化':
        '0.01: Significant simplification',
        '0.05: 大量简化':
        '0.05: Substantial simplification',
        '0.1: 极度简化':
        '0.1: Extreme simplification',
        '使用Bbox进行自动标注':
        'Use Bbox for auto annotation',
        '请输入需要自动标注的类别':
        'Please enter the categories to be automatically annotated',
        '不同类别的重叠框都保留':
        'Keep overlapping boxes of different classes',
        '不同类别的重叠框都保留提示':
        'When auto labeling finds overlapping boxes:\nOff: only the highest-scoring box is kept.\nOn: boxes of different classes are all kept; overlapping boxes of the same class still keep only one.',
        
        # ======界面风格======
        '界面风格(UI Theme)':
        'UI Theme',
        '界面风格':
        'UI Theme',
        '新版UI（现代）':
        'Modern UI',
        '原版UI（原生）':
        'Original UI (Native)',
        '已切换为新版界面':
        'Switched to Modern UI',
        '已切换为原生界面':
        'Switched to Native UI',
        '停靠':
        'Dock',
        '浮动':
        'Float',
        
        # ======其他功能======
        '属性':
        'Attributes',
        '标注':
        'Annotation',
        '全选多边形':
        'Select All Polygons',
        '自动标注(L)':
        'Auto Label (L)',
        '逆时针旋转':
        'Rotate Counterclockwise',
        '顺时针旋转':
        'Rotate Clockwise',
        '编辑和绘制状态切换':
        'Toggle Edit/Draw Mode',
        '请先选中一个标注':
        'Please select an annotation first',
        '分割更新失败':
        'Segmentation update failed',
        
        # ======错误提示======
        '错误':
        'Error',
        '类别名称不能是 Python 关键字：{}':
        'Category name cannot be a Python keyword: {}',
        '以下类别名称是 Python 关键字，无法保存：{}':
        'The following category names are Python keywords and cannot be saved: {}',
        '请检查图片文件是否存在，是否是 ': 'Check if the Image exist, make sure it is the type of ',
        ' 类型，标注文件是否正确': ', make sure the raw json data is correct',

        # ======其他处理======

        # ======国际化审计补充（2026-09-19）======
        '语言设置':
        'Language Setting',
        '语言已更改，请重启软件以应用修改。':
        'Language changed. Please restart the software to apply the modification.',
        '加载标签失败':
        'Failed to load labels',
        '请检查标签文件是否正确,当前标签文件: {filename}':
        'Please check whether the label file is correct. Current label file: {filename}',
        '请先打开一张图片':
        'Please open an image first.',
        '搜索文件名':
        'Search file names',
        '关闭':
        'Close',
        '3D视图':
        '3D View',
        'setting dock':
        'Settings',
        '请输入需要自动标注的类别，多个类别用,或，隔开':
        'Enter the categories to be automatically annotated, separated by "," or "，"',
        '显卡驱动版本过低, 当前版本：{version}，请升级显卡驱动版本至562以上，以支持GPU加速AI标注。':
        'GPU driver version too low. Current version: {version}. Please upgrade the GPU driver to 562 or later to enable GPU-accelerated AI annotation.',
        '宽度:':
        'Width:',
        '高度:':
        'Height:',
        '面积:':
        'Area:',

        # ======缺陷巡检 / 断点续标======
        '类别':
        'Category',
        '全部 ({count})':
        'All ({count})',
        '上一个缺陷 (Alt+← / Alt+A)':
        'Previous defect (Alt+Left / Alt+A)',
        '下一个缺陷 (Alt+→ / Alt+D)':
        'Next defect (Alt+Right / Alt+D)',
        '上一个缺陷':
        'Previous defect',
        '下一个缺陷':
        'Next defect',
        '按类别筛选当前图片的缺陷；选中后自动定位到该类第一个缺陷':
        "Filter the current image's defects by category. Selecting a category jumps to its first defect.",
        '点击缺陷可放大定位；Alt+←/→ 或 Alt+A/D 逐个切换，到首尾自动翻图':
        'Click a defect to zoom to it. Alt+Left/Right or Alt+A/D steps through defects and automatically moves to the adjacent image at either end.',
        '自动定位':
        'Auto locate',
        '跳转到缺陷时自动放大并居中显示；标签名称过大时按 C 隐藏':
        'Zoom in and center the canvas when jumping to a defect. Press C to hide oversized label names.',
        '已经是最后一张图片':
        'Already at the last image',
        '已经是第一张图片':
        'Already at the first image',
        '下一张':
        'next',
        '上一张':
        'previous',
        '「{name}」图片没有标注':
        'The {name} image has no annotations.',
        '「{name}」图片没有『{category}』缺陷':
        "The {name} image has no defects of category '{category}'.",
        '已恢复上次标注位置: {name}':
        'Restored last position: {name}',
        '已恢复上次标注位置':
        'Restored last annotated image',
        '继续查看: {name}':
        'Continuing from: {name}',
        '从第一张开始':
        'Start from First Image',
        '回到当前文件夹的第一张图片':
        'Go back to the first image in the current folder.',
    },
    'zh-Hans': {
        'ai processing...': 'ai分析中...',
        'ai process done': 'ai分析完成',
        'setting dock': '设置面板',

        # 其他设置
        'display shape label': '显示标签名称',
        'shape label font size': '标签字体大小',
        'shape label position': '标签显示位置',
        'center': '中心',
        'top_left': '左上角',
        'bottom_right': '右下角',
        'convert img to gray': '将标注图片转换为灰度图',
        'dim background for focus': '背景压暗',
        '压暗底图以突出标注，绘制和编辑不受影响':
        '压暗底图以突出标注，绘制和编辑不受影响',
        'keep prev scale': '图片缩放',
        'points to crosshair': '将点转换为十字线',
        'display shape center cross': '显示标注中心十字',
        'shape center cross length': '中心十字长度',
        '复制多边形跟随鼠标': '复制多边形跟随鼠标',
        'select all on image switch': '切换图片自动全选',
        '切换到下一张图片后，自动选中该图片的全部标注，等同于 Ctrl+A':
        '切换到下一张图片后，自动选中该图片的全部标注，等同于 Ctrl+A',
        'change color': '更改颜色',
        'change the color of the selected polygon': '更改选中形状的标注颜色',
        'label setting': '标注设置',
        'auto setting': '自动标注设置',
        'other setting': '其他设置',
        'display setting': '显示设置',
        'label display': '标签显示',
        'image display': '图像显示',
        'auxiliary display': '辅助标记',
        'draw and edit': '绘制与编辑',
        'ai and auto setting': 'AI 与自动标注',
        'slide label': '滑动标注多边形',
        'slide distance': '滑动标注距离',
        'brush enabled': '启用画笔标注（按+/-调整大小）',
        'fill closed region': '填充闭合区域',
        'brush size': '画笔大小',
        'Flags': '文本标记',
        'Add Text Flag': '添加文本标记',
        'Please enter the text flag': '请输入文本标记',
        'open next image': '下一幅',
        'open previous image': '上一幅',
        'highlight start point': '高亮起始点',
        'ai polygon simplify epsilon': 'AI多边形简化参数设置',
        'copy images': '复制图片',

        # 项目类型
        'project setting': '项目设置',
        'project type': '项目类型',
        'normal': '常规',
        '3D': '3D',

        # 系统设置
        'System Setting': '系统设置',
        '系统设置(Setting)': '系统设置(Setting)',
        'Language': '语言',
        '语言(Language)': '语言(Language)',
        'Font Size': '字体大小',
        
        # 界面风格
        'UI Theme': '界面风格',
        'Modern UI': '新版UI（现代）',
        'Original UI (Native)': '原版UI（原生）',
        'Switched to Modern UI': '已切换为新版界面',
        'Switched to Native UI': '已切换为原生界面',
        'Dock': '停靠',
        'Float': '浮动',
        
        # 其他功能
        'Attributes': '属性',
        'Annotation': '标注',
        'Select All Polygons': '全选多边形',
        'Auto Label (L)': '自动标注（L）',
        'Rotate Counterclockwise': '逆时针旋转',
        'Rotate Clockwise': '顺时针旋转',
        'Toggle Edit/Draw Mode': '编辑和绘制状态切换',
        'Please select an annotation first': '请先选中一个标注',
        'Segmentation update failed': '分割更新失败',
        
        # 属性窗口
        'Width:': '宽度:',
        'Height:': '高度:',
        'Area:': '面积:',
        
        # AI标注相关
        'AI Prompt': 'AI提示',
        'e.g., dog,cat,bird': '例如：狗、猫、鸟',
        'Submit': '提交',
        'Score Threshold': '分数阈值',
        'IoU Threshold': 'IoU阈值',
        'AI Mask Model': 'AI掩膜模型',
        
        # 错误提示
        'Error': '错误',
        'Category name cannot be a Python keyword: {}': '类别名称不能是 Python 关键字：{}',
        'The following category names are Python keywords and cannot be saved: {}': '以下类别名称是 Python 关键字，无法保存：{}',
    },
    'zh-Hant': {
        # ======選單列======
        'ai processing...': 'AI 分析中...',
        'ai process done': 'AI 分析完成',
        '使用文档': '使用文件',
        '关于': '關於',
        '版本：{version}': '版本：{version}',
        '复制图片': '複製圖片',
        'copy images': '複製圖片',
        '复制': '複製',
        '复制多边形跟随鼠标': '複製多邊形跟隨滑鼠',
        '启用后，粘贴时多边形左上角跟随鼠标，超出图像边界则裁切': '啟用後，貼上時多邊形左上角會跟隨滑鼠，超出影像邊界則自動裁切',
        '切换到下一张图片后，自动选中该图片的全部标注，等同于 Ctrl+A': '切換至下一張圖片後，自動選取該圖片的全部標註，等同於 Ctrl+A',
        '压暗底图以突出标注，绘制和编辑不受影响': '調暗底圖以突顯標註，繪製與編輯不受影響',
        '图像已复制': '影像已複製',
        '多边形已复制': '多邊形已複製',
        '开发者模式': '開發者模式',
        '开发者密码': '開發者密碼',
        '确定': '確定',
        '加载标签文件': '載入標籤檔案',
        '保存标签文件': '儲存標籤檔案',
        '刷新(F5)': '重新整理 (F5)',
        '刷新文件夹': '重新整理資料夾',
        '创建旋转框': '建立旋轉框',
        '开始绘制旋转框 (R)': '開始繪製旋轉框 (R)',
        '创建画笔': '建立畫筆',
        '开始使用画笔绘制': '開始使用畫筆繪製',
        '查看属性': '檢視屬性',
        '系统设置': '系統設定',
        '系统设置(Setting)': '系統設定(Setting)',
        'System Setting': '系統設定',
        '语言(Language)': '語言(Language)',
        '语言': '語言',
        'Language': '語言',
        '简体中文': '簡體中文',
        '简体中文 (Simplified Chinese)': '簡體中文',
        '繁體中文': '繁體中文',
        '英文': '英文',
        '字体大小': '字型大小',
        'Font Size': '字型大小',
        '修复打开方式': '修復開啟方式',
        '使用 LabelmeAI 打开': '使用 LabelmeAI 開啟',
        '当前系统不支持 Windows 右键菜单修复。': '目前系統不支援 Windows 右鍵選單修復。',
        '未找到 Labelme AI.exe，无法修复文件夹右键打开方式。': '找不到 Labelme AI.exe，無法修復資料夾右鍵開啟方式。',
        '写入经典右键菜单失败：{error}': '寫入傳統右鍵選單失敗：{error}',
        '已修复经典右键菜单；未找到 Windows 11 原生菜单组件，请更新到新版 LabelmeAI。': '已修復傳統右鍵選單；找不到 Windows 11 原生選單元件，請更新至新版 LabelmeAI。',
        'Windows 11 原生右键菜单注册超时。': 'Windows 11 原生右鍵選單註冊逾時。',
        'Windows 11 原生右键菜单注册失败：{error}': 'Windows 11 原生右鍵選單註冊失敗：{error}',
        'Windows 11 原生右键菜单注册失败（返回码：{code}）。': 'Windows 11 原生右鍵選單註冊失敗（回傳碼：{code}）。',
        '已修复文件夹右键「使用 LabelmeAI 打开」菜单。': '已修復資料夾右鍵「使用 LabelmeAI 開啟」選單。',
        '修复打开方式失败：{error}': '修復開啟方式失敗：{error}',
        '已切换为 English': '已切換為 English',
        '已切换为 简体中文': '已切換為 簡體中文',
        '已切换为 繁體中文': '已切換為 繁體中文',
        '已设置为': '已設定為',
        '重置所有视图位置': '重設所有檢視位置',
        '重启软件': '重新啟動軟體',
        '是否重启软件以应用修改？': '是否重新啟動軟體以套用變更？',

        # ======工具列======
        '标签文件为空': '標籤檔案為空',
        '该标签文件没有任何标签。': '此標籤檔案沒有任何標籤。',
        '标签加载完成': '標籤載入完成',
        '成功加载 {count} 个新标签。': '成功載入 {count} 個新標籤。',
        '未发现新标签，所有标签已存在。': '未發現新標籤，所有標籤皆已存在。',
        '加载标签文件失败': '載入標籤檔案失敗',
        '存在不合法多边形': '存在無效的多邊形',
        '存在不合法多边形,是否切换图片?': '存在無效的多邊形，是否切換圖片？',
        '获取标签文件失败': '取得標籤檔案失敗',
        '代码不应该运行到这里': '程式不應該執行到這裡',
        '文件大小为0': '檔案大小為 0',
        '选择要加载的标签txt文件': '選擇要載入的標籤 txt 檔案',
        '标签文件 (*.txt)': '標籤檔案 (*.txt)',

        # ===AI 元件 自動標註模組===
        '加载模型': '載入模型',
        '标注所有': '標註全部',
        '选择模型文件': '選擇模型檔案',
        '加载模型失败': '載入模型失敗',
        '加载模型出错(unknow error) 请检查是否开启了代理软件': '載入模型發生錯誤（未知錯誤），請檢查是否開啟了代理軟體',
        '预测失败': '預測失敗',
        '未获取到预测结果': '未取得預測結果',
        '自动标注提示': '自動標註提示',
        '是否覆盖原始标注?': '是否覆蓋原始標註？',
        '自动标注完成': '自動標註完成',
        '自动标注失败': '自動標註失敗',
        '请检查标注结果': '請檢查標註結果',
        '请检查模型文件是否正确': '請檢查模型檔案是否正確',
        '预测完成, 开始自动标注': '預測完成，開始自動標註',
        '请稍等...': '請稍候...',

        # ======檔案樹======
        '展开所有子文件夹': '展開所有子資料夾',
        '输入关键字过滤 - Enter键搜索': '輸入關鍵字篩選 - 按 Enter 鍵搜尋',
        'Enter键搜索': '按 Enter 鍵搜尋',
        '已标注': '已標註',
        '未标注': '未標註',
        '显示已有标注文件(JSON)的图片': '顯示已有標註檔案 (JSON) 的圖片',
        '显示没有标注文件的图片': '顯示沒有標註檔案的圖片',
        '图像筛选': '影像篩選',
        '按标注类别筛选图片': '依標註類別篩選圖片',
        '取消筛选': '取消篩選',
        '应用筛选': '套用篩選',
        '正在统计类别…（已扫描 {count} 张图片）': '正在統計類別…（已掃描 {count} 張圖片）',
        '共 {images} 张图片，{categories} 个类别': '共 {images} 張圖片，{categories} 個類別',
        '（{failed} 个标注文件读取失败）': '（{failed} 個標註檔案讀取失敗）',
        '（{dirs} 个目录无法读取）': '（{dirs} 個資料夾無法讀取）',
        '统计类别失败：{error}': '統計類別失敗：{error}',
        '当前文件夹没有图片': '目前資料夾沒有圖片',
        '请先打开图片文件夹': '請先開啟圖片資料夾',
        '无法读取项目配置': '無法讀取專案設定',
        '{count} 张': '{count} 張',
        '已选类别：{names}': '已選類別：{names}',
        '图像筛选：{summary}': '影像篩選：{summary}',
        '复制文件到剪贴板成功': '已將檔案複製到剪貼簿',
        '已将文件复制到剪贴板': '已將檔案複製到剪貼簿',
        '打开文件': '開啟檔案',
        '打开所在目录': '開啟所在資料夾',
        '复制文件名': '複製檔案名稱',
        '复制路径': '複製路徑',
        '复制文件到剪贴板': '複製檔案到剪貼簿',
        '删除图片及标注': '刪除圖片及標註',
        '确认删除': '確認刪除',
        '你将要删除选中的 {count} 张图片及其标注文件，是否继续？': '您即將刪除選取的 {count} 張圖片及其標註檔案，是否繼續？',
        '二次确认': '再次確認',
        '该操作不可恢复，是否确认删除？': '此操作無法復原，是否確認刪除？',
        '删除完成': '刪除完成',
        '已删除 {count} 张图片。': '已刪除 {count} 張圖片。',
        '删除部分失败': '部分刪除失敗',
        '成功删除 {success} 张，失败 {failed} 张。': '成功刪除 {success} 張，失敗 {failed} 張。',
        '未找到 {text} 文件路径': '找不到 {text} 檔案路徑',
        '读取标注失败': '讀取標註失敗',

        # ======畫布======
        '提示': '提示',
        '请先选中一张图片。': '請先選取一張圖片。',
        '复制成功': '複製成功',
        '图片已复制到剪贴板，可直接粘贴为文件。': '圖片已複製到剪貼簿，可直接貼上為檔案。',
        '复制失败': '複製失敗',
        '请先选中要复制的形状': '請先選取要複製的形狀',
        '已复制 {count} 个形状到剪贴板': '已複製 {count} 個形狀到剪貼簿',
        '粘贴的形状超出当前图像边界，已自动调整': '貼上的形狀超出目前影像邊界，已自動調整',
        '粘贴的形状超出图像边界，已全部裁切': '貼上的形狀完全超出影像邊界，已全部裁切',
        '粘贴成功': '貼上成功',
        '已粘贴 {count} 个形状': '已貼上 {count} 個形狀',
        '剪贴板中没有可粘贴的内容': '剪貼簿中沒有可貼上的內容',
        '粘贴失败': '貼上失敗',
        '无法打开图片，请检查文件是否已损坏': '無法開啟圖片，請檢查檔案是否已損毀',
        'Json 文件数据错误！': 'JSON 檔案資料錯誤！',
        '当前 Json 文件中的 imagePath 与图片路径不一致，请检查！': '目前 JSON 檔案中的 imagePath 與圖片路徑不一致，請檢查！',
        '显示RGB值失败!': '顯示 RGB 值失敗！',
        '请先进行一次标注': '請先進行一次標註',
        '请先进行一次标注后再切换编辑模式': '請先完成一次標註再切換編輯模式',
        '3D 视图提示': '3D 檢視提示',
        '当前图片不是3D数据，无法显示3D视图': '目前圖片不是 3D 資料，無法顯示 3D 檢視',
        '创建文本标记': '建立文字標記',

        # ======右側 dock 模組======
        'Flags': '文字標記',
        'Add Text Flag': '新增文字標記',
        'Please enter the text flag': '請輸入文字標記',
        '删除': '刪除',
        '删除标签': '刪除標籤',
        '是否确定要删除选中的 {count} 个标签？\n注意：这只会从标签列表中删除，不会影响已经标注的形状。': '確定要刪除選取的 {count} 個標籤嗎？\n注意：這只會從標籤清單中移除，不會影響已經標註的形狀。',
        '选择颜色': '選擇顏色',

        # ===標籤/文字標記數量統計===
        '标签/文本标记数量统计': '標籤／文字標記數量統計',
        '统计当前文件夹标签/文本标记总数': '統計目前資料夾標籤／文字標記總數',
        '未检测到有效的图片文件夹，请先导入文件夹。': '未偵測到有效的圖片資料夾，請先匯入資料夾。',
        '未找到任何JSON文件，请先进行标注。': '找不到任何 JSON 檔案，請先進行標註。',
        '找到 {count} 个JSON文件，但未统计到任何标签。': '找到 {count} 個 JSON 檔案，但未統計到任何標籤。',
        '统计结果（共扫描 {count} 个JSON文件）：\n': '統計結果（共掃描 {count} 個 JSON 檔案）：\n',
        '未找到任何标注，请先进行标注。': '找不到任何標註，請先進行標註。',
        '找到 {count} 份标注，但未统计到任何标签或文本标记。': '找到 {count} 份標註，但未統計到任何標籤或文字標記。',
        '统计结果（共扫描 {count} 份标注）：\n': '統計結果（共掃描 {count} 份標註）：\n',
        '\n读取失败: {count} 份标注': '\n讀取失敗：{count} 份標註',
        '读取文件夹标注失败：{error}': '讀取資料夾標註失敗：{error}',
        '\n文本标记统计:\n': '\n文字標記統計：\n',
        '文本标记总数: {count}\n': '文字標記總數：{count}\n',
        '\n标签统计:\n': '\n標籤統計：\n',
        '标签总数: {count}': '標籤總數：{count}',
        '\n\n总数: {count}': '\n\n總數：{count}',
        '当前文件统计结果：\n': '目前檔案統計結果：\n',
        '\n总数: {count}': '\n總數：{count}',
        '\n当前文件暂无标注数据': '\n目前檔案尚無標註資料',

        # ===設定面板===
        'setting dock': '設定面板',
        'project setting': '專案設定',
        'project type': '專案類型',
        'normal': '一般',
        'label setting': '標註設定',
        'auto setting': '自動標註設定',
        'other setting': '其他設定',
        'display setting': '顯示設定',
        'label display': '標籤顯示',
        'image display': '影像顯示',
        'auxiliary display': '輔助標記',
        'draw and edit': '繪製與編輯',
        'ai and auto setting': 'AI 與自動標註',
        '功能互斥': '功能互斥',
        '已禁用画笔标注功能': '已停用畫筆標註功能',
        '画笔功能提示': '畫筆功能提示',
        '画笔标注功能仅在多边形标注模式下可用，将在下次进入多边形模式时自动启用': '畫筆標註功能僅於多邊形標註模式下可用，將於下次進入多邊形模式時自動啟用',
        '已禁用滑动标注功能': '已停用滑動標註功能',
        'display shape label': '顯示標籤名稱',
        '显示标签名称': '顯示標籤名稱',
        'shape label font size': '標籤字型大小',
        '标签字体大小': '標籤字型大小',
        'shape label position': '標籤顯示位置',
        '标签显示位置': '標籤顯示位置',
        'center': '中心',
        '中心': '中心',
        '左上角': '左上角',
        '右下角': '右下角',
        'top_left': '左上角',
        'bottom_right': '右下角',
        'convert img to gray': '將標註圖片轉換為灰階圖',
        '将标注图片转换为灰度图': '將標註圖片轉換為灰階圖',
        'dim background for focus': '背景調暗',
        'keep prev scale': '圖片縮放',
        '图片缩放': '圖片縮放',
        'points to crosshair': '將點轉換為十字線',
        '将点转换为十字线': '將點轉換為十字線',
        'display shape center cross': '顯示標註中心十字',
        '显示标注中心十字': '顯示標註中心十字',
        'shape center cross length': '中心十字長度',
        '中心十字长度': '中心十字長度',
        'select all on image switch': '切換圖片自動全選',
        'change color': '變更顏色',
        '更改颜色': '變更顏色',
        'change the color of the selected polygon': '變更選取形狀的標註顏色',
        '更改选中形状的标注颜色': '變更選取形狀的標註顏色',
        'slide label': '滑動標註多邊形',
        'slide distance': '滑動標註距離',
        'brush enabled': '啟用畫筆標註（按 +/- 調整大小）',
        '启用画笔标注（按+/-调整大小）': '啟用畫筆標註（按 +/- 調整大小）',
        'fill closed region': '填滿閉合區域',
        '填充闭合区域': '填滿閉合區域',
        'brush size': '畫筆大小',
        'open next image': '下一張',
        'open previous image': '上一張',
        'highlight start point': '醒目顯示起始點',
        'ai polygon simplify epsilon': 'AI 多邊形簡化參數設定',
        '常规': '一般',
        '保持上次缩放比例': '維持上次縮放比例',
        '3D': '3D',
        '自动缩放': '自動縮放',
        '保持缩放比例': '維持縮放比例',
        '蓝色线段标注': '藍色線段標註',
        '显示旋转框箭头与角度': '顯示旋轉框箭頭與角度',
        '启用滑动标注将禁用画笔标注功能，两者互斥': '啟用滑動標註將停用畫筆標註功能，兩者互斥',
        '滑动标注距离': '滑動標註距離',
        '启用后，将高亮标注线段为蓝色': '啟用後，會將標註線段醒目顯示為藍色',
        '启用后，闭合区域内部将被填充，否则仅保留轮廓': '啟用後，閉合區域內部將會填滿，否則僅保留輪廓',
        '画笔大小': '畫筆大小',
        '启用后，将点转换为十字线': '啟用後，會將點轉換為十字線',
        '启用后，在标注中心显示十字点': '啟用後，在標註中心顯示十字點',
        'AI多边形点数简化设置': 'AI 多邊形點數簡化設定',
        '简化程度说明：': '簡化程度說明：',
        '0.001: 轻微简化': '0.001：輕微簡化',
        '0.005: 默认简化': '0.005：預設簡化',
        '0.01: 较多简化': '0.01：較多簡化',
        '0.05: 大量简化': '0.05：大量簡化',
        '0.1: 极度简化': '0.1：極度簡化',
        '使用Bbox进行自动标注': '使用 Bbox 進行自動標註',
        '请输入需要自动标注的类别': '請輸入需要自動標註的類別',
        '不同类别的重叠框都保留': '保留不同類別的重疊框',
        '不同类别的重叠框都保留提示': '自動標註發現重疊框時：\n關閉：只保留分數最高的那一個。\n開啟：不同類別的重疊框都會保留，同一類別重疊時仍只保留分數最高的一個。',

        # ======介面風格======
        '界面风格(UI Theme)': '介面風格 (UI Theme)',
        '界面风格': '介面風格',
        'UI Theme': '介面風格',
        '新版UI（现代）': '新版介面（現代）',
        'Modern UI': '新版介面（現代）',
        '原版UI（原生）': '原版介面（原生）',
        'Original UI (Native)': '原版介面（原生）',
        '已切换为新版界面': '已切換為新版介面',
        'Switched to Modern UI': '已切換為新版介面',
        '已切换为原生界面': '已切換為原生介面',
        'Switched to Native UI': '已切換為原生介面',
        '停靠': '停靠',
        'Dock': '停靠',
        '浮动': '浮動',
        'Float': '浮動',

        # ======其他功能======
        '属性': '屬性',
        'Attributes': '屬性',
        '标注': '標註',
        'Annotation': '標註',
        '全选多边形': '全選多邊形',
        'Select All Polygons': '全選多邊形',
        '自动标注(L)': '自動標註 (L)',
        'Auto Label (L)': '自動標註 (L)',
        '逆时针旋转': '逆時針旋轉',
        'Rotate Counterclockwise': '逆時針旋轉',
        '顺时针旋转': '順時針旋轉',
        'Rotate Clockwise': '順時針旋轉',
        '编辑和绘制状态切换': '切換編輯與繪製狀態',
        'Toggle Edit/Draw Mode': '切換編輯與繪製狀態',
        '请先选中一个标注': '請先選取一個標註',
        'Please select an annotation first': '請先選取一個標註',
        '分割更新失败': '分割更新失敗',
        'Segmentation update failed': '分割更新失敗',

        # ======屬性視窗======
        'Width:': '寬度：',
        'Height:': '高度：',
        'Area:': '面積：',
        '宽度:': '寬度：',
        '高度:': '高度：',
        '面积:': '面積：',

        # ======AI 標註相關======
        'AI Prompt': 'AI 提示',
        'e.g., dog,cat,bird': '例如：狗、貓、鳥',
        'Submit': '送出',
        'Score Threshold': '分數閾值',
        'IoU Threshold': 'IoU 閾值',
        'AI Mask Model': 'AI 遮罩模型',

        # ======錯誤提示======
        '错误': '錯誤',
        'Error': '錯誤',
        '类别名称不能是 Python 关键字：{}': '類別名稱不能是 Python 關鍵字：{}',
        'Category name cannot be a Python keyword: {}': '類別名稱不能是 Python 關鍵字：{}',
        '以下类别名称是 Python 关键字，无法保存：{}': '以下類別名稱是 Python 關鍵字，無法儲存：{}',
        'The following category names are Python keywords and cannot be saved: {}': '以下類別名稱是 Python 關鍵字，無法儲存：{}',
        '请检查图片文件是否存在，是否是 ': '請檢查圖片檔案是否存在，是否為 ',
        ' 类型，标注文件是否正确': ' 類型，以及標註檔案是否正確',

        # ======國際化補充======
        '语言设置': '語言設定',
        '语言已更改，请重启软件以应用修改。': '語言已變更，請重新啟動軟體以套用變更。',
        '加载标签失败': '載入標籤失敗',
        '请检查标签文件是否正确,当前标签文件: {filename}': '請檢查標籤檔案是否正確，目前標籤檔案：{filename}',
        '请先打开一张图片': '請先開啟一張圖片',
        '搜索文件名': '搜尋檔案名稱',
        '关闭': '關閉',
        '3D视图': '3D 檢視',
        'setting dock': '設定面板',
        '请输入需要自动标注的类别，多个类别用,或，隔开': '請輸入需要自動標註的類別，多個類別請以 , 或 ， 分隔',
        '显卡驱动版本过低, 当前版本：{version}，请升级显卡驱动版本至562以上，以支持GPU加速AI标注。': '顯示卡驅動程式版本過低，目前版本：{version}，請將顯示卡驅動程式升級至 562 以上，以支援 GPU 加速 AI 標註。',

        # ======缺陷巡檢 / 斷點續標======
        '类别': '類別',
        '全部 ({count})': '全部 ({count})',
        '上一个缺陷 (Alt+← / Alt+A)': '上一個缺陷 (Alt+← / Alt+A)',
        '下一个缺陷 (Alt+→ / Alt+D)': '下一個缺陷 (Alt+→ / Alt+D)',
        '上一个缺陷': '上一個缺陷',
        '下一个缺陷': '下一個缺陷',
        '按类别筛选当前图片的缺陷；选中后自动定位到该类第一个缺陷': '依類別篩選目前圖片的缺陷；選取後將自動定位至該類別的第一個缺陷',
        '点击缺陷可放大定位；Alt+←/→ 或 Alt+A/D 逐个切换，到首尾自动翻图': '點擊缺陷即可放大定位；按 Alt+←/→ 或 Alt+A/D 逐一切換，到達首尾時自動換圖',
        '自动定位': '自動定位',
        '跳转到缺陷时自动放大并居中显示；标签名称过大时按 C 隐藏': '跳轉至缺陷時自動放大並置中顯示；標籤名稱過大時按 C 可隱藏',
        '已经是最后一张图片': '已經是最後一張圖片',
        '已经是第一张图片': '已經是第一張圖片',
        '下一张': '下一張',
        '上一张': '上一張',
        '「{name}」图片没有标注': '「{name}」圖片沒有標註',
        '「{name}」图片没有『{category}』缺陷': '「{name}」圖片沒有『{category}』缺陷',
        '已恢复上次标注位置: {name}': '已還原上次標註位置：{name}',
        '已恢复上次标注位置': '已還原上次標註位置',
        '继续查看: {name}': '繼續檢視：{name}',
        '从第一张开始': '從第一張開始',
        '回到当前文件夹的第一张图片': '回到目前資料夾的第一張圖片',
        '测试': '測試',
    },
}

dlcv_tr = DlcvTranslator()
