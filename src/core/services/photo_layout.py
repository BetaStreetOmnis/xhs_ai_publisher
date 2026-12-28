"""Local photo layouts. The picker and exported covers share the same 1080 x 1440 canvas."""
from functools import lru_cache
from pathlib import Path

from PyQt5.QtCore import QPointF, QRectF, Qt, QTextBoundaryFinder
from PyQt5.QtGui import (QColor, QFont, QFontDatabase, QFontMetrics, QImage, QImageReader,
                         QLinearGradient, QPainter, QPainterPath, QTextLayout, QTextOption)

from src.core.services.note_export import ASSETS

STYLES = ("摄影画报", "奶油杂志", "橙色手账", "极简留白", "午夜画刊")
PHOTO_LAYOUT_VERSION = 2
SAMPLE = str(ASSETS / "samples/coffee.jpg")
CREAM, INK, WHITE, NIGHT = "#fbf4e9", "#2d2928", "#fffdf8", "#28262b"


@lru_cache(maxsize=1)
def families():
    # The native path may contain characters outside the Windows system code page.
    font_id = QFontDatabase.addApplicationFontFromData((ASSETS / "fonts/NotoSansSC.ttf").read_bytes())
    bundled = QFontDatabase.applicationFontFamilies(font_id)
    available = set(QFontDatabase().families())
    fallback = bundled[0] if bundled else QFont().defaultFamily()

    def choose(*names):
        return next((n for n in names if n in available), fallback)

    return {"serif": choose("Songti SC", "STSong", "SimSun", "宋体", "新宋体", "Noto Serif CJK SC"),
            "latin": choose("Georgia", "Times New Roman", "DejaVu Serif"),
            "sans": choose("PingFang SC", "Microsoft YaHei", "微软雅黑", "Microsoft YaHei UI", "Noto Sans SC", "Noto Sans CJK SC")}


def font(size, family="sans", bold=False):
    f = QFont(families()[family])
    f.setPixelSize(size)
    f.setBold(bold)
    f.setItalic(family == "latin")
    return f


def photo(path, limit=2160):
    reader = QImageReader(str(path))
    reader.setAutoTransform(True)
    size = reader.size()
    if size.isValid() and max(size.width(), size.height()) > limit:
        reader.setScaledSize(size.scaled(limit, limit, Qt.KeepAspectRatio))
    result = reader.read()
    if result.isNull():
        raise ValueError(f"无法读取图片「{Path(path).name}」，请重新选择。")
    return result


def crop(p, img, x, y, w, h, anchor=0.5):
    scale = max(w / img.width(), h / img.height())
    sw, sh = w / scale, h / scale
    p.drawImage(QRectF(x, y, w, h), img, QRectF((img.width()-sw)*anchor, (img.height()-sh)/2, sw, sh))


def text(p, value, x, y, size, color, family="sans", bold=False, width=940, right=False):
    p.save()
    p.setPen(QColor(color))
    p.setFont(font(size, family, bold))
    length = max(1, p.fontMetrics().horizontalAdvance(value))
    p.translate(x - min(width, length) if right else x, y)
    p.scale(min(1, width / length), 1)
    p.drawText(0, 0, value)
    p.restore()


def title_lines(title, face, width):
    """Choose a natural two-line break before reducing the type size."""
    value = title.strip() or "未命名笔记"
    metrics = QFontMetrics(face)
    if metrics.horizontalAdvance(value) <= width:
        return [value]
    # Use Qt's grapheme boundaries so a line never begins inside an emoji.
    if len(value) > 80:
        raise ValueError("标题太长，封面放不下。请把详细内容移到正文。")
    raw = value.encode("utf-16-le")
    cursor = QTextBoundaryFinder(QTextBoundaryFinder.Grapheme, value)
    choices = []
    while 0 < (offset := cursor.toNextBoundary()) < len(raw) // 2:
        left = raw[:offset*2].decode("utf-16-le").rstrip()
        right = raw[offset*2:].decode("utf-16-le").lstrip()
        if not left or not right or left.endswith("\u200d") or right.startswith("\u200d"):
            continue
        a, b = map(metrics.horizontalAdvance, (left, right))
        penalty = 0
        if right[0] in "。，、；：！？…,.!?)]》」”）" or left[-1] in "《（「“([":
            penalty += width
        if left[-1].isascii() and left[-1].isalnum() and right[0].isascii() and right[0].isalnum():
            penalty += width // 3
        if left[-1] in "，。、！？：,!?" or left+" "+right == value:
            penalty -= face.pixelSize()
        choices.append((max(a, b) + penalty, left, right))
    return list(min(choices)[1:]) if choices else [value]


def headline(p, title, x, center_y, size, color, family="serif", width=936, centered=False):
    face = font(size, family, True)
    lines = title_lines(title, face, width)
    longest = max(QFontMetrics(face).horizontalAdvance(line) for line in lines)
    actual_size = min(size, int(size * width / max(1, longest)))
    if actual_size < 42:
        raise ValueError("标题太长，缩小后看不清。请缩短封面标题。")
    face.setPixelSize(actual_size)
    metrics = QFontMetrics(face)
    step = face.pixelSize() * 1.24
    p.setPen(QColor(color))
    p.setFont(face)
    for i, line in enumerate(lines):
        bounds = metrics.tightBoundingRect(line)
        y = center_y + (i - (len(lines)-1)/2) * step - bounds.center().y()
        left = x + (width - metrics.horizontalAdvance(line))/2 if centered else x
        p.drawText(QPointF(left, y), line)


