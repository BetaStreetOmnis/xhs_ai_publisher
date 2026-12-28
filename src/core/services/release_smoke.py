"""Check bundled fonts, writing rules and rendered templates without publishing."""

import json
import sys
from pathlib import Path
import tempfile

from PIL import Image, ImageFont

from src.core.services.marketing_poster_layout import render_marketing
from src.core.services.poster_catalog import LAYOUT_TEMPLATES
from src.core.services.system_image_template_service import SystemImageTemplateService
from src.version import __version__


def check_first_note_export(window_class, destination):
    from unittest.mock import patch
    from PyQt5.QtWidgets import QApplication, QFileDialog, QMessageBox, QPushButton
    from PyQt5.QtGui import QDesktopServices

    app = QApplication.instance() or QApplication([])
    window = window_class()
    try:
        home = window.home_page
        with patch.object(QMessageBox, "warning", side_effect=RuntimeError("Sample rendering failed")):
            window.findChild(QPushButton, "coffee_sample").click()
        if len(home.images) < 2:
            raise RuntimeError("The coffee sample did not render")
        before = [Path(path).read_bytes() for path in home.images]
        title, body = "周末的咖啡", "我把靠窗那一桌画进了本子。"
        home.topics.clear()
        home.title_input.setText(title)
        home.subtitle_input.setPlainText(body)
        with patch.object(QFileDialog, "getExistingDirectory", return_value=str(destination)), \
             patch.object(QDesktopServices, "openUrl", return_value=True):
            window.findChild(QPushButton, "preview_btn").click()
        folder, = destination.glob("笔记_*")
        if (folder / "笔记.txt").read_text(encoding="utf-8") != f"{title}\n\n{body}\n":
            raise RuntimeError("Edited text was not exported")
        images = sorted(folder.glob("*.png"))
        if len(images) != 2 or len(before) != 2:
            raise RuntimeError(f"Unexpected page count before={len(before)} exported={len(images)}")
        for page, old in zip(images, before):
            if page.read_bytes() == old:
                from PyQt5.QtGui import QFontMetrics
                from src.core.services.photo_layout import families, font
                face = QFontMetrics(font(42))
                raise RuntimeError(
                    f"Unchanged page {page.name}, fonts={families()}, "
                    f"Chinese glyph={face.inFont('春')}, advance={face.horizontalAdvance('周末的咖啡')}, "
                    f"rendered={home.rendered == home.text_pair()}"
                )
        for page in images:
            with Image.open(page) as image:
                if image.size != (1080, 1440):
                    raise RuntimeError(f"Invalid exported image dimensions: {page.name}")
    finally:
        window.close()
        app.processEvents()


def run_release_smoke(window_class) -> None:
    if "__compiled__" in globals() or getattr(sys, "frozen", False):
        # Start only the packaged driver, with no browser, account or network.
        from playwright.sync_api import sync_playwright
        with sync_playwright() as playwright:
            if playwright.chromium.name != "chromium":
                raise RuntimeError("Desktop form driver unavailable")
    root = Path(__file__).resolve().parents[3]
    font_path = root / "assets/fonts/NotoSansSC.ttf"
    rules = root / "templates/writing/humanizer-chinese.md"
    if not rules.is_file() or rules.stat().st_size < 1000:
        raise RuntimeError("Bundled Chinese writing rules are missing")

    def font_factory(_family, _style, size):
        return ImageFont.truetype(str(font_path), size)

    # Load the variable font now, so missing fonts cannot silently fall back.
    font_factory("chinese", "regular", 30)
    service = SystemImageTemplateService()
    templates = service.list_showcase_templates()
    if len(templates) != 13:
        raise RuntimeError(f"Expected 13 bundled templates, got {len(templates)}")

    rendered = []
    with tempfile.TemporaryDirectory(prefix="xhs-release-smoke-") as directory:
        check_first_note_export(window_class, Path(directory))
        for layout, _label in LAYOUT_TEMPLATES.values():
            pages = render_marketing({
                "poster_layout": layout, "title": "新版排版检查",
                "pages": [{"title": "本地预览", "body": "保留自己的文字和图片。发布前由作者核对。"}],
            }, Path(directory) / layout, font_factory)
            if len(pages) < 2:
                raise RuntimeError(f"Missing content pages for {layout}")
            for page in pages:
                with Image.open(page["image_path"]) as image:
                    if image.size != (1080, 1440):
                        raise RuntimeError(f"Invalid output dimensions for {layout}")
            rendered.append(layout)

    print(json.dumps({"version": __version__, "templates": len(templates),
                      "rendered_layouts": rendered, "edited_note_export": "ok", "status": "ok"}, ensure_ascii=False))
