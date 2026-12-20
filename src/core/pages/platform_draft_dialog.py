"""Prepare three editable copies of one article. Only the author opens a website."""
from PyQt5.QtCore import Qt, QUrl, QTemporaryDir
from PyQt5.QtGui import QColor, QDesktopServices, QPixmap
from PyQt5.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDialog, QFileDialog, QHBoxLayout, QLabel, QLineEdit, QMenu,
    QMessageBox, QPushButton, QTabWidget, QTextEdit, QVBoxLayout, QWidget,
)

from src.core.pages.desktop_fill_dialog import Handoff, open_note_fill
from src.core.services.creator_session import has_creator_profile
from src.core.services.article_adaptation import adapt_article
from src.core.services.article_cards import render_comparison
from src.core.services.desktop_fill import Note
from src.core.services.note_export import render_edited_note
from src.core.services.platform_draft import (
    LinkedArticle, X_COMPOSE, X_LIMIT, ZHIHU_WRITE, export_all_drafts, export_platform_draft,
    x_intent_url, x_parts, x_share_text, xhs_draft,
)


class PlatformDraftDialog(QDialog):
    XHS, ZHIHU, X = range(3)
    PLATFORMS = ("小红书", "知乎", "X")

    def __init__(self, home, index=ZHIHU, *, article=None):
        super().__init__(home)
        self.home = home
        if (not article and getattr(home, "imported_blocks", ()) and home.article_url
                and home.kind == "original" and not home.topics.text().strip()):
            article = LinkedArticle(home.title_input.text(), home.subtitle_input.toPlainText(), home.article_url,
                                    tuple(home.images), home.imported_blocks)
        self.article = article
        self.done = set()
        self.handed_off = set()
        self.setWindowTitle("公众号文章 · 一稿三发" if article else "一稿三发")
        self.resize(690, 456)
        self.setStyleSheet("""
            QLineEdit#draftTitle { font-size: 19px; font-weight: bold; border: none; padding: 6px 3px; }
            QTextEdit#draftText { font-size: 15px; padding: 8px; }
            QPushButton#more { padding: 5px 10px; color: #505460; border: none; }
            QPushButton#more::menu-indicator { width: 0; }
            QMenu { background: white; border: 1px solid #e5e5ec; padding: 5px; color: #242631; }
            QMenu::item { padding: 8px 18px; border-radius: 6px; }
            QMenu::item:selected { background: #fff0f2; color: #da2344; }
            QMenu::separator { height: 1px; background: #edeef3; margin: 4px; }
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 16, 22, 18)
        layout.setSpacing(12)
        if article:
            title, body, url = article.title, article.body, article.url
            photos, images, topics = (), article.images, ""
        else:
            title = home.title_input.text().strip()
            body = home.subtitle_input.toPlainText().strip()
            url = getattr(home, "article_url", "")
            photos, images = home.photos, home.images
            topics = home.topics.text() if hasattr(home, "topics") else ""
        short_title, caption = xhs_draft(title, body, topics)
        self.adaptation = adapt_article(article) if article and article.blocks else None
        self.featured = [(), (), ()]
        self.cards_dir = None
        zh_title, zh_body = title, body
        if self.adaptation:
            plan = self.adaptation
            short_title, caption = plan.short_title, plan.caption
            zh_title, zh_body = plan.article_title, plan.article_body
            if plan.figures:
                self.featured[self.ZHIHU] = tuple(path for path, _ in plan.figures)
            if plan.chart:
                self.featured[self.X] = (plan.chart,)
                self.featured[self.XHS] = (plan.chart,)
                if plan.comparison:
                    self.cards_dir = QTemporaryDir()
                    if self.cards_dir.isValid():
                        try:
                            self.featured[self.XHS] = render_comparison(self.cards_dir.path(), article, plan)
                        except (ValueError, OSError):
                            pass  # Keep the original chart if a poster cannot be rendered.
            elif images:
                self.featured[self.X] = tuple(images[:1])
        self.excerpt = short_title != title or not caption.startswith(body)
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
        corner = QWidget()
        tools = QHBoxLayout(corner)
        tools.setContentsMargins(0, 0, 0, 0)
        self.progress = QLabel()
        self.progress.setObjectName("subtle")
        tools.addWidget(self.progress)
        self.more = QPushButton("更多 ▾")
        self.more.setObjectName("more")
        self.more.setAutoDefault(False)
        self.menu = QMenu(self.more)
        self.more.setMenu(self.menu)
        tools.addWidget(self.more)
        self.tabs.setCornerWidget(corner)
        self.xhs_title = QLineEdit(short_title)
        self.xhs = self.add_tab("小红书笔记", caption, self.xhs_title)
        self.title = QLineEdit(zh_title)
        self.zh = self.add_tab("知乎文章", zh_body, self.title)
        self.full_text = "\n\n".join(filter(None, (title, body)))
        self.share_text = self.adaptation.post if self.adaptation else x_share_text(title, body, url)
        self.x = self.add_tab("X 帖子", self.share_text or self.full_text)
        self.tabs.setCurrentIndex(index)
        self.tab_labels = [self.tabs.tabText(i) for i in range(3)]
        self.originals = [self.values(i) for i in range(3)]
        self.parts = []
        self.position = 0
        self.x_text = None
        self.prev = self.button("上一条", lambda: self.move(-1))
        self.next = self.button("下一条", lambda: self.move(1))
        self.counter = QLabel()
        self.counter.setObjectName("subtle")
        self.change_x = self.menu.addAction("改用全文", self.switch_x)
        self.copy_title = self.menu.addAction("复制标题", lambda: self.copy(self.values(self.tabs.currentIndex())[0]))
        self.copy_body = self.menu.addAction("复制正文", lambda: self.copy(self.current_text()))
        self.open_site = self.menu.addAction("手动打开网页", self.open_editor)
        self.send_x = self.menu.addAction("复制并打开 X", self.copy_and_open_x)
        self.copy_image = self.menu.addAction("复制配图", self.copy_first_image)
        self.menu.addSeparator()
        self.menu.addAction("导出本稿", self.export)
        self.menu.addAction("导出三份", self.export_all)
        self.menu.addSeparator()
        self.retry = self.menu.addAction("重新打开", self.retry_handoff)
        self.manual_mark = self.menu.addAction("标为已发", self.mark_published)
        row = QHBoxLayout()
        for item in (self.prev, self.next, self.counter):
            row.addWidget(item)
        row.addStretch()
        self.source = QComboBox()
        if photos:
            self.source.addItem(f"原始照片（{len(photos)} 张）", "photos")
        if images:
            label = "导入原图" if article or getattr(home, "kind", "") == "original" else "小红书成品图"
            self.source.addItem(f"{label}（{len(images)} 张）", "pages")
        self.source.addItem("仅文字", "none")
        self.choices = [0, 0, 0]
        if images:
            self.choices[self.XHS] = self.source.findData("pages")
        self.source.setAccessibleName("配图")
        if any(self.featured):
            self.source.addItem("精选配图", "featured")
            for i, chosen in enumerate(self.featured):
                if chosen:
                    self.choices[i] = self.source.findData("featured")
        self.preview_images = self.button("看图", self.show_images)
        row.addWidget(self.preview_images)
        row.addWidget(self.source)
        self.image_summary = QLabel()
        self.image_summary.setObjectName("subtle")
        row.addWidget(self.image_summary)
        layout.addLayout(row)
        self.hint = QLabel()
        self.hint.setTextFormat(Qt.PlainText)
        self.hint.setObjectName("subtle")
        self.hint.setWordWrap(True)
        self.hint.setMinimumHeight(34)
        layout.addWidget(self.hint)
        row = QHBoxLayout()
        self.remember = QCheckBox("记住登录")
        self.remember.setToolTip("仅保存在这台电脑，两个平台分开记忆。共用电脑请勿勾选。")
        self.sessions = [has_creator_profile("xhs"), has_creator_profile("zhihu")]
        self.remember.toggled.connect(self.remember_changed)
        row.addWidget(self.remember)
        row.addStretch()
        self.fill_xhs = self.button("打开小红书", self.start_xhs)
        self.fill_zhihu = self.button("打开知乎", self.start_zhihu)
        self.prefill_x = self.button("填入 X", self.open_x_intent)
        self.mark_sent = self.button("", self.mark_published)
        self.mark_sent.setToolTip("只记录你在网页完成的发布，本次窗口关闭后清空标记。")
        for button in (self.fill_xhs, self.fill_zhihu, self.prefill_x, self.mark_sent):
            button.setProperty("primary", True)
            row.addWidget(button)
        layout.addLayout(row)
        self.tabs.currentChanged.connect(self.select_tab)
        for field in (self.x, self.zh, self.title, self.xhs, self.xhs_title):
            field.textChanged.connect(self.draft_changed)
        self.source.currentIndexChanged.connect(self.choose_images)
        self.select_tab(index)

    @staticmethod
    def button(text, callback):
        button = QPushButton(text)
        button.setAutoDefault(False)
        button.clicked.connect(callback)
        return button

    def add_tab(self, label, body, title=None):
        page = QWidget()
        box = QVBoxLayout(page)
        box.setContentsMargins(0, 12, 0, 0)
        if title is not None:
            title.setObjectName("draftTitle")
            title.setPlaceholderText("填写标题")
            box.addWidget(title)
        editor = QTextEdit()
        editor.setObjectName("draftText")
        editor.setAcceptRichText(False)
        editor.setPlaceholderText("在这里调整文字，不影响原笔记。")
        editor.setPlainText(body)
        box.addWidget(editor)
        self.tabs.addTab(page, label)
        return editor

    def values(self, index):
        if index == self.X:
            return "", self.x.toPlainText()
        if index == self.XHS:
            return self.xhs_title.text(), self.xhs.toPlainText()
        return self.title.text(), self.zh.toPlainText()

    def remember_changed(self, checked):
        index = self.tabs.currentIndex()
        if index != self.X:
            self.sessions[index] = checked

    def draft_changed(self):
        self.handed_off.discard(self.tabs.currentIndex())
        self.refresh()

    def retry_handoff(self):
        index = self.tabs.currentIndex()
        self.handed_off.discard(index)
        self.refresh()
        (self.start_xhs, self.start_zhihu, self.open_x_intent)[index]()

    def select_tab(self, index):
        if index != self.X:
            self.remember.setChecked(self.sessions[index])
        self.source.setItemText(self.source.findData("none"), "用本稿排版" if index == self.XHS else "仅文字")
        featured = self.source.findData("featured")
        if featured >= 0:
            count = len(self.featured[index])
            name = ("评测海报" if index == self.XHS and self.cards_dir and count == 2
                    else "原文插图" if index == self.ZHIHU else "结果图" if self.adaptation.chart else "封面")
            self.source.setItemText(featured, f"{name}（{count} 张）")
            self.source.model().item(featured).setEnabled(bool(count))
            self.source.view().setRowHidden(featured, not count)
        self.source.setCurrentIndex(self.choices[index])
        self.refresh()

    def choose_images(self, choice):
        index = self.tabs.currentIndex()
        if choice != self.choices[index]:
            self.choices[index] = choice
            self.draft_changed()

    def mark_published(self):
        # A handoff is never proof of publication. Only the author marks completion.
        index = self.tabs.currentIndex()
        self.handed_off.discard(index)
        if index in self.done:
            self.done.remove(index)
        else:
            self.done.add(index)
            remaining = [i for i in range(3) if i not in self.done]
            if remaining:
                self.tabs.setCurrentIndex(remaining[0])
        self.refresh()

    def current_text(self):
        index = self.tabs.currentIndex()
        if index == self.X:
            return self.parts[self.position][0] if self.parts else ""
        return self.values(index)[1]

    def switch_x(self):
        current = self.x.toPlainText()
        if current not in (self.share_text, self.full_text):
            if QMessageBox.question(self, "替换 X 改稿？", "切换会替换当前 X 文字，其他平台不受影响。继续吗？",
                                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
                return
        self.x.setPlainText(self.full_text if current == self.share_text else self.share_text)

    def refresh(self):
        index = self.tabs.currentIndex()
        on_x = index == self.X
        title, body = self.values(index)
        ready = bool(title.strip() and body.strip())
        marked = index in self.done
        remaining = [i for i in range(3) if i not in self.done and i != index]
        for i, label in enumerate(self.tab_labels):
            self.tabs.setTabText(i, label + (" ✓" if i in self.done else ""))
        self.progress.setText(f"已标记 {len(self.done)} / 3")
        if on_x and self.x_text != body:
            self.parts = x_parts(body)
            self.position = 0
            self.x_text = body
        multiple = on_x and len(self.parts) > 1
        waiting = index in self.handed_off and not marked
        next_step = f"，去{self.PLATFORMS[remaining[0]]}" if remaining else ""
        mark = "已发完全部分条" if multiple else "我已发布"
        self.mark_sent.setText("撤销标记" if marked else mark + next_step)
        self.mark_sent.setVisible(marked or waiting)
        self.manual_mark.setVisible(not marked and not waiting)
        self.manual_mark.setEnabled(bool(body.strip()))
        self.retry.setVisible(waiting)
        self.retry.setText(f"重新打开{self.PLATFORMS[index]}")
        self.xhs_title.setReadOnly(self.XHS in self.done)
        self.xhs.setReadOnly(self.XHS in self.done)
        self.title.setReadOnly(self.ZHIHU in self.done)
        self.zh.setReadOnly(self.ZHIHU in self.done)
        self.x.setReadOnly(self.X in self.done)
        self.source.setEnabled(not marked)
        with_photos = self.source.currentData() != "none"
        self.preview_images.setVisible(with_photos)
        self.copy_image.setVisible(on_x and with_photos)
        self.source.setVisible(self.source.count() > 1)
        self.image_summary.setVisible(self.source.count() == 1)
        self.image_summary.setText(self.source.currentText())
        self.remember.setVisible(not on_x and not marked and not waiting)
        self.change_x.setVisible(on_x and bool(self.share_text) and not marked)
        self.change_x.setText("改用全文" if body == self.share_text else "短帖带原文")
        self.copy_title.setVisible(not on_x)
        self.copy_body.setText("复制这条" if on_x else "复制正文")
        self.open_site.setVisible(index == self.ZHIHU and not marked)
        self.send_x.setVisible(on_x and not marked)
        self.send_x.setEnabled(bool(body.strip()))
        for i, button in enumerate((self.fill_xhs, self.fill_zhihu, self.prefill_x)):
            button.setVisible(index == i and not marked and not waiting)
        self.fill_zhihu.setEnabled(ready and not marked)
        self.fill_xhs.setEnabled(ready and not marked and len(title) <= 20 and len(body) <= 1000)
        self.prefill_x.setEnabled(not marked and bool(body.strip()))
        self.prev.setVisible(multiple)
        self.next.setVisible(multiple)
        self.update_count()
        if marked:
            hint = "三份稿件都已标记完成。" if len(self.done) == 3 else "这份稿件已标记为发布。撤销标记后可修改。"
        elif waiting:
            hint = "在网页发布后，再点「我已发布」。需要重试可从「更多」重新打开。"
            if multiple:
                hint = "请核对并发布当前条，发完所有分条后再标记。"
        elif on_x:
            hint = "文字会出现在 X 网址和浏览器历史中。"
            if with_photos:
                hint += "从「更多」复制配图，在 X 手动粘贴。"
        elif not ready:
            hint = "请补齐标题和正文。"
        elif index == self.XHS:
            if len(title) > 20 or len(body) > 1000:
                hint = "标题限 20 字，正文含话题限 1000 字。"
            else:
                hint = ("已从原文提取结果。 " if self.adaptation and self.excerpt else
                        "长文已取开头。 " if self.excerpt else "")
                hint += "确认账号后上传图文，最后在小红书点发布。"
        else:
            hint = "确认账号后填写文章，知乎可能自动存草稿。"
            if self.source.currentData() != "none":
                hint += "按原文位置插图。" if self.source.currentData() == "featured" else "配图放在文末。"
        self.hint.setText(hint)

    def move(self, offset):
        self.position = max(0, min(len(self.parts)-1, self.position + offset))
        self.handed_off.discard(self.X)
        self.refresh()

    def update_count(self):
        self.prev.setEnabled(self.position > 0)
        self.next.setEnabled(self.position+1 < len(self.parts))
        index = self.tabs.currentIndex()
        if index == self.XHS:
            title, body = self.values(index)
            self.counter.setText(f"标题 {len(title)} / 20    正文 {len(body)} / 1000")
            return
        if index == self.ZHIHU:
            self.counter.setText(f"正文 {len(self.zh.toPlainText())} 字")
            return
        weight = self.parts[self.position][1] if self.parts else 0
        label = f"{self.position+1} / {len(self.parts)} 条    " if len(self.parts) > 1 else ""
        self.counter.setText(f"{label}约 {weight} / {X_LIMIT}")
        if len(self.parts) > 1:
            start = sum(len(part.encode("utf-16-le"))//2 for part, _ in self.parts[:self.position])
            cursor = self.x.textCursor()
            cursor.setPosition(start)
            cursor.setPosition(start + len(self.current_text().encode("utf-16-le"))//2, cursor.KeepAnchor)
            highlight = QTextEdit.ExtraSelection()
            highlight.cursor = cursor
            highlight.format.setBackground(QColor("#ffe6eb"))
            self.x.setExtraSelections([highlight])
            if self.sender() is not self.x:
                cursor.clearSelection()
                self.x.setTextCursor(cursor)
        else:
            self.x.setExtraSelections([])

    def copy(self, value):
        if value.strip():
            QApplication.clipboard().setText(value)
            self.hint.setText("已复制到剪贴板。")

    def open_x_intent(self):
        if self.tabs.currentIndex() != self.X or self.X in self.done or not self.current_text().strip():
            return
        url = x_intent_url(self.current_text())
        if QDesktopServices.openUrl(QUrl.fromEncoded(url.encode("ascii"))):
            if len(self.parts) == 1 or self.position == len(self.parts) - 1:
                self.handed_off.add(self.X)
            self.refresh()
            if self.X not in self.handed_off:
                self.hint.setText("在 X 发布当前条后，点「下一条」继续。")
        else:
            self.hint.setText("未能打开 X，请从「更多」复制当前条。")

    def copy_and_open_x(self):
        if self.tabs.currentIndex() == self.X and self.X not in self.done and self.current_text().strip():
            self.copy(self.current_text())
            self.open_editor()

    def open_editor(self):
        url = X_COMPOSE if self.tabs.currentIndex() == self.X else ZHIHU_WRITE
        if not QDesktopServices.openUrl(QUrl(url)):
            self.hint.setText(f"无法打开浏览器，请自行访问 {url}")
        elif url == X_COMPOSE and self.position == len(self.parts) - 1:
            self.handed_off.add(self.X)
            self.refresh()
            self.hint.setText("请在 X 粘贴并发布，再回来标记。")

    def copy_first_image(self):
        images = self.selected_images()
        if images:
            pixmap = QPixmap(str(images[0]))
            if not pixmap.isNull():
                QApplication.clipboard().setPixmap(pixmap)
                self.hint.setText("已复制第一张配图。请在 X 发帖框里粘贴。")

    def show_images(self):
        images = self.selected_images()
        if not images:
            return
        gallery = QDialog(self)
        gallery.setWindowTitle("查看配图")
        area = self.screen().availableGeometry()
        layout = QVBoxLayout(gallery)
        image = QLabel()
        image.setAlignment(Qt.AlignCenter)
        image.setFixedSize(min(780, area.width()-90), min(780, area.height()-170))
        layout.addWidget(image)
        controls = QHBoxLayout()
        page = QLabel()
        position = 0

        def move(step):
            nonlocal position
            position = max(0, min(len(images)-1, position + step))
            pixmap = QPixmap(str(images[position]))
            image.setPixmap(pixmap.scaled(image.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))
            page.setText(f"{position+1} / {len(images)}")
            previous.setEnabled(position > 0)
            following.setEnabled(position+1 < len(images))

        previous = self.button("上一张", lambda: move(-1))
        following = self.button("下一张", lambda: move(1))
        controls.addStretch()
        for item in (previous, page, following):
            controls.addWidget(item)
        controls.addStretch()
        layout.addLayout(controls)
        move(0)
        gallery.exec()
        gallery.deleteLater()

    def selected_images(self, index=None):
        if index is None:
            index = self.tabs.currentIndex()
        source = self.source.itemData(self.choices[index])
        if source == "featured":
            return self.featured[index]
        if source == "photos":
            return tuple(self.home.photos)
        if source == "pages":
            if self.article:
                return self.article.images
            return tuple(self.home.images) if self.home.ensure_current() else None
        if index == self.XHS:
            title, body = self.values(index)
            try:
                return tuple(render_edited_note(title.strip(), body.strip()))
            except Exception as exc:
                QMessageBox.warning(self, "未能准备图文", str(exc))
                return None
        return ()

    def start_xhs(self):
        if self.tabs.currentIndex() != self.XHS or self.XHS in self.done:
            return
        title, body = self.values(self.XHS)
        images = self.selected_images()
        if images is not None:
            self.handoff(Note(title.strip(), body.strip(), images), "xhs")

    def start_zhihu(self):
        if self.tabs.currentIndex() != self.ZHIHU or self.ZHIHU in self.done:
            return
        title, body = self.values(self.ZHIHU)
        images = self.selected_images()
        if images is not None:
            anchors = ()
            if images and self.source.currentData() == "featured":
                anchors = tuple(anchor for _, anchor in self.adaptation.figures)
                if not all(anchors):
                    QMessageBox.information(self, "请检查配图", "有图片缺少定位段落。请改选导入原图放在文末，或导出后手动排版。")
                    return
            self.handoff(Note(title.strip(), body.strip(), images, anchors), "zhihu")

    def handoff(self, note, site):
        index = self.tabs.currentIndex()
        outcome = open_note_fill(self, note, site, remember=self.sessions[index])
        if outcome is Handoff.MARKED_BY_AUTHOR:
            self.mark_published()
        elif outcome is Handoff.FILLED:
            self.handed_off.add(index)
            self.refresh()

    def export(self):
        self.save_copies([self.tabs.currentIndex()])

    def export_all(self):
        self.save_copies(range(3))

    def save_copies(self, indices):
        directory = QFileDialog.getExistingDirectory(self, "选择草稿保存位置")
        if not directory:
            return
        drafts = {}
        for index in indices:
            title, body = self.values(index)
            if not body.strip() or (index != self.X and not title.strip()):
                self.tabs.setCurrentIndex(index)
                self.hint.setText("这份稿件尚未填完整，请补齐后再导出。")
                return
            if index == self.XHS and (len(title) > 20 or len(body) > 1000):
                self.tabs.setCurrentIndex(index)
                self.hint.setText("请先将小红书标题改到 20 字内，正文含话题改到 1000 字内。")
                return
            images = self.selected_images(index)
            if images is None:
                return
            drafts[self.PLATFORMS[index]] = title, body, images
        try:
            if len(indices) == 1:
                platform = self.PLATFORMS[indices[0]]
                folder = export_platform_draft(directory, platform, *drafts[platform], layout=self.adaptation)
            else:
                folder = export_all_drafts(directory, drafts, layout=self.adaptation)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "未能导出草稿", str(error))
            return
        for index in indices:
            self.originals[index] = self.values(index)
        self.hint.setText(f"已保存到 {folder}")
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))

    def reject(self):
        if any(self.values(i) != self.originals[i] for i in range(3)):
            if QMessageBox.question(self, "关闭草稿？", "还有改动未导出，关闭后不会保留本次改稿。确定关闭？",
                                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
                return
        super().reject()
