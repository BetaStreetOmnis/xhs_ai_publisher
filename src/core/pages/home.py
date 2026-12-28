from pathlib import Path
from tempfile import TemporaryDirectory
from src.core.services.note_export import COFFEE_TITLE, COFFEE_BODY, COFFEE_TOPICS, export_note
from src.core.services.photo_layout import PHOTO_LAYOUT_VERSION, SAMPLE, STYLES, photo, render_photos

from PyQt5.QtCore import Qt, QUrl, QTimer, QObject, pyqtSignal
from PyQt5.QtGui import QColor, QPixmap, QDesktopServices
from PyQt5.QtWidgets import QApplication, QWidget, QMenu, QMessageBox, QFileDialog

import os
from src.core.alert import TipWindow
from src.core.pages.scheduled_publish_dialog import ScheduledPublishDialog
from src.core.processor.content import ContentGeneratorThread
from src.core.processor.content_backup import BackupContentGenerator
from src.core.services.llm_service import llm_service
from src.core.services.writing_guidelines import build_imported_reference
from src.core.processor.img import ImageProcessorThread
from src.core.processor.wechat_import import WechatArticleImportThread
from src.core.services.editor_draft import EditorDraft
from src.core.services.platform_draft import LinkedArticle, public_article_url
from src.core.ui.note_workspace import setup_workspace, set_tab, adapt, refresh_pager, refresh_social, open_platform_draft
from src.core.pages.platform_draft_dialog import PlatformDraftDialog

class GenerationProgress(QObject):
    """Queue worker notifications on the GUI thread."""
    status = pyqtSignal(str)
    enabled = pyqtSignal(bool)

    def setText(self, message):
        self.status.emit("" if message.endswith("生成内容") else message)

    def setEnabled(self, enabled):
        self.enabled.emit(enabled)


