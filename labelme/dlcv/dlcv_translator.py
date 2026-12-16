import os
from pathlib import Path


SIMPLIFIED_CHINESE_TAG = "zh-Hans"
TRADITIONAL_CHINESE_TAG = "zh-Hant"
ENGLISH_TAG = "en"
JAPANESE_TAG = "ja"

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


class DlcvTranslator:
    lang = None

    def __call__(self, *args, **kwargs):
        if self.lang is None:
            self.__lazy_init()
            print(f'@@@当前语言设置为: {self.lang}')
        text = args[0]
        return tr_map.get(self.lang, {}).get(text, text)

    def set_lang(self, lang):
        self.lang = ENGLISH_TAG if _canonicalize_language(lang) == ENGLISH_TAG else SIMPLIFIED_CHINESE_TAG

    def save_lang(self, lang):
        tag = ENGLISH_TAG if _canonicalize_language(lang) == ENGLISH_TAG else SIMPLIFIED_CHINESE_TAG
        _write_language(tag)

    def get_lang(self):
        return self.lang

    def __lazy_init(self):
        """从 DLCV 公共语言文件初始化界面语言。"""
        from labelme.dlcv.store import STORE

        self.lang = ENGLISH_TAG if _read_language() == ENGLISH_TAG else SIMPLIFIED_CHINESE_TAG

        # 加载翻译数据
        if STORE.q_translator and self.lang == SIMPLIFIED_CHINESE_TAG:
            from labelme.translate.zh_CN import translate_data
            STORE.q_translator.loadFromData(translate_data)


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
        '语言(Language)':
        'Language',
        '语言':
        'Language',
        '简体中文':
        'Simplified Chinese',
        '简体中文 (Simplified Chinese)':
        'Simplified Chinese',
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
        'Language': '语言',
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
}

dlcv_tr = DlcvTranslator()
