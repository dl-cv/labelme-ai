"""把原始灰度映射到画布的显示范围。"""

import numpy as np


def auto_window(image):
    """优先拉伸紧凑的工件主峰；没有明显主峰时使用前景百分位。"""
    counts = np.bincount(image.ravel(), minlength=np.iinfo(image.dtype).max + 1)
    foreground = counts.copy()
    foreground[foreground > image.size * 0.1] = 0
    if not foreground.any():
        foreground = counts
    cumulative = foreground.cumsum()
    total = cumulative[-1]
    high = int(np.searchsorted(cumulative, total * 0.995))
    # 百分位会把工件边缘的长尾也纳入窗口，窄灰度细节仍几乎不可见。
    # 在去除平坦背景后的直方图中找显著主峰，不把某批图的灰度值写死。
    occupied = np.flatnonzero(foreground)
    start, end = int(occupied[0]), int(occupied[-1]) + 1
    bins = min(1024, end - start)
    histogram, edges = np.histogram(
        np.arange(start, end), bins=bins, range=(start, end),
        weights=foreground[start:end],
    )
    smooth = np.convolve(histogram, np.array([1, 4, 6, 4, 1]) / 16, mode="same")
    peak = int(smooth.argmax())
    if bins >= 16 and smooth[peak] > smooth.mean() * 5:
        left = right = peak
        threshold = smooth[peak] * 0.2
        while left > 0 and smooth[left - 1] >= threshold:
            left -= 1
        while right < bins - 1 and smooth[right + 1] >= threshold:
            right += 1
        if 2 <= right - left + 1 < bins / 2:
            high = int(np.ceil(edges[right + 1]))
    # 黑场取排除背景后的真实最小值，不加偏移，也不裁掉低分位像素。
    low = start
    if low >= high:
        low = min(low, np.iinfo(image.dtype).max - 1)
        high = low + 1
    return int(low), int(high)


def window_to_uint8(image, minimum, maximum):
    if maximum <= minimum:
        raise ValueError("显示最大值必须大于最小值")
    # 查找表避免在每次拖动时分配全尺寸浮点图，也避免 uint16 减法溢出。
    levels = np.arange(np.iinfo(image.dtype).max + 1, dtype=np.float64)
    table = np.clip((levels - minimum) * (255.0 / (maximum - minimum)), 0, 255)
    return table.astype(np.uint8)[image]
