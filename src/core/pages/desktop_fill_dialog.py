"""Visible, user-initiated desktop handoff. This module is not loaded by Web or scheduling."""
from enum import Enum, auto
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
import shutil

from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtWidgets import QCheckBox, QDialog, QHBoxLayout, QLabel, QMessageBox, QPushButton, QVBoxLayout

from src.core.services.creator_session import creator_page, forget_creator_profile, has_creator_profile
from src.core.services.desktop_fill import (
    EDITOR_URL, FillStopped, Note, creator_path, fill_editor, prepare_editor,
)
from src.core.services.platform_draft import ZHIHU_WRITE
from src.core.services.zhihu_fill import fill_zhihu, is_zhihu_login


PLATFORMS = {"xhs": "小红书", "zhihu": "知乎"}


class Handoff(Enum):
    FILLED = auto()
    MARKED_BY_AUTHOR = auto()


def clear_saved_login(parent, site="xhs"):
    if not has_creator_profile(site):
        QMessageBox.information(parent, "登录状态", "本机没有保存助手浏览器的登录。")
        return False
    if QMessageBox.question(
        parent, f"清除本机{PLATFORMS[site]}登录？",
        "将删除助手独立浏览器的登录、缓存和本地网页数据。请先保存网页草稿。"
        "助手里的笔记和日常浏览器不受影响。",
        QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
    ) != QMessageBox.Yes:
        return False
    try:
        forget_creator_profile(site)
    except FillStopped as exc:
        QMessageBox.warning(parent, "未能清除登录", str(exc))
        return False
    return True


class FillWorker(QThread):
    ready = pyqtSignal()
    message = pyqtSignal(str)
    stopped = pyqtSignal(str)
    filled = pyqtSignal(int)

    def __init__(self, note, parent, site="xhs"):
        super().__init__(parent)
        self.note = note
        self.site = site
        self.remember = False
        self.confirmed = Event()

    def run(self):
        try:
            from playwright.sync_api import Error, sync_playwright
        except ImportError:
            self.stopped.emit("缺少浏览器组件，请安装完整桌面版或更新源码依赖。仍可导出笔记。")
            return
        try:
            with sync_playwright() as playwright:
                with creator_page(playwright, self.remember, self.site) as page:
                    page.set_default_timeout(3000)
                    url = ZHIHU_WRITE if self.site == "zhihu" else EDITOR_URL
                    page.goto(url, wait_until="domcontentloaded", timeout=20000)
                    if page.is_closed() or self.isInterruptionRequested():
                        return
                    self.ready.emit()
                    while not self.isInterruptionRequested() and not page.is_closed():
                        if self.confirmed.is_set():
                            if (is_zhihu_login(page.url) if self.site == "zhihu" else creator_path(page.url) == "/login"):
                                self.confirmed.clear()
                                self.ready.emit()
                                self.message.emit("请先在浏览器完成登录，再确认账号。还没有上传图片。")
                                continue
                            self._fill_once(page, Error)
                            break
                        page.wait_for_timeout(200)
                    # Leave the visible page with the author. No retries or post-submit polling.
                    while not self.isInterruptionRequested() and not page.is_closed():
                        page.wait_for_timeout(250)
        except FillStopped as exc:
            self.stopped.emit(str(exc))
        except Exception:
            # Playwright traces can contain note text, paths or account details.
            self.stopped.emit("浏览器连接已结束或页面未能打开。请检查网络和浏览器，未自动提交。")

    def _fill_once(self, page, browser_error):
        try:
            if self.site == "xhs":
                prepare_editor(page)
            page.bring_to_front()
            fill = fill_zhihu if self.site == "zhihu" else fill_editor
            count = fill(page, self.note, self.isInterruptionRequested, self.message.emit)
            self.filled.emit(count)
        except FillStopped as exc:
            self.stopped.emit(str(exc))
        except browser_error:
            self.stopped.emit("页面发生变化，填写已停止。请在浏览器检查图文，不会重试。")


