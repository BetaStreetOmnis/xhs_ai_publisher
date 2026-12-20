"""Desktop-only preparation and confirmation, with no Playwright or account required."""
from pathlib import Path
import os
import subprocess
import sys

from PIL import Image
import pytest

from src.core.services.desktop_fill import FillStopped, Note, creator_path, EDITOR_PATH, EDITOR_URL


def test_only_creator_https_editor_matches():
    assert creator_path(EDITOR_URL) == EDITOR_PATH
    for url in ("http://creator.xiaohongshu.com/publish/publish",
                "https://creator.xiaohongshu.com.example.org/publish/publish",
                "https://creator.xiaohongshu.com@example.org/publish/publish",
                "https://creator.xiaohongshu.com/login"):
        assert creator_path(url) != EDITOR_PATH


@pytest.mark.parametrize("title,body,count", [
    (" ", "正文", 1), ("标题", "", 1), ("长"*21, "正文", 1),
    ("标题", "字"*1001, 1), ("标题", "正文", 0), ("标题", "正文", 19),
])
def test_invalid_note_is_not_truncated_or_uploaded(title, body, count):
    with pytest.raises(FillStopped):
        Note(title, body, ("invalid",)*count).validate()


def test_validate_every_page_before_transfer(tmp_path):
    first = str(tmp_path/"第一页.png")
    Image.new("RGB", (10, 10)).save(first)
    Note("标题", "正文", (first,)).validate()
    with pytest.raises(FillStopped, match="第 2 张"):
        Note("标题", "正文", (first, str(tmp_path/"missing.png"))).validate()


def test_desktop_confirmation_is_single_use_and_cancel_sends_nothing(tmp_path):
    script = r"""
import sys
from unittest.mock import patch
from pathlib import Path
from PyQt5.QtWidgets import QApplication, QWidget, QMessageBox
from PyQt5.QtTest import QTest
from PyQt5.QtCore import QTimer
from src.core.pages import desktop_fill_dialog as ui
from src.core.services.photo_layout import SAMPLE

app = QApplication([])
home = QWidget()
home.images = [SAMPLE]
home.text_pair = lambda: ("面包店", "今天的早餐\n#日常")
home.ensure_current = lambda: True
calls = []

def dry_run(worker):
    worker.ready.emit()
    while not worker.isInterruptionRequested():
        if worker.confirmed.is_set():
            assert Path(worker.note.images[0]).read_bytes() == Path(SAMPLE).read_bytes()
            calls.append(worker.note)
            worker.filled.emit(1)
            return
        worker.msleep(10)

def respond():
    dialog = app.activeModalWidget()
    if dialog and dialog.open_button.isVisible():
        assert not dialog.worker.isRunning() and not dialog.remember.isChecked()
        assert not dialog.confirm.isEnabled()
        dialog.open_button.click()
    if not dialog or not dialog.confirm.isEnabled():
        QTimer.singleShot(15, respond)
    elif approved:
        dialog.confirm.click()
        dialog.confirm.click()
    else:
        dialog.reject()

with patch.object(ui.FillWorker, "run", dry_run):
    for approved in (False, True):
        QTimer.singleShot(20, respond)
        ui.open_desktop_fill(home)
        assert len(calls) == int(approved)
assert calls[0].body == home.text_pair()[1]
assert not Path(calls[0].images[0]).exists()
assert Path(SAMPLE).is_file()

def guided_worker(worker):
    worker.ready.emit()
    while not worker.isInterruptionRequested():
        if worker.confirmed.is_set():
            worker.filled.emit(1)
            break
        worker.msleep(10)
    while not worker.isInterruptionRequested():
        worker.msleep(10)

def guide():
    dialog = app.activeModalWidget()
    if dialog is None:
        QTimer.singleShot(10, guide)
        return
    assert dialog.open_button.isHidden() and dialog.worker.remember
    if dialog.finish_button.isVisible():
        if mode == "marked":
            dialog.finish_button.click()
        else:
            dialog.exit_button.click()
        return
    if dialog.confirm.isVisible() and dialog.confirm.isEnabled():
        if mode == "cancelled":
            dialog.reject()
            return
        dialog.confirm.click()
    QTimer.singleShot(10, guide)

with patch.object(ui.FillWorker, "run", guided_worker), patch.object(QMessageBox, "question", return_value=QMessageBox.Yes):
    for mode, expected in (("cancelled", None), ("closed", ui.Handoff.FILLED), ("marked", ui.Handoff.MARKED_BY_AUTHOR)):
        QTimer.singleShot(10, guide)
        outcome = ui.open_note_fill(home, ui.Note("标题", "正文", (SAMPLE,)), "zhihu", remember=True)
        assert outcome is expected
from src.core.services.runtime_paths import get_data_dir
profile = get_data_dir() / "creator-browser"
(profile / "msedge").mkdir(parents=True)
(profile / "channel").write_text("msedge")
draft = get_data_dir() / "editor" / "current.json"
draft.parent.mkdir()
draft.write_text("unchanged")
dialog = ui.DesktopFillDialog(home, calls[0])
assert dialog.remember.isChecked()
zh = ui.DesktopFillDialog(home, calls[0], "zhihu")
assert not zh.remember.isChecked() and "知乎" in zh.windowTitle()
zh.close()
zh_profile = get_data_dir() / "zhihu-browser"
(zh_profile / "msedge").mkdir(parents=True)
(zh_profile / "channel").write_text("msedge")
assert ui.has_creator_profile("zhihu")
with patch.object(QMessageBox, "question", return_value=QMessageBox.Yes):
    assert ui.clear_saved_login(home, "zhihu")
assert not ui.has_creator_profile("zhihu") and ui.has_creator_profile()
dialog.remember.setChecked(False)
assert "临时" in dialog.status.text() and ui.has_creator_profile()
with patch.object(QMessageBox, "question", return_value=QMessageBox.No):
    dialog.forget.click()
assert ui.has_creator_profile()
with patch.object(QMessageBox, "question", return_value=QMessageBox.Yes):
    dialog.forget.click()
assert not ui.has_creator_profile() and not dialog.remember.isChecked()
assert not (profile / "msedge").exists() and draft.read_text() == "unchanged"
dialog.close()
assert "playwright" not in sys.modules
"""
    env = dict(os.environ, HOME=str(tmp_path), USERPROFILE=str(tmp_path),
               QT_QPA_PLATFORM="offscreen", XHS_DATA_DIR=str(tmp_path / "data"))
    result = subprocess.run([sys.executable, "-c", script], env=env,
                            cwd=Path(__file__).resolve().parents[2],
                            capture_output=True, text=True, timeout=20)
    assert result.returncode == 0, result.stdout + result.stderr


