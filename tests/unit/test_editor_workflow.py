import os
from pathlib import Path
import subprocess
import sys

import pytest

from src.core.services.editor_draft import EditorDraft
from src.core.services.note_export import COFFEE_BODY, COFFEE_TITLE


def test_failed_draft_replacement_preserves_previous_text_and_pages(tmp_path, monkeypatch):
    monkeypatch.setenv("XHS_DATA_DIR", str(tmp_path))
    draft = EditorDraft()
    data = dict(title="原题", body="原文", source="素材", kind="layout")
    page = tmp_path / "cover.png"
    page.write_bytes(b"first")
    draft.save(data, [page])
    page.write_bytes(b"second")
    with pytest.raises(OSError):
        draft.save(dict(data, title="更新"), [page, tmp_path / "missing.png"])
    recovered = EditorDraft().read()
    assert recovered["title"] == "原题"
    assert Path(recovered["images"][0]).read_bytes() == b"first"


def test_draft_history_auto_archive_dedup_cap_and_restore(tmp_path, monkeypatch):
    monkeypatch.setenv("XHS_DATA_DIR", str(tmp_path))
    draft = EditorDraft()

    # Empty drafts and unmodified built-in coffee sample must NOT clutter history
    draft.save(dict(title="", body="", source="", kind="layout"), [])
    assert draft.archive_current("空白") is None
    draft.save(
        dict(title=COFFEE_TITLE, body=COFFEE_BODY, source="", kind="photo", sample_photo=True),
        [],
    )
    assert draft.archive_current("样例") is None
    assert draft.list_history() == []

    # Save first real draft with a rendered page & photo, archive it, and check deduplication
    cover_one = tmp_path / "p1.png"
    photo_one = tmp_path / "ph1.jpg"
    cover_one.write_bytes(b"cover-bytes-1")
    photo_one.write_bytes(b"photo-bytes-1")
    stored_photos = draft.save(
        dict(title="第一篇草稿", body="第一篇正文", topics="#测试", source="原始素材", kind="photo"),
        [cover_one],
        [str(photo_one)],
    )
    snap_1 = draft.archive_current("新建前")
    assert snap_1 is not None
    assert draft.archive_current("重复点击") == snap_1
    assert len(draft.list_history()) == 1

    # Clear current draft (which unlinks self.root/page-* and photo-*), verifying snapshot retains its own copies
    draft.save(dict(title="", body="", source="", kind="layout"), [], [])
    assert EditorDraft().read()["title"] == ""
    assert not Path(stored_photos[0]).exists()

    # Push 16 distinct drafts to verify ring-buffer cap (15 items)
    ids = [snap_1]
    for idx in range(2, 18):
        draft.save(dict(title=f"草稿-{idx:02d}", body=f"正文-{idx:02d}", source="", kind="layout"), [])
        ids.append(draft.archive_current("批量", max_items=15))
    history = draft.list_history()
    assert len(history) == 15
    assert history[0]["title"] == "草稿-17"
    assert all(item["id"] != snap_1 for item in history)  # Oldest (#1 and #2) pruned

    # Re-archive a draft with media, overwrite current with active work, then restore oldest surviving item
    draft.save(
        dict(title="带图草稿", body="有配图也有成品页", topics="#图文", source="", kind="photo"),
        [cover_one],
        [str(photo_one)],
    )
    media_snap = draft.archive_current("导入前", max_items=15)
    draft.save(dict(title="正在写的新稿", body="还没写完的内容", source="", kind="layout"), [])

    restored = draft.restore_snapshot(media_snap)
    assert restored["title"] == "带图草稿"
    assert restored["topics"] == "#图文"
    assert len(restored["images"]) == 1 and Path(restored["images"][0]).read_bytes() == b"cover-bytes-1"
    assert len(restored["photos"]) == 1 and Path(restored["photos"][0]).read_bytes() == b"photo-bytes-1"
    # And the active work ("正在写的新稿") was safely auto-archived before restoring!
    assert draft.list_history()[0]["title"] == "正在写的新稿"
    assert draft.list_history()[0]["reason"] == "恢复前"


