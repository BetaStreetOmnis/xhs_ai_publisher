import os
from pathlib import Path
import subprocess
import sys

import pytest

from src.core.services.platform_draft import export_platform_draft, x_parts


def test_estimated_length_and_readable_splits():
    assert x_parts("ABC咖啡👩‍💻") == [("ABC咖啡👩‍💻", 9)]
    assert len(x_parts("画"*140)) == 1
    assert len(x_parts("画"*141)) == 2
    link = "https://example.test/" + "p"*400
    assert x_parts(link) == [(link, 23)]
    body = "想去看看。" * 24 + "\n\n" + link + "\n\n" + "这天，☕️喝凉了。" * 60
    parts = x_parts(body)
    assert "".join(piece for piece, _ in parts) == body
    assert all(0 < weight <= 280 for _, weight in parts)
    assert any(link in piece for piece, _ in parts)


def test_platform_files_and_no_partial_exports(tmp_path):
    a, b = tmp_path / "a.jpg", tmp_path / "b.png"
    a.write_bytes(b"first")
    b.write_bytes(b"second")
    body = "图文正文\n\n第二段。"
    dest = export_platform_draft(tmp_path, "知乎", "文章标题", body, [b, a])
    assert (dest / "知乎文章.md").read_text(encoding="utf-8") == f"# 文章标题\n\n{body}\n"
    assert (dest / "配图-01.png").read_bytes() == b"second"
    assert (dest / "配图-02.jpg").read_bytes() == b"first"
    thread = export_platform_draft(tmp_path, "X", "", body * 50)
    assert "".join(p.read_text(encoding="utf-8") for p in sorted(thread.glob("X-*.txt"))) == body * 50
    before = set(tmp_path.iterdir())
    with pytest.raises(OSError):
        export_platform_draft(tmp_path, "知乎", "文章标题", body, [a, tmp_path / "gone"])
    assert before == set(tmp_path.iterdir())