def test_saved_profile_is_pinned_and_locked(tmp_path, monkeypatch):
    from unittest.mock import Mock
    from playwright.sync_api import Error
    from src.core.services import creator_session as session

    monkeypatch.setenv("XHS_DATA_DIR", str(tmp_path / "本机 数据"))
    engine, context = Mock(), Mock()
    restored = Mock(url=EDITOR_URL)
    context.pages = [restored]
    launch = engine.chromium.launch_persistent_context
    launch.side_effect = [Error("missing"), context]
    with session.creator_page(engine, True) as page:
        assert page is context.new_page.return_value
        restored.goto.assert_not_called()
        assert session.has_creator_profile()
        with pytest.raises(FillStopped, match="锁定"):
            session.forget_creator_profile()
        with pytest.raises(FillStopped, match="锁定"):
            with session.creator_page(engine, True):
                pytest.fail("profile opened twice")
    context.close.assert_called_once()
    options = launch.call_args.kwargs
    assert options["channel"] == "msedge" and options["chromium_sandbox"]
    profile = Path(options["user_data_dir"])
    assert profile == tmp_path / "本机 数据" / "creator-browser" / "msedge"
    launch.side_effect = Error("private browser details")
    with pytest.raises(FillStopped, match="Edge") as error:
        with session.creator_page(engine, True):
            pytest.fail("unexpected fallback")
    assert "private" not in str(error.value)
    assert launch.call_count == 3 and launch.call_args.kwargs == options
    session.forget_creator_profile()
    assert not profile.exists() and not session.has_creator_profile()


def test_forget_rejects_unmanaged_paths(tmp_path, monkeypatch):
    from src.core.services import creator_session as session

    monkeypatch.setenv("XHS_DATA_DIR", str(tmp_path))
    root = tmp_path / "creator-browser"
    root.mkdir()
    draft = tmp_path / "editor"
    draft.mkdir()
    (root / "channel").write_text("../editor", encoding="ascii")
    with pytest.raises(FillStopped):
        session.forget_creator_profile()
    assert draft.is_dir()
    (root / "channel").write_text("chrome", encoding="ascii")
    try:
        (root / "chrome").symlink_to(draft, target_is_directory=True)
    except OSError:
        pytest.skip("directory links unavailable")
    with pytest.raises(FillStopped):
        session.forget_creator_profile()
    assert draft.is_dir()