def test_reopen_and_export_without_browser_or_model(tmp_path):
    env = dict(os.environ, HOME=str(tmp_path), USERPROFILE=str(tmp_path),
               QT_QPA_PLATFORM="offscreen", XHS_DATA_DIR=str(tmp_path / "data"),
               XHS_APP_DATA_DIR=str(tmp_path / "data"))
    script = r"""
import os, sys
from pathlib import Path
from unittest.mock import patch
sys.modules["playwright"] = None
from PIL import Image
from PyQt5.QtWidgets import QApplication, QFileDialog, QMessageBox
from PyQt5.QtGui import QDesktopServices
from PyQt5.QtTest import QTest
from PyQt5.QtCore import QPoint
from main import XiaohongshuUI
from src.core.processor.img import ImageProcessorThread
from src.core.pages.data_center_page import HotspotFetchThread
from src.core.services.editor_draft import EditorDraft

app = QApplication([])
root = Path(os.environ["XHS_DATA_DIR"])
with patch.object(QMessageBox, "warning", return_value=QMessageBox.Ok) as warnings, \
     patch.object(QMessageBox, "question", return_value=QMessageBox.Yes), \
     patch.object(HotspotFetchThread, "start") as fetch, \
     patch("requests.sessions.Session.request", side_effect=RuntimeError("offline")) as network, \
     patch.object(QFileDialog, "getExistingDirectory", return_value=str(root)), \
     patch.object(QDesktopServices, "openUrl", return_value=True):
    window = XiaohongshuUI()
    try:
        window.resize(820, 540)
        window.show()
        home = window.home_page
        window.data_center_page.auto_check.setChecked(False)
        QTest.qWait(950)
        assert not fetch.called
        assert window.width() == 820 and window.height() == 540
        for button in (home.export_btn, home.history_btn, home.schedule_btn, home.import_tab, home.assist, home.fill_btn):
            assert button.isVisible()
            assert window.rect().contains(button.mapTo(window, button.rect().bottomRight()))
        home.import_tab.click()
        app.processEvents()
        for button in (home.export_btn, home.history_btn, home.schedule_btn, home.generate_btn):
            assert button.isVisible()
            assert window.rect().contains(button.mapTo(window, button.rect().bottomRight()))
        home.header_input.setText("春天的苏州")
        home.input_text.setPlainText("在平江路看柳树。")
        with patch("src.core.processor.content.llm_service.is_model_configured", return_value=(False,"offline")):
            home.generate_btn.click()
            for _ in range(300):
                QTest.qWait(40)
                if not home.busy() and home.images:
                    break
        before = [Path(p).read_bytes() for p in home.images]
        assert len(before) >= 2
        home.title_input.setText("冬天的哈尔滨")
        QTest.qWait(800)
        assert EditorDraft().read()["title"] == "冬天的哈尔滨"
        home.subtitle_input.setPlainText("我在松花江边看冰。")
    finally:
        window.close()
        app.processEvents()
    window = XiaohongshuUI()
    try:
        home = window.home_page
        assert home.text_pair() == ("冬天的哈尔滨", "我在松花江边看冰。")
        assert home.input_text.toPlainText() == "在平江路看柳树。"
        assert len(home.images) == len(before)
        home.export_btn.click()
        folder, = root.glob("笔记_*")
        assert (folder/"笔记.txt").read_text(encoding="utf-8") == "冬天的哈尔滨\n\n我在松花江边看冰。\n"
        pages = sorted(p for p in folder.iterdir() if p.suffix != ".txt")
        assert len(pages) >= 2
        assert all(p.read_bytes() != old for p,old in zip(pages, before))
        assert home.rendered == home.text_pair()
        previous = list(home.images)
        window.cover_page.on_template_chosen({"id":"showcase_checklist_lemon","display":"柠檬清单"})
        assert home.images != previous and home.rendered == home.text_pair()
        home.title_input.setText("不可使用旧图")
        with patch("src.core.services.note_export.render_edited_note", side_effect=ValueError("render failed")):
            home.export_btn.click()
        assert len(list(root.glob("笔记_*"))) == 1
        assert warnings.call_count == 1
        dirs = []
        for color in ("red", "blue"):
            image = root / (color + ".png")
            Image.new("RGB",(100,100),color).save(image)
            worker = ImageProcessorThread(str(image),[])
            output, _ = worker.process_image(str(image),"封面图")
            dirs.append(Path(output))
        assert dirs[0] != dirs[1] and dirs[0].is_relative_to(root)
        assert Image.open(dirs[0]).getpixel((0,0)) == (255,0,0)
        home.new_note()
        assert not home.images and not home.export_btn.isEnabled() and not home.fill_btn.isEnabled()
        assert EditorDraft().read()["title"] == ""
        assert EditorDraft().list_history()[0]["title"] == "不可使用旧图"
        from src.core.pages.platform_draft_dialog import PlatformDraftDialog
        article = "这是我在公众号写的一篇长文。\n\n" * 90 + "留到最后的结尾。"
        url = "https://mp.weixin.qq.com/s/first?from=sharing&key=secret"
        home.handle_wechat_import_finished(dict(title="来自公众号", content=article, url=url))
        home.flush_draft()
        assert EditorDraft().read()["body"] == article
        assert EditorDraft().read()["article_url"] == url.split("?")[0]
        assert home.text_pair() == ("来自公众号", article)
        home.handle_wechat_import_finished(dict(title="无法读取", content="", url=""))
        assert home.text_pair() == ("来自公众号", article)
        opened = []
        with patch.object(PlatformDraftDialog, "exec", lambda dialog: opened.append(dialog)):
            home.fill_btn.click()
            app.processEvents()
            menu = app.activePopupWidget()
            action = menu.actions()[0]
            assert action.text() == "一稿三发"
            menu.close()
            action.trigger()
            dialog, = opened
            assert dialog.tabs.currentIndex() == dialog.XHS and len(dialog.xhs.toPlainText()) <= 1000
            assert dialog.zh.toPlainText() == article
            assert dialog.x.toPlainText().endswith("/s/first")
            with patch("src.core.pages.platform_draft_dialog.open_note_fill") as fill:
                dialog.fill_xhs.click()
                assert fill.call_args.args[1].images
                assert home.text_pair() == ("来自公众号", article) and not home.images
        home.new_note()
        assert not home.article_url and not EditorDraft().read()["article_url"]
        snap_wechat = EditorDraft().list_history()[0]["id"]
        assert EditorDraft().list_history()[0]["title"] == "来自公众号"
        assert home.restore_history_snapshot(snap_wechat)
        assert home.title_input.text() == "来自公众号"
        assert not network.called
    finally:
        window.close()
        app.processEvents()
"""
    result = subprocess.run([sys.executable, "-c", script], cwd=Path(__file__).resolve().parents[2],
                            capture_output=True, text=True, env=env, timeout=60)
    assert result.returncode == 0, result.stdout + result.stderr