def cover(style, title, img, sample=False, count=2, width=1080):
    page = QImage(width, width*4//3, QImage.Format_RGB32)
    page.fill(QColor([CREAM, "#f5edda", "#c74823", WHITE, NIGHT][style]))
    p = QPainter(page)
    p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
    p.scale(width/1080, width/1080)
    try:
        if style == 0:
            crop(p, img, 0, 0, 1080, 1440, .31 if sample else .5)
            shade = QLinearGradient(0, 560, 0, 1440)
            for stop, alpha in [(0, 0), (.3, 64), (.55, 169), (1, 202)]:
                shade.setColorAt(stop, QColor(22, 16, 8, alpha))
            p.fillRect(0, 560, 1080, 880, shade)
            headline(p, title, 70, 1146, 148, "#fff9e9")
        elif style == 1:
            headline(p, title, 64, 261, 120, "#61351e", width=952, centered=True)
            crop(p, img, 60, 516, 960, 861)
        elif style == 2:
            p.save()
            p.translate(540, 493)
            p.rotate(-3)
            p.fillRect(-447, -396, 894, 804, QColor("#fff9ec"))
            crop(p, img, -425, -374, 850, 740)
            p.restore()
            headline(p, title, 71, 1172, 134, "#fff8e9", "sans")
        elif style == 3:
            crop(p, img, 52, 52, 976, 875)
            headline(p, title, 76, 1177, 100, INK, "sans", width=928)
        else:
            circle = QPainterPath()
            circle.addEllipse(90, 75, 900, 900)
            p.save()
            p.setClipPath(circle)
            crop(p, img, 90, 75, 900, 900)
            p.restore()
            headline(p, title, 68, 1188, 118, "#ffe1b9", width=944, centered=True)
    finally:
        p.end()
    return page


def body_lines(body):
    # QTextLayout offsets refer to UTF-16, not Python code points.
    option = QTextOption()
    option.setWrapMode(QTextOption.WrapAtWordBoundaryOrAnywhere)
    for paragraph in body.strip().split("\n"):
        if not paragraph.strip():
            yield ""
            continue
        layout = QTextLayout(paragraph, font(47))
        layout.setTextOption(option)
        raw = paragraph.encode("utf-16-le")
        layout.beginLayout()
        while True:
            line = layout.createLine()
            if not line.isValid():
                break
            line.setLineWidth(908)
            start = line.textStart() * 2
            yield raw[start:start + line.textLength()*2].decode("utf-16-le")
        layout.endLayout()


def body_pages(body, limit=13):
    rows = []
    for row in body_lines(body):
        if row or (rows and rows[-1]):
            rows.append(row)
    while rows:
        stop = min(limit, len(rows))
        if stop < len(rows):
            # Prefer a complete paragraph. Never strand a single line on the next page.
            if len(rows) - stop == 1:
                stop -= 1
            for cut in range(stop, limit // 2, -1):
                if not rows[cut]:
                    stop = cut
                    break
        chunk, rows = rows[:stop], rows[stop:]
        while rows and not rows[0]:
            rows.pop(0)
        if chunk and not chunk[-1]:
            chunk.pop()
        if chunk:
            yield chunk


def render_photos(directory, style, title, body, photos, sample=False, topics=""):
    """Keep hashtags in the editable caption. Leave photo-only pages clean."""
    first = photo(photos[0])
    chunks = list(body_pages(body))
    count = max(1 + len(chunks), len(photos))
    output = []

    def save(page):
        path = Path(directory) / f"{len(output)+1:02d}.png"
        if not page.save(str(path), "PNG"):
            raise OSError("无法保存排版图片，请检查磁盘空间。")
        output.append(str(path))

    save(cover(style, title, first, sample, count))
    fg = "#fff3de" if style == 4 else INK
    for i in range(count-1):
        rows = chunks[i] if i < len(chunks) else []
        img = photo(photos[i+1]) if i+1 < len(photos) else None
        page = QImage(1080, 1440, QImage.Format_RGB32)
        page.fill(QColor([CREAM, "#f5edda", "#fff1dc", WHITE, NIGHT][style]))
        p = QPainter(page)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        try:
            if not rows:
                crop(p, img, 0, 0, 1080, 1440)
            else:
                height = sum(76 if line else 40 for line in rows)
                if img is None and i == 0 and height <= 680:
                    img = first
                if img is not None:
                    bottom = 1260 - height
                    if style == 0:
                        crop(p, img, 0, 0, 1080, bottom)
                    else:
                        crop(p, img, 74, 74, 932, bottom-74)
                    y = bottom + 121
                else:
                    y = 110 + max(0, (1150-height)//2)
                for line in rows:
                    if line:
                        text(p, line, 84, y, 47, fg, width=912)
                    y += 76 if line else 40
                if count > 2:
                    text(p, f"{i+2} / {count}", 995, 1370, 29, fg, right=True)
        finally:
            p.end()
        save(page)
    return output