class HomePage(QWidget):
    """主页类"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.sample_directory = None
        self.kind = "layout"
        self.rendered = None
        self.images = []
        self.image_list = []
        self.current_image_index = 0
        self.wechat_import_thread = None
        self.share_image_thread = None
        self.pending_article = None
        self.imported_blocks = ()
        self.article_url = ""
        self.placeholder_photo = QPixmap(360, 480)
        self.placeholder_photo.fill(QColor("#f8f9fa"))
        self.draft = EditorDraft()
        self.dirty = False
        self.save_timer = QTimer(self)
        self.save_timer.setSingleShot(True)
        self.save_timer.timeout.connect(self.flush_draft)
        self.photos = []
        self.sample_photo = False
        self.photo_style = None
        self.preview_timer = QTimer(self)
        self.preview_timer.setSingleShot(True)
        self.preview_timer.timeout.connect(self.refresh_layout)
        setup_workspace(self)
        self.progress = GenerationProgress(self)
        self.progress.status.connect(self.model_notice.setAccessibleDescription)
        self.progress.enabled.connect(self.set_writing_enabled)
        self.restore_draft()
        for edit in (self.title_input, self.subtitle_input, self.input_text, self.topics):
            edit.textChanged.connect(self.mark_edited)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "pager"):
            adapt(self)

    def text_pair(self):
        body = self.subtitle_input.toPlainText()
        topics = self.topics.text().strip()
        return self.title_input.text(), body + ("\n\n" + topics if topics else "")

    def copy_note(self):
        QApplication.clipboard().setText("\n\n".join(self.text_pair()).strip())
        TipWindow(self.parent, "已复制文案").show()

    def go_to_page(self, index):
        if 0 <= index < len(self.image_list):
            self.current_image_index = index
            self.show_current_image()

    def save_page(self):
        if not self.ensure_current():
            return
        source = Path(self.images[self.current_image_index])
        filename = f"{self.current_image_index+1:02d}_{'正文' if self.current_image_index else '封面'}{source.suffix}"
        target, _ = QFileDialog.getSaveFileName(self, "保存当前页", filename, f"图片 (*{source.suffix})")
        if target:
            import shutil
            try:
                shutil.copyfile(source, target)
            except OSError as exc:
                QMessageBox.warning(self, "未能保存图片", str(exc))

    def add_photos(self, paths, style=None):
        if self.busy() or not paths:
            return
        if len(self.photos) + len(paths) > 9:
            QMessageBox.information(self, "添加图片", "每篇最多添加 9 张配图。")
            return
        try:
            for path in paths:
                photo(path, 128)
        except ValueError as error:
            QMessageBox.warning(self, "未能添加图片", str(error))
            return
        self.set_photos([*self.photos, *paths], self.sample_photo, style)

    def set_photos(self, paths, sample=False, style=None):
        if self.busy():
            return
        old = self.photos, self.sample_photo, self.photo_style
        self.photos, self.sample_photo = paths, sample
        self.photo_style = (style if style is not None else self.photo_style or 0) if paths else None
        if self.subtitle_input.toPlainText().strip() and self.title_input.text().strip():
            if not self.layout_note():
                self.photos, self.sample_photo, self.photo_style = old
        elif self.kind == "original" and self.images:
            self.photos, self.sample_photo, self.photo_style = old
            QMessageBox.information(self, "配图", "请填写标题和正文后再替换原图。")
        else:
            self.images, self.image_list = [], []
            self.rendered = None
            self.show_current_image()
            self.mark_edited()
        self.refresh_controls()

    def select_style(self, index):
        if self.photos:
            self.set_photos(self.photos, self.sample_photo, index)
        elif self.kind == "original" and self.images:
            self.set_photos(list(self.images), False, index)
        else:
            self.templates.refresh(self)
            self.strip.choose(style=index)

    def refresh_controls(self):
        self.update_counts()
        self.photo_count.setText(f"{len(self.photos)} / 9")
        self.strip.refresh()
        self.templates.refresh(self)

    def refresh_layout(self):
        self.templates.refresh(self)
        if (self.photo_style is not None and self.photos and not self.busy() and self.subtitle_input.toPlainText().strip()
                and self.rendered != self.text_pair() and all(part.strip() for part in self.text_pair())):
            # Large jobs remain explicit so typing never queues a full album export.
            if len(self.photos) <= 3 and len(self.text_pair()[1]) <= 400 and self.text_pair()[1].count("\n") < 20:
                self.layout_note(automatic=True)

    def update_counts(self):
        length = len(self.title_input.text())
        self.title_count.setText(f"{length} / 20")
        self.title_count.setStyleSheet("color: #cb1630;" if length > 20 else "")
        count = sum(len(word) for word in self.subtitle_input.toPlainText().split())
        self.word_count.setText(f"{count} 字")

    def mark_edited(self):
        if self.sender() in (self.title_input, self.subtitle_input):
            self.imported_blocks = ()
        self.update_counts()
        self.preview_timer.start(500)
        self.dirty = True
        self.save_label.setText("保存中…")
        self.save_timer.start(650)
        self.update_button_states()
        if self.images:
            self.update_caption()
        elif any(x.strip() for x in self.text_pair()):
            self.image_label.setPixmap(QPixmap())
            self.image_label.setText("点击「更新排版」查看图文")
            self.image_title.setText("待排版")
            refresh_social(self)

    def flush_draft(self):
        self.save_timer.stop()
        if not self.dirty:
            return True
        try:
            self.photos = self.draft.save(dict(
                title=self.title_input.text(), body=self.subtitle_input.toPlainText(), topics=self.topics.text(),
                source=self.input_text.toPlainText(), kind=self.kind, rendered=self.rendered,
                article_url=self.article_url, article_blocks=self.imported_blocks,
                photo_style=self.photo_style, sample_photo=self.sample_photo, photo_version=PHOTO_LAYOUT_VERSION,
            ), self.images, self.photos)
        except OSError as exc:
            self.save_label.setText("保存失败")
            self.save_label.setToolTip(str(exc))
            return False
        self.dirty = False
        self.save_label.setText("已保存")
        self.save_label.setToolTip("")
        return True

    def archive_current_draft(self, reason=""):
        if self.dirty:
            self.flush_draft()
        try:
            return self.draft.archive_current(reason=reason)
        except OSError:
            return None

    def restore_history_snapshot(self, snapshot_id):
        if self.busy():
            return False
        if self.dirty:
            self.flush_draft()
        self.preview_timer.stop()
        edits = (self.title_input, self.subtitle_input, self.input_text, self.topics)
        for edit in edits:
            edit.blockSignals(True)
        try:
            if self.sample_directory is not None:
                self.sample_directory.cleanup()
                self.sample_directory = None
            self.images, self.image_list = [], []
            self.current_image_index = 0
            self.draft.restore_snapshot(snapshot_id, archive_existing=True)
            self.restore_draft()
            self.dirty = False
            self.save_timer.stop()
            self.save_label.setText("已恢复历史草稿")
            return True
        except (ValueError, OSError, FileNotFoundError) as error:
            QMessageBox.warning(self, "恢复草稿失败", str(error))
            return False
        finally:
            for edit in edits:
                edit.blockSignals(False)
            self.update_counts()
            self.update_button_states()

    def open_draft_history(self):
        if self.busy():
            TipWindow(self.parent, "请等当前任务完成后再切换历史草稿").show()
            return
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu { background: white; border: 1px solid #e5e5ec; padding: 5px; color: #242631; }
            QMenu::item { padding: 8px 16px; border-radius: 6px; }
            QMenu::item:selected { background: #fff0f2; color: #da2344; }
            QMenu::item:disabled { color: #989aa6; }
        """)
        items = self.draft.list_history()
        if not items:
            empty_action = menu.addAction("暂无自动归档的历史草稿")
            empty_action.setEnabled(False)
        else:
            header = menu.addAction(f"最近自动归档草稿（{len(items)} / 15）")
            header.setEnabled(False)
            menu.addSeparator()
            for item in items:
                raw_title = (
                    item["title"].strip()
                    or item["body"].strip().splitlines()[0]
                    if (item["title"].strip() or item["body"].strip())
                    else item["source"].strip().splitlines()[0]
                    if item["source"].strip()
                    else "未命名草稿"
                )
                short = raw_title[:18] + ("…" if len(raw_title) > 18 else "")
                stamp = item["archived_at"][5:16] if len(item["archived_at"]) >= 16 else item["archived_at"]
                tag = f" · {item['reason']}" if item["reason"] else ""
                act = menu.addAction(f"{short}   ({stamp}{tag})")
                act.triggered.connect(lambda _, sid=item["id"]: self.restore_history_snapshot(sid))
        anchor = self.history_btn.mapToGlobal(self.history_btn.rect().bottomLeft())
        menu.exec(anchor)
        menu.deleteLater()

    def restore_draft(self):
        try:
            data = self.draft.read()
            if not data:
                return
            self.title_input.setText(data["title"])
            self.subtitle_input.setPlainText(data["body"])
            self.input_text.setPlainText(data["source"])
            self.kind = data["kind"]
            self.article_url = public_article_url(data.get("article_url", ""))
            self.imported_blocks = tuple(data.get("article_blocks") or ())
            self.topics.setText(data.get("topics", ""))
            self.photos = data.get("photos", [])
            self.sample_photo = bool(data.get("sample_photo"))
            style = data.get("photo_style")
            if self.kind == "coffee":  # Single-image drafts from earlier rc.3 builds.
                self.photos, self.sample_photo, style = [SAMPLE], True, 0
            self.photo_style = style if isinstance(style, int) and 0 <= style < len(STYLES) else None
            self.rendered = tuple(data.get("rendered") or ())
            if self.photo_style is not None and self.photos and data.get("photo_version") != PHOTO_LAYOUT_VERSION:
                self.rendered = None
            if data["images"]:
                self.images = data["images"]
                self.image_list = self.previews(self.images)
                self.show_current_image()
            elif data["title"] or data["body"]:
                self.image_label.setPixmap(QPixmap())
                self.image_label.setText("点击「更新排版」查看图文")
                self.image_title.setText("待排版")
            else:
                self.images, self.image_list = [], []
                self.show_current_image()
            refresh_pager(self)
            self.update_button_states()
            self.refresh_controls()
            if self.photos and self.rendered != self.text_pair():
                self.preview_timer.start(500)
            if data["source"] and not (data["title"] or data["body"]):
                set_tab(self, 1)
            if data["title"] or data["body"] or data["source"] or self.images:
                self.save_label.setText("已恢复上次编辑")
        except (ValueError, OSError, TypeError) as error:
            self.images = []
            self.rendered = None
            self.save_label.setText("草稿恢复不完整")
            self.save_label.setToolTip(str(error))

    def busy(self):
        return any(worker is not None and worker.isRunning() for worker in (
            self.wechat_import_thread, self.share_image_thread, getattr(self.parent, "generator_thread", None),
            getattr(self.parent, "image_processor", None)))

    def new_note(self):
        if self.busy():
            return
        if any(self.text_pair()) or self.photos or self.images or self.input_text.toPlainText():
            if QMessageBox.question(self, "新建笔记", "新建会清空当前工作区（当前草稿会自动归档到「历史草稿」）。继续吗？",
                                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
                return
        self.archive_current_draft("新建前")
        self.leave_sample()
        self.images, self.image_list = [], []
        self.current_image_index = 0
        for field in (self.title_input, self.subtitle_input, self.input_text, self.wechat_url_input):
            field.clear()
        self.wechat_status_label.hide()
        self.refresh_controls()
        self.show_current_image()
        self.mark_edited()
        self.flush_draft()

    def open_cover_template_library(self):
        """从首页跳转到封面模板库。"""
        try:
            if not self.parent:
                return

            # 切换到“封面中心”页面
            if hasattr(self.parent, "switch_page"):
                self.parent.switch_page(2)

            cover_page = getattr(self.parent, "cover_page", None)
            if cover_page and hasattr(cover_page, "show_template_library"):
                cover_page.show_template_library()
        except Exception as e:
            TipWindow(self.parent, f"❌ 打开模板库失败: {str(e)}").show()

    def leave_sample(self, *, reset=True):
        if reset:
            self.article_url = ""
            self.imported_blocks = ()
            self.photos = []
            self.sample_photo = False
            self.photo_style = None
            self.topics.clear()
            set_tab(self, 0)
            self.refresh_controls()
        if self.sample_directory is not None:
            self.sample_directory.cleanup()
            self.sample_directory = None
        self.kind = "layout"
        self.rendered = None

    def open_coffee_sample(self):
        if self.busy():
            TipWindow(self.parent, "请等当前任务完成后再打开样例").show()
            return
        if self.title_input.text() or self.subtitle_input.toPlainText() or self.input_text.toPlainText() or self.images or self.photos or self.topics.text():
            if QMessageBox.question(self, "打开样例", "用咖啡样例替换当前编辑内容？（当前草稿会自动归档到「历史草稿」）") != QMessageBox.Yes:
                return
        self.archive_current_draft("打开样例前")
        self.layout_note(coffee=True)

    @staticmethod
    def previews(images):
        previews = []
        for index, path in enumerate(images):
            pixmap = QPixmap(path)
            if pixmap.isNull():
                raise ValueError("有图片无法打开，请检查原文件")
            previews.append({"pixmap": pixmap.scaled(600, 800, Qt.KeepAspectRatio, Qt.SmoothTransformation),
                             "title": "封面" if not index else "正文"})
        return previews

    def layout_note(self, checked=False, *, coffee=False, use_template=False, automatic=False):
        if self.busy():
            return False
        title, body = (COFFEE_TITLE, COFFEE_BODY) if coffee else self.text_pair()
        if not title.strip() or not body.strip() or (not coffee and not self.subtitle_input.toPlainText().strip()):
            QMessageBox.information(self, "更新排版", "请先填写标题和正文。")
            return False
        if not coffee and self.kind == "original" and self.images:
            if QMessageBox.question(self, "重新排版", "用新排版替换导入的原图？原文件不受影响。",
                                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
                return False
        directory = None
        previous = self.current_image_index
        photos = [SAMPLE] if coffee else self.photos
        style = 0 if coffee else (None if use_template else self.photo_style)
        try:
            if style is not None and photos:
                directory = TemporaryDirectory(prefix="xhs-photo-")
                images = render_photos(directory.name, style, title,
                                       body if coffee else self.subtitle_input.toPlainText(),
                                       photos, coffee or self.sample_photo,
                                       COFFEE_TOPICS if coffee else self.topics.text())
            else:
                from src.core.services.note_export import render_edited_note
                images = render_edited_note(title, body, photos)
            previews = self.previews(images)
        except Exception as error:
            if directory:
                directory.cleanup()
            if automatic:
                self.image_title.setText("排版失败，请检查配图")
            else:
                QMessageBox.warning(self, "未能更新排版", str(error))
            return False
        self.leave_sample(reset=coffee)
        self.sample_directory = directory
        self.kind = "photo" if directory else "layout"
        self.photos, self.photo_style = photos, style
        self.rendered = (title, body)
        if coffee:
            self.sample_photo = True
            self.topics.setText(COFFEE_TOPICS)
            self.title_input.setText(title)
            self.subtitle_input.setPlainText(body)
            self.input_text.clear()
            self.wechat_url_input.clear()
            self.wechat_status_label.hide()
            self.title_input.setFocus()
            self.rendered = self.text_pair()
        self.handle_image_processing_result(images, previews)
        if previous and not coffee and not use_template:
            self.go_to_page(min(previous, len(images)-1))
        return True

    def ensure_current(self):
        if self.busy():
            QMessageBox.information(self, "请稍等", "还在处理当前笔记，请完成后再试。")
            return False
        if self.images and (self.kind == "original" or self.rendered == self.text_pair()):
            return True
        return self.layout_note()

    def update_caption(self):
        current = self.current_image_index
        if self.kind != "original" and self.rendered != self.text_pair():
            caption = "已改稿 · 导出时更新"
        else:
            label = "原图" if self.kind == "original" else ("封面" if current == 0 else "正文")
            caption = f"{label}   {current + 1} / {len(self.images)}"
        self.image_title.setText(caption)
        self.image_title.setToolTip(caption)

    def export_current_note(self, *, images_only=False):
        title, body = self.text_pair()
        if not images_only and (not title.strip() or not body.strip()):
            QMessageBox.information(self, "导出笔记", "请准备好标题、正文和图片后再导出。")
            return
        directory = QFileDialog.getExistingDirectory(self, "选择笔记保存位置", str(Path.home()))
        if not directory:
            return
        if not self.ensure_current():
            return
        title, body = self.text_pair()
        try:
            folder = export_note(directory, title, body, self.images, images_only=images_only)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "未能导出整篇笔记", str(error))
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))
        contents = "图片" if images_only else "整篇笔记"
        TipWindow(self.parent, f"已保存{contents}：{folder}").show()

    def open_data_center(self):
        """从首页跳转到数据中心（热榜）。"""
        try:
            if not self.parent:
                return
            if hasattr(self.parent, "switch_page"):
                self.parent.switch_page(3)

            data_page = getattr(self.parent, "data_center_page", None)
            if data_page and hasattr(data_page, "refresh"):
                # 静默刷新，避免频繁弹窗
                data_page.refresh(silent=True)
        except Exception as e:
            TipWindow(self.parent, f"❌ 打开数据中心失败: {str(e)}").show()

    def refresh_hotspot_options(self):
        """Load topic names from the local cache without a network request."""
        titles = []
        try:
            from src.core.services.hotspot_service import hotspot_service

            cached = hotspot_service.load_cache()
            data = (cached or {}).get("data") if isinstance(cached, dict) else {}
            if not isinstance(data, dict):
                data = {}

            seen = set()
            for sid, _name in hotspot_service.available_sources().items():
                raw_items = data.get(sid) or []
                if not isinstance(raw_items, list):
                    continue
                for it in raw_items[:10]:
                    if not isinstance(it, dict):
                        continue
                    t = str(it.get("title") or "").strip()
                    if not t:
                        continue
                    if t in seen:
                        continue
                    seen.add(t)
                    titles.append(t)
                    if len(titles) >= 30:
                        break
                if len(titles) >= 30:
                    break
        except Exception:
            titles = []

        self.hotspot_titles = titles

    def update_article_bar(self):
        importing = self.tabs.currentIndex() == 1
        empty = not (self.title_input.text() or self.subtitle_input.toPlainText() or self.photos or self.images)
        self.article_bar.setVisible(self.link_btn.isChecked() if importing else empty)
        self.wechat_import_btn.setVisible(importing)

    def _import_controls(self, loading=False):
        for widget in (self.wechat_import_btn, self.wechat_share_btn, self.wechat_url_input):
            widget.setEnabled(not loading)
        self.wechat_status_label.setVisible(loading)

    def import_wechat_article(self, *, share=False):
        if self.busy() or not self.wechat_import_btn.isEnabled():
            return
        raw = self.wechat_url_input.text().strip()
        url = public_article_url(raw) if share else raw
        if not url:
            self.wechat_url_input.setFocus()
            self.wechat_status_label.setText("请粘贴公众号文章的公开链接。" if share else "请输入网页链接。")
            self.wechat_status_label.show()
            return
        self._import_controls(True)
        self.wechat_status_label.setText("正在读取文章…")
        try:
            worker = self.wechat_import_thread = WechatArticleImportThread(url, max_images=9)
            worker.progress.connect(self.wechat_status_label.setText)
            worker.finished.connect(self.prepare_linked_article if share else self.handle_wechat_import_finished)
            worker.error.connect(self.handle_wechat_import_error)
            worker.start()
        except Exception as error:
            self.handle_wechat_import_error(str(error))

    def prepare_linked_article(self, data):
        """Keep the linked article separate from any open note and its photos."""
        body = str(data.get("content") or "").strip()
        url = public_article_url(data.get("url"))
        if not body or not url:
            self.handle_wechat_import_error("没有读到公众号正文。请检查链接，或在笔记中粘贴原文。")
            return
        self.pending_article = LinkedArticle(str(data.get("title") or "").strip(), body, url,
                                             blocks=data.get("blocks", ()))
        images = data.get("image_urls") or []
        if not images:
            self.open_linked_article()
            return
        self.wechat_status_label.setText(f"正在准备 {len(images)} 张配图…")
        try:
            worker = self.share_image_thread = ImageProcessorThread(images[0], images[1:], referer_url=url)
            worker.finished.connect(self.open_linked_article)
            worker.error.connect(self.linked_images_failed)
            worker.start()
        except Exception:
            self.linked_images_failed()

    def linked_images_failed(self, *_):
        if QMessageBox.question(self, "配图未能完整加载",
                                "正文已读到。要先用文字准备三稿吗？小红书会用节选重新排版。",
                                QMessageBox.Yes | QMessageBox.No, QMessageBox.No) == QMessageBox.Yes:
            self.open_linked_article()
        else:
            self.pending_article = None
            self._import_controls()

    def open_linked_article(self, images=(), previews=None):
        article, self.pending_article = self.pending_article, None
        self._import_controls()
        if article is not None:
            source = LinkedArticle(article.title, article.body, article.url, tuple(images), article.blocks)
            open_platform_draft(self, PlatformDraftDialog.XHS, article=source)

    def handle_wechat_import_finished(self, data: dict):
        try:
            self._import_controls()
            title = str((data or {}).get("title") or "").strip()
            content = str((data or {}).get("content") or "").strip()
            author = str((data or {}).get("author") or "").strip()
            image_urls = (data or {}).get("image_urls") or []

            if not content:
                self.handle_wechat_import_error("没有读到正文，已保留当前笔记。可在「笔记内容」粘贴自己的原文。")
                return
            self.archive_current_draft("导入文章前")
            self.leave_sample()
            self.kind = "original"
            self.article_url = public_article_url(data.get("url", ""))
            self.title_input.setText(title)
            self.subtitle_input.setPlainText(content)
            self.imported_blocks = data.get("blocks", ())
            if author and hasattr(self, "author_input") and self.author_input is not None:
                # 仅在作者输入框为空时填充，避免覆盖用户自定义
                if not str(self.author_input.text() or "").strip():
                    self.author_input.setText(author)

            # 主题输入框也填一下，便于后续继续生成/改写
            try:
                if hasattr(self, "input_text") and self.input_text is not None:
                    self.input_text.setPlainText(build_imported_reference(
                        title, content, author, self.article_url or str(data.get("url") or "").strip()
                    ))
            except Exception:
                pass

            if hasattr(self, "wechat_status_label") and self.wechat_status_label is not None:
                img_count = len(image_urls) if isinstance(image_urls, (list, tuple)) else 0
                self.wechat_status_label.setText(f"已导入 {len(content)} 字，发现 {img_count} 张图。可选「发布到 → 一稿三发」。")

            # 没图时不启动预览加载（小红书图文发布需要图片）
            if not isinstance(image_urls, (list, tuple)) or not image_urls:
                self.images = []
                self.image_list = []
                self.current_image_index = 0
                refresh_pager(self)
                self.image_label.setPixmap(self.placeholder_photo)
                self.image_title.setText("没有配图，可点「更新排版」")
                self.update_button_states()
                self.mark_edited()
                return

            cover_image_url = str(image_urls[0] or "").strip()
            content_image_urls = [str(u or "").strip() for u in list(image_urls[1:]) if str(u or "").strip()]
            referer_url = str((data or {}).get("url") or "").strip()

            # 启动图片处理线程（下载+预览）
            self.parent.image_processor = ImageProcessorThread(
                cover_image_url,
                content_image_urls,
                referer_url=referer_url,
            )
            self.parent.image_processor.finished.connect(self.handle_image_processing_result)
            self.parent.image_processor.error.connect(self.handle_image_processing_error)
            self.parent.image_processor.start()

            # 清空旧图片列表并显示占位图
            self.images = []
            self.image_list = []
            self.current_image_index = 0
            refresh_pager(self)
            self.update_button_states()
            self.image_label.setPixmap(self.placeholder_photo)
            self.image_title.setText("正在加载图片...")
            self.parent.update_preview_button("导出笔记", False)

        except Exception as e:
            self.handle_wechat_import_error(str(e))

    def handle_wechat_import_error(self, error_msg: str):
        self.pending_article = None
        self._import_controls()
        self.wechat_status_label.setText("导入失败，当前笔记已保留。请检查链接或粘贴原文。")
        self.wechat_status_label.show()
        TipWindow(self.parent, f"链接导入失败：{str(error_msg or '').strip()}").show()

    def set_writing_enabled(self, enabled):
        self.generate_btn.setEnabled(enabled)
        self.ai_write_btn.setEnabled(enabled)
        self.outline_btn.setEnabled(enabled)
        self.more_source_btn.setEnabled(enabled)
        if enabled:
            self.generate_btn.setText("排版原文")
            self.ai_write_btn.setText("AI 写稿")

    def generate_content(self, *, offline=False):
        if self.busy():
            return
        try:
            if not offline:
                self.parent.config.load_config()
                configured, _ = llm_service.is_model_configured(self.parent.config.get_model_config())
                if not configured:
                    self.parent.switch_page(1)
                    self.parent.backend_config_page.begin_writing_setup()
                    return
            input_text = self.input_text.toPlainText().strip()
            if not input_text:
                self.input_text.setFocus()
                TipWindow(self.parent, "请先写几句素材，或选一份写作提纲。").show()
                return

            # Explicit local layout must never enter the model or marketing-poster path.
            worker = BackupContentGenerator if offline else ContentGeneratorThread
            self.parent.generator_thread = worker(
                input_text,
                self.header_input.text(),
                self.author_input.text(),
                self.progress
            )
            if offline:
                self.parent.generator_thread.info_reason = "原文已在本机排版。"
            self.parent.generator_thread.finished.connect(
                self.handle_generation_result)
            self.parent.generator_thread.error.connect(
                self.handle_generation_error)
            self.set_writing_enabled(False)
            if offline:
                self.generate_btn.setText("排版中…")
            else:
                self.ai_write_btn.setText("写稿中…")
            self.parent.generator_thread.start()

        except Exception as e:
            self.set_writing_enabled(True)
            TipWindow(self.parent, f"❌ 生成内容失败: {str(e)}").show()

    def handle_generation_result(self, result):
        try:
            info_reason = (result or {}).get("info_reason") if isinstance(result, dict) else ""
            if info_reason:
                TipWindow(self.parent, f"ℹ️ {info_reason}").show()
        except Exception:
            pass

        self.update_ui_after_generate(
            result['title'],
            result['content'],
            result['cover_image'],
            result['content_images'],
            result['input_text'],
            result.get('content_pages') if isinstance(result, dict) else None,
            result.get('image_brief') if isinstance(result, dict) else None,
            preserve_generated_images=result.get('generator') == 'marketing_poster' or result.get('rendered', False),
        )

    def handle_generation_error(self, error_message):
        self.set_writing_enabled(True)
        """处理生成错误，提供用户友好的错误信息和解决建议"""
        print(f"错误信息: {error_message}")

        # 根据错误类型提供具体的用户友好提示
        if "模型配置不可用" in error_message or "LLMServiceError" in error_message:
            user_message = (
                "⚠️ 大模型未配置或不可用\n\n"
                "请在「模型设置」里填写模型端点与模型名称（本地模型可不填 key）。\n\n"
                "也可以用「排版原文」继续编辑。\n"
            )
        elif "本地备用生成器" in error_message and "失败" in error_message:
            user_message = (
                "⚠️ 本地生成失败\n\n"
                "本地备用生成器遇到问题。\n\n"
                "可能的解决方案：\n"
                "• 重启应用程序\n"
                "• 尝试简化输入内容\n"
                "• 检查磁盘权限（~/.xhs_system 是否可写）\n"
            )
        elif "主API和备用生成器都失败了" in error_message:
            user_message = (
                "❌ 内容生成失败\n\n"
                "主API服务和本地备用生成器都遇到了问题。\n\n"
                "可能的解决方案：\n"
                "• 检查网络连接是否正常\n"
                "• 稍后再试，服务可能临时不可用\n"
                "• 尝试简化输入内容\n"
                "• 重启应用程序"
            )
        elif "JSON解析失败" in error_message:
            user_message = (
                "📊 数据解析错误\n\n"
                "模型返回的数据格式异常。\n\n"
                "解决方案：\n"
                "• 重试操作\n"
                "• 尝试更换提示词模板\n"
            )
        else:
            user_message = (
                "❓ 生成失败\n\n"
                "内容生成过程中遇到未知错误。\n\n"
                "解决方案：\n"
                "• 检查输入内容格式\n"
                "• 重试操作\n"
                "• 如果问题持续，请联系技术支持\n"
            )

        # 附加错误详情（避免“回退生成”导致误判）
        try:
            detail = str(error_message or "").strip()
            if len(detail) > 600:
                detail = detail[:600] + "..."
            if detail:
                user_message = user_message.rstrip() + "\n\n错误详情：\n" + detail
        except Exception:
            pass

        # 显示用户友好的错误消息
        QMessageBox.warning(self, "内容生成失败", user_message)

    def update_ui_after_generate(self, title, content, cover_image_url, content_image_urls, input_text, content_pages=None, image_brief=None, preserve_generated_images=False):
        try:
            self.archive_current_draft("生成替换前")
            # Workers render once with the selected template. Never export placeholder pages.
            if not preserve_generated_images:
                self.leave_sample()
                self.images, self.image_list = [], []
                self.title_input.setText(title or "")
                self.subtitle_input.setPlainText(content or "")
                self.show_current_image()
                self.mark_edited()
                TipWindow(self.parent, "已保留文字，请点「更新排版」重新生成图片").show()
                return

            self.leave_sample()
            self.rendered = (title or "", content or "")
            # 创建并启动图片处理线程
            self.parent.image_processor = ImageProcessorThread(cover_image_url, content_image_urls)
            self.parent.image_processor.finished.connect(self.handle_image_processing_result)
            self.parent.image_processor.error.connect(self.handle_image_processing_error)
            self.parent.image_processor.start()

            # 更新标题和内容
            self.title_input.setText(title if title else "")
            self.subtitle_input.setPlainText(content if content else "")

            # 安全地更新文本编辑器内容
            if input_text:
                self.input_text.clear()
                self.input_text.setPlainText(input_text)
            else:
                self.input_text.clear()

            # 清空之前的图片列表
            self.images = []
            self.image_list = []
            self.current_image_index = 0
            # 显示占位图
            self.image_label.setPixmap(self.placeholder_photo)
            self.image_title.setText("正在加载图片...")
            refresh_pager(self)
            self.update_button_states()

        except Exception as e:
            print(f"更新UI时出错: {str(e)}")
            TipWindow(self.parent, f"❌ 更新内容失败: {str(e)}").show()

    def handle_image_processing_result(self, images, image_list):
        if not image_list or len(images) != len(image_list):
            self.handle_image_processing_error("没有可显示的图片")
            return
        for page in image_list:
            if "image" in page:
                page["pixmap"] = QPixmap.fromImage(page.pop("image"))
        self.images, self.image_list = images, image_list
        self.current_image_index = 0
        self.refresh_controls()
        self.show_current_image()
        self.mark_edited()

    def handle_image_processing_error(self, error_msg):
        self.image_label.setPixmap(self.placeholder_photo)
        self.image_title.setText("图片加载失败")
        self.mark_edited()
        TipWindow(self.parent, f"❌ 图片处理失败: {error_msg}").show()

    def show_current_image(self):
        if not self.image_list:
            self.image_label.setPixmap(QPixmap())
            self.image_label.setText("写好标题和正文后，点击「更新排版」")
            self.image_title.setText("待排版")
            refresh_pager(self)
            self.update_button_states()
            return

        current_image = self.image_list[self.current_image_index]
        self.image_label.setPixmap(current_image['pixmap'])
        self.update_caption()
        refresh_pager(self)
        self.update_button_states()

    def update_button_states(self):
        self.update_article_bar()
        has_images = len(self.image_list) > 1
        self.single_btn.setEnabled(bool(self.images))
        self.zoom_btn.setEnabled(bool(self.images))
        self.sample_btn.setText("恢复样例" if self.sample_photo else "咖啡样例")
        refresh_social(self)
        self.images_only_btn.setEnabled(bool(self.images))
        ready = bool(self.title_input.text().strip() and self.subtitle_input.toPlainText().strip())
        self.export_btn.setEnabled(ready)
        self.fill_btn.setEnabled(bool(self.subtitle_input.toPlainText().strip()))
        self.xhs_action.setEnabled(ready)
        self.prev_btn.setEnabled(has_images)
        self.next_btn.setEnabled(has_images)

    def prev_image(self):
        if self.image_list:
            self.current_image_index = (
                self.current_image_index - 1) % len(self.image_list)
            self.show_current_image()

    def next_image(self):
        if self.image_list:
            self.current_image_index = (
                self.current_image_index + 1) % len(self.image_list)
            self.show_current_image()

    def load_local_draft(self, task):
        """Load persisted content for editing without browser or model actions."""
        if self.busy():
            return False
        if (self.title_input.text().strip() or self.text_pair()[1].strip() or self.images or self.photos
                or self.input_text.toPlainText().strip()):
            answer = QMessageBox.question(self, "载入内容", "首页已有内容。是否用所选草稿替换？当前编辑内容会自动归档到「历史草稿」，原任务仍保留在列表中。")
            if answer != QMessageBox.Yes:
                return False
        images = []
        previews = []
        for path in task.images:
            pixmap = QPixmap(path)
            if pixmap.isNull():
                QMessageBox.warning(self, "图片无法读取", "草稿中的图片已失效，当前编辑内容未替换。请先检查任务目录。")
                return False
        for path in task.images:
            pixmap = QPixmap(path)
            images.append(path)
            previews.append({"pixmap": pixmap.scaled(320, 420, Qt.KeepAspectRatio, Qt.SmoothTransformation), "title": os.path.basename(path)})
        self.archive_current_draft("载入任务前")
        self.leave_sample()
        self.rendered = (task.title, task.content)
        self.input_text.clear()
        self.title_input.setText(task.title)
        self.subtitle_input.setPlainText(task.content)
        self.images = images
        self.image_list = previews
        self.current_image_index = 0
        self.refresh_controls()
        self.show_current_image()
        self.mark_edited()
        return True

    def schedule_publish(self):
        """创建一次性提醒或热点草稿，不要求账号登录。"""
        try:
            default_interval_hours = 2
            try:
                default_interval_hours = int(self.parent.config.get_schedule_config().get("interval_hours", 2) or 2)
            except Exception:
                default_interval_hours = 2

            if self.images and not self.ensure_current():
                return
            dialog = ScheduledPublishDialog(
                self,
                default_interval_hours=default_interval_hours,
                initial_title=(self.title_input.text() or "").strip(),
                initial_content=self.text_pair()[1].strip(),
                initial_images=list(getattr(self, "images", None) or []),
            )
            if dialog.exec() != dialog.DialogCode.Accepted:
                return

            schedule_time = dialog.get_schedule_time()
            if not hasattr(schedule_time, "isoformat"):
                TipWindow(self.parent, "❌ 提醒或生成时间无效").show()
                return

            from src.core.scheduler.schedule_manager import schedule_manager

            task_type = dialog.get_task_type()

            if task_type == "hotspot":
                source = dialog.get_hotspot_source()
                rank = dialog.get_hotspot_rank()
                interval_hours = dialog.get_interval_hours()
                use_ctx = dialog.get_use_hotspot_context()

                # 保存当前选择的封面模板（用于生成图片风格）；若为空则用占位图
                cover_template_id = ""
                try:
                    cover_template_id = str(self.parent.config.get_templates_config().get("selected_cover_template_id") or "").strip()
                except Exception:
                    cover_template_id = ""

                task_id = schedule_manager.add_task(
                    content="",
                    schedule_time=schedule_time,
                    title=f"热点({source}) #{rank}",
                    images=[],
                    task_type="hotspot",
                    interval_hours=int(interval_hours),
                    hotspot_source=str(source),
                    hotspot_rank=int(rank),
                    use_hotspot_context=bool(use_ctx),
                    cover_template_id=cover_template_id,
                    page_count=3,
                )
            else:
                title = dialog.get_fixed_title()
                content = dialog.get_fixed_content()
                images = dialog.get_fixed_images()

                if not title and not content:
                    TipWindow(self.parent, "❌ 请输入标题或正文").show()
                    return

                cover_template_id = ""
                try:
                    cover_template_id = str(self.parent.config.get_templates_config().get("selected_cover_template_id") or "").strip()
                except Exception:
                    cover_template_id = ""

                task_id = schedule_manager.add_task(
                    content=content,
                    schedule_time=schedule_time,
                    title=title,
                    images=images,
                    task_type="fixed",
                    cover_template_id=cover_template_id,
                    page_count=3,
                )

            try:
                ts = schedule_time.strftime("%Y-%m-%d %H:%M")
            except Exception:
                ts = str(schedule_time)

            TipWindow(self.parent, f"✅ 已创建提醒 / 草稿任务：{ts}\n任务ID: {task_id}").show()

            # 若配置页存在任务列表，尽量刷新
            try:
                if hasattr(self.parent, "backend_config_page") and hasattr(self.parent.backend_config_page, "refresh_schedule_tasks"):
                    self.parent.backend_config_page.refresh_schedule_tasks()
            except Exception:
                pass

        except Exception as e:
            TipWindow(self.parent, f"❌ 创建定时任务失败: {str(e)}").show()

    def update_title_config(self):
        """更新标题配置"""
        try:
            # 使用用户输入的新标题
            new_title = self.header_input.text()
            self.parent.config.load_config()
            self.parent.config.update_title_config(new_title)
        except Exception as e:
            self.parent.logger.error(f"更新标题配置失败: {str(e)}")

    def update_author_config(self):
        """更新作者配置"""
        try:
            self.parent.config.load_config()
            title_config = self.parent.config.get_title_config()
            title_config['author'] = self.author_input.text()
            self.parent.config.update_author_config(title_config['author'])
        except Exception as e:
            self.parent.logger.error(f"更新作者配置失败: {str(e)}")

    def apply_generated_cover(self, cover_path):
        pixmap = QPixmap(cover_path)
        if pixmap.isNull():
            TipWindow(self.parent, "封面图片无法读取").show()
            return
        self.leave_sample()
        self.kind = "original"
        preview = pixmap.scaled(320, 420, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.handle_image_processing_result([cover_path], [{"pixmap": preview, "title": "模板封面"}])
