"""Native 3:4 layouts for a verified pair of measured results. Keep original charts intact."""
from pathlib import Path

from PyQt5.QtCore import QRectF
from PyQt5.QtGui import QColor, QImage, QPainter

from src.core.services.article_adaptation import _fmt_num
from src.core.services.photo_layout import photo, text


PAPER = "#FAF7F0"
INK = "#123D40"
RUST = "#AE462A"


def _page(path, draw):
    page = QImage(1080, 1440, QImage.Format_RGB32)
    page.fill(QColor(PAPER))
    painter = QPainter(page)
    try:
        painter.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        draw(painter)
    finally:
        painter.end()
    if not page.save(str(path), "PNG"):
        raise OSError("无法保存图文，请检查磁盘空间。")
    return str(path)


def _place(p, src, top, height, margin=0):
    image = photo(src)
    scale = min((1080-2*margin)/image.width(), height/image.height())
    w, h = image.width()*scale, image.height()*scale
    p.drawImage(QRectF((1080-w)/2, top+(height-h)/2, w, h), image)


def _folio(p, title, index):
    text(p, title.split("：")[0], 65, 88, 34, INK, bold=True, width=760)
    text(p, index, 1014, 88, 32, INK, "latin", width=142, right=True)
    p.fillRect(65, 118, 950, 2, QColor(INK))


def render_comparison(directory, article, adaptation):
    pair = adaptation.comparison
    chart = adaptation.chart
    if not pair or not chart:
        return ()
    artwork = next((path for path in article.images if path not in
                    {src for src, _ in adaptation.figures}), "")
    folder = Path(directory)

    def cover(p):
        _folio(p, article.title, "01 / 02")
        top_title = f"{pair.total} {pair.unit}{pair.subject}" if pair.total > 0 else f"{pair.subject}实测对比"
        gap_prefix = "只差" if pair.total > 0 else "相差"
        text(p, top_title, 62, 254, 93, INK, "serif", True)
        text(p, f"{gap_prefix} {pair.gap_str} {pair.unit}", 55, 435, 166, RUST, "serif", True)
        if artwork:
            _place(p, artwork, 490, 460)
        else:
            _place(p, chart, 475, 480, 65)
        text(p, pair.condition, 65, 1028, 32, INK)
        text(p, pair.metric_label, 1014, 1028, 32, INK, width=300, right=True)
        for i, (name, count) in enumerate(((pair.first, pair.a), (pair.second, pair.b))):
            y = 1060 + 148*i
            p.fillRect(65, y, 950, 2, QColor("#b5c4bb"))
            text(p, name, 65, y+95, 53, INK, bold=True, width=635)
            text(p, _fmt_num(count), 1014, y+104, 92, INK, "serif", True, width=285, right=True)

    def result(p):
        _folio(p, article.title, "02 / 02")
        label = next((caption for path, caption in adaptation.figures if path == chart), "")
        title, _, note = label.partition("（")
        text(p, title, 62, 270, 69, INK, "serif", True, width=950)
        _place(p, chart, 340, 716, 18)
        p.fillRect(65, 1130, 950, 2, QColor(INK))
        default_footer = f"样本量 {pair.total} {pair.unit}" if pair.total > 0 else f"{pair.condition} · {pair.metric_label}"
        footer = note.rstrip("）") or default_footer
        lines = adaptation.calibration or [s.strip() for s in footer.split("，", 1)]
        for i, line in enumerate(lines):
            text(p, line, 65, 1240+i*75, 50, RUST if i==0 else INK, bold=True, width=950)

    return (_page(folder/"comparison.png", cover), _page(folder/"chart.png", result))
