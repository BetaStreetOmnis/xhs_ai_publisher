"""Exercise the link shortcut with an actual Qt event loop and local network fixtures."""
import os
from pathlib import Path
import subprocess
import sys


def test_link_to_three_drafts_and_manual_completion(tmp_path):
    script = r'''
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from unittest.mock import Mock, patch

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QDesktopServices
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication, QMessageBox

from main import XiaohongshuUI
from src.core.pages.platform_draft_dialog import Handoff, PlatformDraftDialog
from src.core.services.photo_layout import SAMPLE

app = QApplication([])
window = XiaohongshuUI()
window.resize(820, 540)
window.show()
home = window.home_page
app.processEvents()
assert home.wechat_share_btn.isVisible() and not home.wechat_import_btn.isVisible()
assert window.width() == 820 and window.height() == 540
home.title_input.setText("工作笔记")
assert not home.article_bar.isVisible()
home.subtitle_input.setPlainText("请保留这篇")
home.topics.setText("#旧话题")
home.import_tab.click()
home.input_text.setPlainText("原素材")
before = home.text_pair()
url = "https://mp.weixin.qq.com/s/A-b123"
photo = "https://images.example.test/cover.jpg"
body = "这周和朋友去了书店。很久没见面了，一聊就是一个下午。"*52
html = '<h1 id="activity-name">老友与书店</h1><div id="js_content"><p>'+body+'</p><img data-src="'+photo+'"><p>读到最后。</p></div>'
calls = []

def fake(url_arg, **kwargs):
    calls.append(url_arg)
    response = Mock(status_code=200, encoding="utf-8")
    if url_arg == url:
        response.text = html
    elif url_arg == photo:
        response.content = Path(SAMPLE).read_bytes()
    else:
        raise AssertionError(url_arg)
    return response

def wait_import():
    for _ in range(500):
        QTest.qWait(20)
        if home.wechat_share_btn.isEnabled() and not home.busy():
            return
    raise AssertionError("import did not finish")

seen = []
def review(dialog):
    seen.append((dialog.article, dialog.selected_images(), dialog.zh.toPlainText(), dialog.x.toPlainText()))
    return 0

with patch("requests.get",side_effect=fake), patch.object(PlatformDraftDialog,"exec",review), \
        patch.object(QDesktopServices, "openUrl", return_value=True) as web, \
        patch("src.core.pages.platform_draft_dialog.open_note_fill") as fill:
    home.wechat_url_input.setText("https://mp.weixin.qq.com.example.org/s/bad")
    home.wechat_share_btn.click()
    assert not calls and not seen
    home.wechat_url_input.setText(url+"?key=private&from=share")
    QTest.keyClick(home.wechat_url_input, Qt.Key_Return)
    home.wechat_share_btn.click()
    wait_import()
    assert calls == [url,photo] and len(seen) == 1, (calls,len(seen))
    article, images, zh, x = seen[0]
    assert article.title == "老友与书店" and zh.endswith("读到最后。") and len(zh)>1000
    assert len(images)==1 and Path(images[0]).read_bytes() == Path(SAMPLE).read_bytes()
    assert x.endswith(url) and "private" not in x
    assert not web.called and not fill.called
    assert home.text_pair() == before and not home.images and home.input_text.toPlainText()=="原素材"

    dialog = PlatformDraftDialog(home, PlatformDraftDialog.XHS,article=article)
    dialog.show()
    assert "旧话题" not in dialog.xhs.toPlainText()
    assert not dialog.mark_sent.isVisible() and dialog.fill_xhs.isVisible()
    assert dialog.copy_body in dialog.menu.actions()
    fill.return_value = None
    dialog.fill_xhs.click()
    assert dialog.fill_xhs.isVisible() and not dialog.mark_sent.isVisible()
    fill.reset_mock()
    fill.return_value = Handoff.FILLED
    dialog.fill_xhs.click()
    assert not dialog.fill_xhs.isVisible() and dialog.mark_sent.isVisible()
    assert not dialog.done and fill.call_args.args[2]=="xhs"
    assert fill.call_args.args[1].images == images
    dialog.mark_sent.click()
    assert dialog.tabs.currentIndex()==dialog.ZHIHU and dialog.done=={dialog.XHS}
    fill.return_value = Handoff.MARKED_BY_AUTHOR
    dialog.fill_zhihu.click()
    assert fill.call_args.args[2]=="zhihu" and fill.call_args.args[1].body==zh
    assert fill.call_count==2 and not web.called
    assert dialog.tabs.currentIndex()==dialog.X and len(dialog.done)==2
    dialog.x.setPlainText("今晚的书店 & 笔记 + #读书\n"+url+"?a=3&b=4")
    dialog.prefill_x.click()
    target = urlsplit(bytes(web.call_args.args[0].toEncoded()).decode("ascii"))
    assert target.netloc=="x.com" and target.path=="/intent/tweet"
    assert parse_qs(target.query)=={"text":[dialog.x.toPlainText()]}
    assert len(dialog.done)==2
    dialog.mark_sent.click()
    assert len(dialog.done)==3 and not dialog.prefill_x.isEnabled()
    dialog.tabs.setCurrentIndex(dialog.XHS)
    assert dialog.xhs.isReadOnly() and not dialog.fill_xhs.isEnabled()
    dialog.fill_xhs.click()
    assert fill.call_count==2
    dialog.mark_sent.click()
    assert len(dialog.done)==2 and dialog.fill_xhs.isEnabled() and not dialog.xhs.isReadOnly()
    with patch.object(QMessageBox, "question",return_value=QMessageBox.Yes):
        dialog.close()

    with patch("src.core.processor.img.ImageProcessorThread.process_image",return_value=(None,None)), \
         patch.object(QMessageBox, "question",return_value=QMessageBox.No):
        home.wechat_share_btn.click()
        wait_import()
        assert len(seen)==1 and not home.pending_article
    with patch("src.core.processor.img.ImageProcessorThread.process_image",return_value=(None,None)), \
         patch.object(QMessageBox, "question",return_value=QMessageBox.Yes), \
         patch("src.core.pages.platform_draft_dialog.render_edited_note",return_value=[SAMPLE]):
        home.wechat_share_btn.click()
        wait_import()
        assert len(seen)==2 and seen[-1][0].images == ()
    html = "<html>请完成验证</html>"
    home.wechat_share_btn.click()
    wait_import()
    assert len(seen)==2 and not home.pending_article
    assert home.text_pair()==before and not home.images
    assert web.call_count==1 and fill.call_count==2
    # A second article has its own sample size, model names, chart and scores.
    html = ('<h1 id="activity-name">工单分类复测</h1><div id="js_content">'
            '<p>我们复核了 500 条工单，测了两款模型。</p>'
            '<p>默认设置下，Cat-2 答对 408 条，准确率 81.6%；Dog-3 答对 410 条，准确率 82%。两款模型。</p>'
            '<img data-src="'+photo+'"><p>准确率对比</p></div>')
    def compare(d):
        from PyQt5.QtGui import QImage
        d.show()
        paths = d.selected_images()
        assert len(paths)==2 and all(QImage(f).height()==1440 for f in paths)
        assert "500条工单" in d.xhs_title.text() and "2条" in d.xhs_title.text()
        assert d.preview_images.isVisible()
        d.tabs.setCurrentIndex(d.ZHIHU)
        assert d.selected_images()==d.article.images
        d.tabs.setCurrentIndex(d.X)
        assert "410" in d.x.toPlainText() and "408" in d.x.toPlainText()
        d.copy_image.trigger()
        assert not app.clipboard().pixmap().isNull()
        assert not d.done
        return 0
    with patch.object(PlatformDraftDialog, "exec", compare):
        home.wechat_share_btn.click()
        wait_import()
    assert web.call_count==1 and fill.call_count==2
    html = '<h1 id="activity-name">无图稿</h1><div id="js_content"><p>无图正文</p></div>'
    with patch("src.core.pages.platform_draft_dialog.render_edited_note",return_value=[SAMPLE]):
        home.wechat_share_btn.click()
        wait_import()
    assert len(seen)==3 and seen[-1][0].body == "无图正文" and home.text_pair()==before
    home.wechat_url_input.setText(url)
    home.wechat_import_btn.click()
    wait_import()
    assert home.text_pair()==("无图稿","无图正文") and len(seen)==3
window.close()
'''
    env = dict(os.environ, HOME=str(tmp_path), USERPROFILE=str(tmp_path), QT_QPA_PLATFORM="offscreen",
               XHS_DATA_DIR=str(tmp_path / "data"), XHS_APP_DATA_DIR=str(tmp_path / "data"))
    result = subprocess.run([sys.executable, "-c", script], cwd=Path(__file__).resolve().parents[2],
                            env=env, text=True, capture_output=True, timeout=60)
    assert result.returncode == 0, result.stdout + result.stderr