class DesktopFillDialog(QDialog):
    def __init__(self, home, note, site="xhs"):
        super().__init__(home)
        self.site = site
        self.platform_name = PLATFORMS[site]
        self.setWindowTitle(f"填入{self.platform_name}")
        self.setFixedWidth(490)
        self.setWindowModality(Qt.WindowModal)
        self.closing = False
        self.error = False
        self.outcome = None
        self.guided = False
        self.worker = FillWorker(note, self, site)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(14)
        self.heading = QLabel(f"准备填入{self.platform_name}")
        self.heading.setObjectName("pageTitle")
        layout.addWidget(self.heading)
        summary = QLabel(f"《{note.title}》  ·  {len(note.images)} 张图  ·  {len(note.body)} 字")
        summary.setTextFormat(Qt.PlainText)
        summary.setWordWrap(True)
        layout.addWidget(summary)
        options = QHBoxLayout()
        self.remember = QCheckBox("记住登录状态")
        options.addWidget(self.remember)
        options.addStretch()
        self.forget = QPushButton("清除本机登录")
        self.forget.setProperty("flat", True)
        self.forget.setAutoDefault(False)
        self.forget.clicked.connect(self.clear_login)
        options.addWidget(self.forget)
        layout.addLayout(options)
        self.status = QLabel()
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.PlainText)
        layout.addWidget(self.status)
        self.saved = has_creator_profile(site)
        self.remember.setChecked(self.saved)
        self.remember.toggled.connect(self.describe_session)
        self.describe_session()
        if site == "zhihu":
            images = "将尝试按原文位置插图。" if note.image_anchors else ("所选图片将添加到文末。" if note.images else "这次只填文字。")
            notice = QLabel(f"确认账号后才会填写标题和正文。{images}知乎可能自动保存草稿，请核对后在网页手动发布。")
        else:
            notice = QLabel("只上传当前笔记的图片并填写标题、正文和话题。请核对素材授权、事实与 AI 声明，最后由你在小红书点击发布。")
        self.notice = notice
        notice.setWordWrap(True)
        notice.setObjectName("subtle")
        layout.addWidget(notice)
        buttons = QHBoxLayout()
        buttons.addStretch()
        self.exit_button = QPushButton("取消")
        self.exit_button.clicked.connect(self.reject)
        self.open_button = QPushButton("打开知乎写文章" if site == "zhihu" else "打开创作中心")
        self.open_button.setProperty("primary", True)
        self.open_button.clicked.connect(self.open_browser)
        self.confirm = QPushButton("已确认账号，上传并填写" if note.images else "已确认账号，填写文章")
        self.confirm.setProperty("primary", True)
        self.confirm.hide()
        self.confirm.setEnabled(False)
        self.confirm.clicked.connect(self.start_fill)
        self.finish_button = QPushButton("我已发布，关闭网页并继续")
        self.finish_button.setProperty("primary", True)
        self.finish_button.hide()
        self.finish_button.clicked.connect(self.author_finished)
        for item in (self.exit_button, self.open_button, self.confirm, self.finish_button):
            item.setAutoDefault(False)
            buttons.addWidget(item)
        layout.addLayout(buttons)
        self.worker.message.connect(self.status.setText)
        self.worker.ready.connect(self.ready)
        self.worker.stopped.connect(self.stopped)
        self.worker.filled.connect(self.filled)
        self.worker.finished.connect(self.finished_session)

    def describe_session(self):
        self.forget.setVisible(self.saved)
        if self.remember.isChecked():
            self.status.setText("仅保存在这台电脑上，登录过期后需重新验证。共用电脑请勿勾选。")
        elif self.saved:
            self.status.setText("这次使用临时窗口。之前保存的登录会保留，下次仍可使用。")
        else:
            self.status.setText("这次使用临时窗口，关闭后不保留登录。个人电脑可勾选上方选项。")

    def clear_login(self):
        if clear_saved_login(self, self.site):
            self.saved = False
            self.remember.setChecked(False)
            self.describe_session()
            self.status.setText("已清除本机登录。下次需要在浏览器重新登录。")

    def open_browser(self):
        if self.open_button.isHidden() or self.worker.isRunning() or self.closing:
            return
        self.worker.remember = self.remember.isChecked()
        self.open_button.hide()
        self.remember.hide()
        self.forget.hide()
        self.heading.setText(f"正在打开{self.platform_name}…")
        self.status.setText("请在助手浏览器中检查账号。此时不会上传笔记。")
        self.worker.start()

    def ready(self):
        if self.closing:
            return
        self.heading.setText(f"请先确认{self.platform_name}账号")
        editor = "写文章" if self.site == "zhihu" else "上传图文"
        self.status.setText(f"在浏览器中检查账号和空白的「{editor}」页。如需登录，请先在网页完成验证。")
        self.confirm.show()
        self.confirm.setEnabled(True)

    def start_fill(self):
        if self.closing or self.confirm.isHidden() or not self.confirm.isEnabled() or self.worker.confirmed.is_set():
            return
        self.confirm.hide()
        self.exit_button.setText("关闭浏览器")
        self.heading.setText("正在填写图文")
        self.status.setText("请暂时不要切换账号或编辑网页。")
        self.worker.confirmed.set()

    def stopped(self, detail):
        if self.closing:
            return
        self.error = True
        self.notice.hide()
        self.finish_button.hide()
        self.confirm.hide()
        self.heading.setText("填写已停止")
        self.status.setText(detail)
        self.exit_button.setText("关闭浏览器" if self.worker.isRunning() else "返回编辑")

    def filled(self, count):
        if self.closing:
            return
        self.outcome = Handoff.FILLED
        self.notice.hide()
        if self.guided:
            self.exit_button.setText("只关闭网页")
            self.finish_button.show()
        self.heading.setText("文案已填入，尚未发布")
        if self.site == "zhihu":
            images = f"正文中有 {count} 张图片，请检查上传进度和顺序。" if count else ""
            self.status.setText(images + "请在知乎核对内容和声明，亲自点发布。")
            return
        photos = (f"网页显示 {count} 张预览图。" if count else "请在网页确认图片是否全部上传成功。")
        self.status.setText(photos + "请在小红书核对图文、话题和声明，亲自点发布。")

    def author_finished(self):
        if self.closing or self.error or not self.guided or self.outcome is not Handoff.FILLED:
            return
        self.outcome = Handoff.MARKED_BY_AUTHOR
        self.close_session()

    def reject(self):
        if not self.worker.isRunning():
            return super().reject()
        if self.closing:
            return
        if self.worker.confirmed.is_set() and QMessageBox.question(
            self, "关闭浏览器", "关闭将丢失网页上未保存的修改。确定关闭浏览器吗？",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        ) != QMessageBox.Yes:
            return
        self.close_session()

    def close_session(self):
        self.closing = True
        self.finish_button.hide()
        self.confirm.hide()
        self.exit_button.setEnabled(False)
        self.status.setText("正在关闭浏览器…")
        self.worker.requestInterruption()

    def finished_session(self):
        if self.error and not self.closing:
            self.exit_button.setText("返回编辑")
        else:
            super().reject()