def test_platform_ui_and_photo_composition(tmp_path):
    script = r"""
from pathlib import Path
from unittest.mock import patch
from PyQt5.QtWidgets import QApplication, QWidget, QLineEdit, QTextEdit, QFileDialog, QMessageBox
from PyQt5.QtGui import QDesktopServices, QImage
from src.core.pages.platform_draft_dialog import PlatformDraftDialog
from src.core.services.photo_layout import SAMPLE, title_lines, font, body_pages, render_photos, cover, photo
from src.core.services.platform_draft import ZHIHU_WRITE, X_COMPOSE, x_parts
import os

app = QApplication([])
root = Path(os.environ["HOME"])
assert title_lines('画完拉花，咖啡凉了', font(148, 'serif', True), 936) == ['画完拉花，', '咖啡凉了']
rows = list(body_pages(('落日🌅\n\n'*20).strip()))
assert all(lines and lines[0] and lines[-1] for lines in rows)
assert ''.join(''.join(page) for page in rows) == '落日🌅'*20
home = QWidget()
home.photos = [SAMPLE]
home.title_input = QLineEdit('原来的标题')
home.subtitle_input = QTextEdit('这是原文')
home.images = render_photos(root, 0, '原来的标题', '这是原文', home.photos, topics='#话题')
cover_img, body_img = map(QImage, home.images)
assert cover_img.size().width() == 1080 and body_img.size().height() == 1440
render_photos(root, 0, '更换标题', '这是原文', home.photos, topics='#另一个话题')
assert body_img == QImage(home.images[1]) and cover_img != QImage(home.images[0])
try:
    cover(0, '标题'*200, photo(SAMPLE))
except ValueError:
    pass
else:
    raise AssertionError('unreadably long title')
with patch.object(QDesktopServices, 'openUrl', return_value=True) as opened, \
     patch.object(QFileDialog, 'getExistingDirectory', return_value=str(root)), \
     patch.object(QMessageBox, 'question', return_value=QMessageBox.Yes):
    dialog = PlatformDraftDialog(home)
    dialog.show()
    dialog.zh.setPlainText('知乎的正文')
    dialog.copy_body.trigger()
    assert app.clipboard().text() == '知乎的正文'
    with patch("src.core.pages.platform_draft_dialog.open_note_fill") as fill:
        dialog.fill_zhihu.click()
        parent, note, site = fill.call_args.args
        assert parent == dialog and site == "zhihu" and note.images == (SAMPLE,)
        assert (note.title, note.body) == ("原来的标题", "知乎的正文")
        dialog.source.setCurrentIndex(dialog.source.findData("none"))
        dialog.fill_zhihu.click()
        assert not fill.call_args.args[1].images
        dialog.source.setCurrentIndex(dialog.source.findData("pages"))
        home.ensure_current = lambda: False
        dialog.fill_zhihu.click()
        assert fill.call_count == 2
        home.ensure_current = lambda: True
        dialog.fill_zhihu.click()
        assert fill.call_args.args[1].images == tuple(home.images)
        dialog.source.setCurrentIndex(0)
        dialog.title.clear()
        assert not dialog.fill_zhihu.isEnabled()
        dialog.title.setText('原来的标题')
    dialog.tabs.setCurrentIndex(dialog.X)
    assert not dialog.fill_zhihu.isVisible()
    assert dialog.x.toPlainText() == '原来的标题\n\n这是原文'
    dialog.x.setPlainText('打算分条发。'*60)
    assert not opened.called
    dialog.next.click()
    dialog.copy_body.trigger()
    assert dialog.position == 1 and app.clipboard().text() == dialog.parts[1][0]
    dialog.tabs.setCurrentIndex(dialog.ZHIHU)
    assert not dialog.next.isVisible()
    dialog.tabs.setCurrentIndex(dialog.X)
    assert dialog.position == 1
    dialog.send_x.trigger()
    assert opened.call_args.args[0].toString() == X_COMPOSE
    dialog.tabs.setCurrentIndex(dialog.ZHIHU)
    dialog.open_site.trigger()
    assert opened.call_args.args[0].toString() == ZHIHU_WRITE
    dialog.export()
    folder, = root.glob('知乎_*')
    assert (folder / '配图-01.jpg').read_bytes() == Path(SAMPLE).read_bytes()
    assert '知乎的正文' in (folder / '知乎文章.md').read_text(encoding='utf-8')
    assert home.subtitle_input.toPlainText() == '这是原文'
    dialog.close()
    home.kind = 'original'
    home.topics = QLineEdit('#自己的话题')
    home.article_url = 'https://mp.weixin.qq.com/s/aB_123-4?from=chat&key=secret'
    long_body = '上个周末，去旧书店找一本绝版的画册。\n\n' * 89 + '原文最后一句。'
    home.subtitle_input.setPlainText(long_body)
    home.title_input.setText('我沿着江边走了一下午，终于找到了小时候读过的那本书')
    home.photos = []
    dialog = PlatformDraftDialog(home, PlatformDraftDialog.XHS)
    dialog.show()
    assert dialog.excerpt and len(dialog.xhs_title.text()) <= 20
    assert len(dialog.xhs.toPlainText()) <= 1000 and dialog.xhs.toPlainText().endswith('#自己的话题')
    assert dialog.zh.toPlainText() == long_body
    assert len(x_parts(dialog.x.toPlainText())) == 1
    assert dialog.x.toPlainText().endswith('/s/aB_123-4')
    dialog.xhs_title.setText("江边的旧书店")
    with patch("src.core.pages.platform_draft_dialog.open_note_fill") as fill:
        dialog.fill_xhs.click()
        parent, note, site = fill.call_args.args
        assert parent == dialog and site == 'xhs' and note.title == '江边的旧书店'
        assert note.images == tuple(home.images)
        dialog.tabs.setCurrentIndex(dialog.ZHIHU)
        dialog.source.setCurrentIndex(dialog.source.findData("none"))
        dialog.fill_zhihu.click()
        assert fill.call_args.args[1].body == long_body and not fill.call_args.args[1].images
        dialog.tabs.setCurrentIndex(dialog.X)
        dialog.change_x.trigger()
        assert dialog.x.toPlainText().endswith(long_body) and len(dialog.parts)>1
        dialog.change_x.trigger()
        assert len(dialog.parts) == 1
        dialog.send_x.trigger()
        assert app.clipboard().text() == dialog.x.toPlainText()
        assert opened.call_args.args[0].toString() == X_COMPOSE
        assert fill.call_count == 2
    dialog.export_all()
    folder, = root.glob('一稿三发_*')
    assert (folder/'小红书'/'小红书笔记.txt').read_text().startswith('江边的旧书店')
    assert (folder/'小红书'/'配图-01.png').is_file()
    assert not list((folder/'知乎').glob('配图*'))
    assert (folder/'知乎'/'知乎文章.md').read_text().endswith(long_body+'\n')
    assert (folder/'X'/'X-01.txt').read_text() == dialog.x.toPlainText()
    assert home.subtitle_input.toPlainText() == long_body
    dialog.close()
"""
    env = dict(os.environ, HOME=str(tmp_path), USERPROFILE=str(tmp_path), QT_QPA_PLATFORM="offscreen",
               XHS_DATA_DIR=str(tmp_path / "data"))
    result = subprocess.run([sys.executable, "-c", script], env=env, capture_output=True,
                            cwd=Path(__file__).resolve().parents[2], text=True, timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr


def test_wechat_source_and_excerpt_boundaries(tmp_path):
    from src.core.services.platform_draft import public_article_url, x_share_text, xhs_draft, export_all_drafts

    base = "https://mp.weixin.qq.com/s/a_bc-123"
    assert public_article_url(base + "?key=private#wechat_redirect") == base
    for url in ["https://mp.weixin.qq.com.invalid/s/ok", "https://example.com/s/abc", "https://mp.weixin.qq.com/s?key=private"]:
        assert not public_article_url(url)
        assert not x_share_text("文章", "正文", url)
    query = "https://mp.weixin.qq.com/s?__biz=abc&mid=123&idx=1&sn=def"
    assert public_article_url(query + "&pass_ticket=secret") == query
    for text in ["中文" * 500, "a" * 1800, "👨‍👩‍👧‍👦" * 300, "第一段。\n\n" * 600]:
        share = x_share_text("文章", text, base)
        assert share.endswith(base) and len(x_parts(share)) == 1
        title, excerpt = xhs_draft("标题" * 22, text)
        assert len(title) <= 20 and len(excerpt) <= 1000
        assert text.startswith(excerpt.rstrip("…"))
    drafts = {"小红书": ("笔记", "正文", ()), "知乎": ("文章", "正文", (tmp_path/"missing.jpg",)), "X": ("", "正文", ())}
    with pytest.raises(OSError):
        export_all_drafts(tmp_path, drafts)
    assert not list(tmp_path.iterdir())


def test_import_ignores_footer_after_unclosed_image_and_break():
    from src.core.importers.wechat_article import _WechatContentParser

    parser = _WechatContentParser()
    parser.feed('<div id="js_content"><p>第一段<br>第二段<img data-src="a"></p><img src="b"/></div>'
                '<div>相关阅读<img src="c"></div>')
    assert "".join(parser.text_parts).strip() == "第一段\n第二段"
    assert parser.image_urls == ["a", "b"]