def test_native_photo_studio_and_navigation(tmp_path):
    env = dict(os.environ, HOME=str(tmp_path), USERPROFILE=str(tmp_path),
               QT_QPA_PLATFORM="offscreen", XHS_DATA_DIR=str(tmp_path / "data"),
               XHS_APP_DATA_DIR=str(tmp_path / "data"))
    script = r"""
from pathlib import Path
import os
from unittest.mock import patch
from PIL import Image
from PyQt5.QtWidgets import QApplication, QFileDialog, QLabel, QMessageBox
from PyQt5.QtTest import QTest
from main import XiaohongshuUI
from src.version import BRAND_NAME, DISPLAY_NAME
from src.core.pages.data_center_page import HotspotFetchThread
from src.core.services.photo_layout import body_lines
from src.core.services.editor_draft import EditorDraft

app = QApplication([])
root = Path(os.environ["XHS_DATA_DIR"])
with patch("requests.sessions.Session.request", side_effect=AssertionError("offline")) as network, \
     patch.object(HotspotFetchThread, "start"), \
     patch.object(QMessageBox, "warning", return_value=QMessageBox.Ok) as warnings, \
     patch.object(QMessageBox, "question", return_value=QMessageBox.Yes):
    w = XiaohongshuUI()
    try:
        w.resize(820, 540)
        w.show()
        h = w.home_page
        assert DISPLAY_NAME in w.windowTitle() and not w.windowIcon().isNull()
        assert h.bar.findChild(QLabel, "brand").text() == BRAND_NAME
        assert not h.bar.findChild(QLabel, "logo").pixmap().isNull()
        w.data_center_page.auto_check.setChecked(False)
        h.sample_btn.click()
        app.processEvents()
        assert len(h.images) == 2 and h.photos and h.photo_style == 0
        assert h.topics.text() in h.text_pair()[1]
        for i in (2, 3, 4, 5, 1, 0):
            w.sidebar_buttons[i].click()
            app.processEvents()
            assert w.stack.currentIndex() == (1 if i == 5 else i)
            assert w.sidebar_buttons[i].isChecked()
            if i in (5, 1):
                assert w.backend_config_page.tabs.currentIndex() == (0 if i == 5 else 1)
            assert w.size().width() == 820 and w.size().height() == 540
        seen = set()
        for i, button in enumerate(h.templates.choices):
            button.click()
            assert h.photo_style == i and button.isChecked()
            with Image.open(h.images[0]) as cover:
                assert cover.size == (1080, 1440)
                seen.add(cover.getpixel((4,4)))
        assert len(seen) == 5
        h.phone_btn.click()
        assert h.social_title.text() == h.title_input.text()
        h.next_btn.click()
        assert h.current_image_index == 1
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(root/"body.png"), "")):
            h.single_btn.click()
        assert (root/"body.png").read_bytes() == Path(h.images[1]).read_bytes()
        h.new_note()
        assert not h.photos and not h.topics.text()
        img = root / "first.png"
        second = root / "second.png"
        Image.new("RGB", (100,150), "red").save(img)
        Image.new("RGB", (100,150), "blue").save(second)
        h.add_photos([str(img), str(second)])
        h.title_input.setText("假日")
        h.subtitle_input.setPlainText("一行文字")
        h.topics.setText("#假日")
        QTest.qWait(850)
        assert h.rendered == h.text_pair()
        h.set_photos(h.photos[::-1], style=2)
        assert h.flush_draft()
        img.unlink()
        second.unlink()
        assert not warnings.called, warnings.call_args_list
    finally:
        w.close()
        app.processEvents()
    w = XiaohongshuUI()
    try:
        h = w.home_page
        assert h.photo_style == 2 and h.topics.text() == "#假日"
        assert h.text_pair() == ("假日", "一行文字\n\n#假日")
        assert [Image.open(x).getpixel((0,0)) for x in h.photos] == [(0,0,255), (255,0,0)]
        content = "一段很长的中文🌸" * 60
        assert "".join(body_lines(content)) == content
        h.subtitle_input.setPlainText(content)
        assert h.ensure_current() and len(h.images) > 2
        assert not network.called and not warnings.called
    finally:
        w.close()
        app.processEvents()
"""
    result = subprocess.run([sys.executable, "-c", script], cwd=Path(__file__).resolve().parents[2],
                            capture_output=True, text=True, env=env, timeout=60)
    assert result.returncode == 0, result.stdout + result.stderr