def open_desktop_fill(home):
    if not home.ensure_current():
        return
    title, body = home.text_pair()
    open_note_fill(home, Note(title, body, tuple(home.images)))


def open_note_fill(home, note, site="xhs", *, remember=None):
    try:
        if site == "zhihu":
            note.validate_text()
            note.validate_images()
        else:
            note.validate()
        # The renderer can replace its temporary files while the author logs in.
        with TemporaryDirectory(prefix="xhs-fill-") as directory:
            paths = []
            for index, path in enumerate(note.images, 1):
                dest = Path(directory) / f"{index:02d}{Path(path).suffix.lower()}"
                shutil.copyfile(path, dest)
                paths.append(str(dest))
            dialog = DesktopFillDialog(home, Note(note.title, note.body, tuple(paths), note.image_anchors), site)
            try:
                if remember is not None:
                    # The draft editor already collected the session preference.
                    dialog.guided = True
                    dialog.remember.setChecked(remember)
                    dialog.open_browser()
                dialog.exec()
                return dialog.outcome
            finally:
                dialog.worker.requestInterruption()
                dialog.worker.wait()
                dialog.deleteLater()
    except FillStopped as exc:
        QMessageBox.information(home, "请检查笔记", str(exc))
    except OSError:
        QMessageBox.warning(home, "未能准备配图", "请检查图片文件和磁盘空间，或重新排版。")
