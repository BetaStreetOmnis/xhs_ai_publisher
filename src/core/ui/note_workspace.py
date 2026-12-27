"""Native studio workspace. The title bar is shared with the main window."""
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor, QPalette, QPixmap
from PyQt5.QtWidgets import (
    QApplication, QComboBox, QDialog, QFrame, QHBoxLayout, QLabel, QLineEdit, QMenu, QMessageBox,
    QSizePolicy, QStackedWidget, QTextEdit, QVBoxLayout, QWidget,
)

from src.core.pages.desktop_fill_dialog import open_desktop_fill
from src.core.pages.platform_draft_dialog import PlatformDraftDialog
from src.core.pages.publication_review_dialog import PublicationReviewDialog
from src.core.services.photo_layout import SAMPLE, cover, photo
from src.core.services.note_export import ASSETS, COFFEE_TITLE
from src.version import BRAND_NAME, DISPLAY_NAME
from src.core.ui.studio_widgets import (Miniature, PagePreview, PhotoStrip, ProofArea, Topics,
                                        TemplateStrip, button)
from src.core.ui.studio_theme import icon

STYLE = """
QWidget#workspace { background: white; }
QLabel#section { font-size: 15px; font-weight: bold; }
QLabel#count { color: #707382; font-size: 12px; }
QFrame#line { background: #e9e9ef; border: none; min-height: 1px; max-height: 1px; }
QPushButton#tab { padding: 8px 0; margin-right: 13px; font-size: 15px; font-weight: 600;
    border-radius: 0; border: none; border-bottom: 2px solid transparent; color: #70727f; }
QPushButton#tab:checked { color: #1f212b; border-bottom-color: #14735e; }
QPushButton#tab:focus { color: #105845; }
QLineEdit#headline { font-size: 25px; font-weight: bold; color: #171921; border: none; padding: 3px 0; }
QTextEdit#body { border: none; padding: 0; color: #333642; font-size: 16px; }
QLineEdit#topics { color: #47618b; background: transparent; padding: 4px 0; border: 1px solid transparent; }
QLineEdit#topics:focus { border-color: #bacadd; }
QPushButton#assist { color: #126953; font-weight: bold; }
QPushButton#addPhoto { color: #686b78; background: #fafafd; border: 1px dashed #bfc1ce;
    border-radius: 9px; padding: 3px; font-size: 11px; }
QPushButton#addPhoto:hover { background: #e7f6ee; border-color: #14735e; }
QFrame#mode { background: #e9e9ee; border: none; border-radius: 9px; }
QPushButton#segment { padding: 5px 8px; border: none; border-radius: 7px; font-weight: 600; }
QPushButton#segment:checked { color: #20232b; background: white; }
QPushButton#arrow { border-radius: 16px; padding: 0; }
QFrame#social { background: white; border: 1px solid #e6e6ec; border-radius: 14px; }
QTextEdit#socialBody { border: none; padding: 0; }
"""


def label(text, name="section"):
    item = QLabel(text)
    item.setTextFormat(Qt.PlainText)
    item.setObjectName(name)
    return item


def row(layout, *items, spacing=6):
    line = QHBoxLayout()
    line.setSpacing(spacing)
    for item in items:
        if item is None:
            line.addStretch()
        elif isinstance(item, (QComboBox, QLineEdit, QStackedWidget)):
            line.addWidget(item, 1)
        else:
            line.addWidget(item)
    layout.addLayout(line)
    return line


def divider(layout):
    line = QFrame()
    line.setObjectName("line")
    layout.addWidget(line)


def title_bar(home):
    home.bar = QFrame(home)
    home.bar.setObjectName("studioBar")
    layout = QHBoxLayout(home.bar)
    layout.setContentsMargins(22, 0, 24, 0)
    layout.setSpacing(11)
    logo = label("", "logo")
    logo.setFixedSize(33, 33)
    logo.setAlignment(Qt.AlignCenter)
    mark = QPixmap(str(ASSETS / "brand" / "icon.png")).scaled(
        66, 66, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    mark.setDevicePixelRatio(2)
    logo.setPixmap(mark)
    logo.setToolTip(DISPLAY_NAME)
    layout.addWidget(logo)
    layout.addWidget(label(BRAND_NAME, "brand"))
    layout.addSpacing(10)
    divider_line = QFrame()
    divider_line.setFixedSize(1, 18)
    divider_line.setStyleSheet("background: #e2e3eb;")
    layout.addWidget(divider_line)
    status = QLabel()
    status.setPixmap(icon("file").pixmap(15, 15))
    layout.addWidget(status)
    home.save_label = label("本机草稿", "subtle")
    layout.addWidget(home.save_label)
    layout.addStretch()
    home.sample_btn = button("咖啡样例", home.open_coffee_sample, "coffee", name="coffee_sample")
    layout.addWidget(home.sample_btn)
    layout.addWidget(button("新建笔记", home.new_note, "plus", flat=False))
    home.export_btn = button("导出笔记", home.export_current_note, "download", flat=False, name="preview_btn")
    layout.addWidget(home.export_btn)
    menu = QMenu(home)
    menu.setStyleSheet("""
        QMenu { background: white; border: 1px solid #e5e5ec; padding: 5px; color: #242631; }
        QMenu::item { padding: 9px 18px; border-radius: 6px; }
        QMenu::item:selected { background: #e7f6ee; color: #105845; }
        QMenu::item:disabled { color: #989aa6; }
    """)
    menu.addAction("一稿三发", lambda: open_platform_draft(home, PlatformDraftDialog.XHS))
    menu.addSeparator()
    home.xhs_action = menu.addAction("小红书 · 上传图文", lambda: open_xhs(home))
    menu.addAction("知乎 · 写文章", lambda: open_platform_draft(home))
    menu.addAction("X · 准备帖子", lambda: open_platform_draft(home, PlatformDraftDialog.X))

    def show_destinations():
        anchor = home.fill_btn.rect().bottomRight()
        anchor.setX(anchor.x() - menu.sizeHint().width())
        menu.popup(home.fill_btn.mapToGlobal(anchor))

    home.fill_btn = button("发布到 ▾", show_destinations, "write", primary=True,
                           tip="选择小红书、知乎或 X，最终发布由你完成。", name="desktop_fill")
    layout.addWidget(home.fill_btn)


def open_xhs(home):
    title, body = home.text_pair()
    if len(title) > 20 or len(body) > 1000:
        open_platform_draft(home, PlatformDraftDialog.XHS)
    else:
        open_desktop_fill(home)


def open_platform_draft(home, index=PlatformDraftDialog.ZHIHU, *, article=None):
    if article is None and home.busy():
        QMessageBox.information(home, "正在准备素材", "请等当前文章和配图加载完成后再打开。")
        return
    dialog = PlatformDraftDialog(home, index, article=article)
    try:
        dialog.exec()
    finally:
        dialog.deleteLater()


def article_bar(home):
    home.article_bar = QWidget()
    panel = QVBoxLayout(home.article_bar)
    panel.setContentsMargins(0, 2, 0, 2)
    panel.setSpacing(3)
    home.wechat_url_input = QLineEdit()
    home.wechat_url_input.setPlaceholderText("粘贴公众号文章链接")
    home.wechat_url_input.setClearButtonEnabled(True)
    home.wechat_import_btn = button("导入", home.import_wechat_article, flat=False, tip="把文章导入当前笔记")
    home.wechat_share_btn = button("一稿三发", lambda: home.import_wechat_article(share=True),
                                   tip="导入公众号文章，准备小红书、知乎和 X 三稿，保留当前笔记",
                                   primary=True, name="wechat_share")
    home.wechat_url_input.returnPressed.connect(home.wechat_share_btn.click)
    home.wechat_url_input.textEdited.connect(lambda: home.wechat_status_label.hide())
    row(panel, home.wechat_url_input, home.wechat_import_btn, home.wechat_share_btn)
    home.wechat_status_label = label("", "subtle")
    home.wechat_status_label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
    home.wechat_status_label.hide()
    panel.addWidget(home.wechat_status_label)
    return home.article_bar


def source_panel(home):
    page = QWidget()
    panel = QVBoxLayout(page)
    panel.setContentsMargins(0, 8, 0, 0)
    panel.setSpacing(12)
    home.hotspot_combo = QComboBox()
    home.hotspot_combo.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
    home.hotspot_combo.setAccessibleName("选择缓存热榜")
    home.hotspot_combo.currentIndexChanged.connect(home.on_hotspot_selected)
    home.refresh_hotspot_options()
    row(panel, label("热榜话题"), home.hotspot_combo, button("看热榜", home.open_data_center))
    config = home.parent.config.get_title_config()
    home.header_input = QLineEdit(config.get("title", ""))
    home.author_input = QLineEdit(config.get("author", ""))
    home.header_input.setPlaceholderText("可选")
    home.author_input.setPlaceholderText("可选")
    home.header_input.textChanged.connect(home.update_title_config)
    home.author_input.textChanged.connect(home.update_author_config)
    row(panel, QLabel("栏目"), home.header_input, QLabel("署名"), home.author_input)
    home.input_text = QTextEdit()
    home.input_text.setAcceptRichText(False)
    home.input_text.setPlaceholderText("粘贴原稿，或写下想法。没有配置模型时，直接排版原文。")
    panel.addWidget(home.input_text, 1)
    hint = label("生成内容会替换当前笔记（原草稿会自动归档到历史记录）。配置模型后，素材会发送给所选模型。", "subtle")
    hint.setWordWrap(True)
    panel.addWidget(hint)
    home.generate_btn = button("生成内容", home.generate_content, primary=True, name="generate_btn")
    row(panel, button("返回笔记", lambda: set_tab(home, 0), "left"), None, home.generate_btn)
    return page


def set_tab(home, index):
    home.tabs.setCurrentIndex(index)
    home.write_tab.setChecked(index == 0)
    home.import_tab.setChecked(index == 1)
    home.update_article_bar()
    if index:
        home.wechat_url_input.setFocus()


def add_topic(home):
    field = home.topics
    field.setText((field.text().rstrip() + " #" if field.text().strip() else "#"))
    field.setFocus()


def emoji_menu(home):
    menu = QMenu(home)
    for value in ("☕", "🌿", "✨", "📷", "🌤️", "❤️", "😊", "📖"):
        menu.addAction(value)
    chosen = menu.exec(home.emoji.mapToGlobal(home.emoji.rect().bottomLeft()))
    if chosen:
        home.subtitle_input.insertPlainText(chosen.text())
    menu.deleteLater()


def edit_action(home, action):
    target = QApplication.focusWidget()
    if target not in (home.title_input, home.subtitle_input, home.topics, home.input_text,
                      home.wechat_url_input, home.author_input, home.header_input):
        target = home.input_text if home.tabs.currentIndex() else home.subtitle_input
    getattr(target, action)()


def editor_panel(home):
    page = QWidget()
    panel = home.editor_panel = QVBoxLayout(page)
    panel.setContentsMargins(0, 0, 0, 0)
    home.title_input = QLineEdit()
    home.title_input.setObjectName("headline")
    home.title_input.setPlaceholderText("给这篇笔记起个标题")
    home.title_input.setAccessibleName("笔记标题")
    home.title_count = label("0 / 20", "count")
    row(panel, home.title_input, home.title_count)
    home.subtitle_input = QTextEdit()
    home.subtitle_input.setObjectName("body")
    home.subtitle_input.setAcceptRichText(False)
    home.subtitle_input.setPlaceholderText("写下正文，或从「导入素材」开始。")
    home.subtitle_input.setAccessibleName("笔记正文")
    home.subtitle_input.document().setDocumentMargin(0)
    home.subtitle_input.setMinimumHeight(50)
    panel.addWidget(home.subtitle_input, 1)
    home.topics = Topics()
    home.topics.setObjectName("topics")
    home.topics.setPlaceholderText("# 添加话题")
    home.topics.setAccessibleName("笔记话题")
    home.topics.setFixedHeight(28)
    home.topics.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
    panel.addWidget(home.topics)
    home.word_count = label("0 字", "count")
    home.emoji = button("表情", lambda: emoji_menu(home), "smile")
    home.assist = button("写作助手", lambda: set_tab(home, 1), "spark", name="assist")
    row(panel, home.emoji, button("话题", lambda: add_topic(home), "hash"), home.assist, None,
        home.word_count, button("", home.copy_note, "copy", tip="复制文案"), spacing=3)
    divider(panel)
    home.photo_count = label("0 / 9", "count")
    row(panel, label("笔记配图"), home.photo_count, None,
        button("管理图片 ›", lambda: home.strip.manage()))
    home.strip = PhotoStrip(home)
    panel.addWidget(home.strip)
    divider(panel)
    row(panel, label("封面模板"), None, button("全部模板 ›", home.open_cover_template_library))
    home.templates = TemplateStrip(home)
    panel.addWidget(home.templates)
    return page


def preview_panel(home):
    panel = home.proof = ProofArea()
    layout = home.proof_layout = QVBoxLayout(panel)
    modes = QFrame()
    modes.setObjectName("mode")
    group = QHBoxLayout(modes)
    group.setSpacing(2)
    group.setContentsMargins(3, 3, 3, 3)
    home.poster_btn = button("海报预览", lambda: change_mode(home, False), "frame", name="segment")
    home.phone_btn = button("笔记效果", lambda: change_mode(home, True), "phone", name="segment")
    for item in (home.poster_btn, home.phone_btn):
        item.setCheckable(True)
        group.addWidget(item)
    home.poster_btn.setChecked(True)
    home.single_btn = button("保存当前页", home.save_page, "download", tip="保存当前页")
    home.zoom_btn = button("", lambda: zoom(home), "expand", tip="放大预览")
    row(layout, modes, None, home.single_btn, home.zoom_btn, spacing=3)
    home.image_label = PagePreview()
    home.image_label.setAccessibleName("当前页预览")
    home.display = QStackedWidget()
    home.display.setStyleSheet("QStackedWidget { background: transparent; }")
    home.display.addWidget(home.image_label)
    social = QFrame()
    social.setObjectName("social")
    card = QVBoxLayout(social)
    card.setContentsMargins(14, 13, 14, 12)
    home.review_btn = button("发布前核对", lambda: review_note(home), "check", name="assist")
    row(card, label("我的笔记"), None, home.review_btn)
    home.social_image = PagePreview()
    card.addWidget(home.social_image, 3)
    home.social_title = label("")
    home.social_title.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
    card.addWidget(home.social_title)
    home.social_body = QTextEdit()
    home.social_body.setReadOnly(True)
    home.social_body.setObjectName("socialBody")
    card.addWidget(home.social_body, 1)
    home.display.addWidget(social)
    home.prev_btn = button("", home.prev_image, "left", flat=False, tip="上一页", name="arrow")
    home.next_btn = button("", home.next_image, "right", flat=False, tip="下一页", name="arrow")
    for item in (home.prev_btn, home.next_btn):
        item.setFixedSize(33, 33)
    stage = row(layout, home.prev_btn, home.display, home.next_btn)
    layout.setStretchFactor(stage, 1)
    home.pager = QHBoxLayout()
    home.pager.setSpacing(9)
    layout.addLayout(home.pager)
    home.image_title = label("咖啡样例 · 点击上方试写", "count")
    home.image_title.setAlignment(Qt.AlignCenter)
    home.image_title.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
    home.images_only_btn = button("仅保存图片", lambda: home.export_current_note(images_only=True))
    home.reflow_btn = button("更新排版", home.layout_note)
    bottom = row(layout, home.reflow_btn, home.image_title, home.images_only_btn, spacing=1)
    bottom.setStretch(1, 1)
    return panel


def review_note(home):
    dialog = PublicationReviewDialog(home)
    dialog.exec()
    dialog.deleteLater()


def change_mode(home, social):
    home.poster_btn.setChecked(not social)
    home.phone_btn.setChecked(social)
    home.display.setCurrentIndex(int(social))
    home.display.setMaximumWidth(355 if social else 16777215)
    refresh_social(home)


def refresh_social(home):
    if not home.phone_btn.isChecked():
        return
    home.social_image.setPixmap(home.image_label.source or QPixmap())
    title, body = home.text_pair()
    home.social_title.setText(title or "未命名笔记")
    home.social_body.setPlainText(body)


def refresh_pager(home):
    layout = home.pager
    while layout.count():
        item = layout.takeAt(0)
        if item.widget():
            item.widget().hide()
            item.widget().deleteLater()
    layout.addStretch()
    start = max(0, min(len(home.images)-5, home.current_image_index-2))
    for i in range(start, min(start+5, len(home.images))):
        thumb = Miniature()
        thumb.setFixedSize(*((46, 60) if home.height() >= 625 else (32, 41)))
        thumb.pix = home.image_list[i]["pixmap"]
        thumb.setChecked(home.current_image_index == i)
        thumb.setAccessibleName(f"第 {i+1} 页")
        thumb.clicked.connect(lambda _, index=i: home.go_to_page(index))
        layout.addWidget(thumb)
    layout.addStretch()
    refresh_social(home)


def zoom(home):
    if not home.images or not home.ensure_current():
        return
    dialog = QDialog(home)
    dialog.setWindowTitle(home.image_title.text())
    dialog.resize(home.window().size())
    view = PagePreview()
    view.setPixmap(QPixmap(home.images[home.current_image_index]))
    QVBoxLayout(dialog).addWidget(view)
    dialog.exec()


def adapt(home):
    compact = home.width() < 940 or home.height() < 625
    gap = 14 if compact else 32
    home.bar.setFixedHeight(54 if compact else 66)
    home.bar.layout().setSpacing(6 if compact else 11)
    home.bar.layout().setContentsMargins(12 if compact else 22, 0, 12 if compact else 24, 0)
    home.editor_layout.setContentsMargins(gap, 6 if compact else 13, gap, 9 if compact else 18)
    home.editor_layout.setSpacing(5 if compact else 14)
    home.editor_panel.setSpacing(2 if compact else 11)
    home.subtitle_input.setStyleSheet("QTextEdit#body { font-size: 14px; }" if compact else "")
    home.title_input.setStyleSheet("QLineEdit#headline { font-size: 21px; }" if compact else "")
    home.proof_layout.setContentsMargins(9 if compact else 16, 12 if compact else 18,
                                        9 if compact else 16, 6 if compact else 10)
    home.proof_layout.setSpacing(9 if compact else 24)
    home.single_btn.setText("" if compact else "保存当前页")
    size = 46 if compact else 74
    for item in [*home.strip.items, home.strip.add]:
        item.setFixedSize(size if item is not home.strip.add else max(78, size), size)
    for item in home.templates.choices:
        item.setFixedHeight(97 if compact else min(155, max(120, home.height()//5)))
    refresh_pager(home)


def setup_workspace(home):
    home.setObjectName("workspace")
    home.setAttribute(Qt.WA_StyledBackground)
    home.setStyleSheet(STYLE)
    title_bar(home)
    split = QHBoxLayout(home)
    split.setContentsMargins(0, 0, 0, 0)
    split.setSpacing(0)
    editor = home.editor_layout = QVBoxLayout()
    split.addLayout(editor, 11)
    home.write_tab = button("笔记内容", lambda: set_tab(home, 0), name="tab")
    home.import_tab = button("导入素材", lambda: set_tab(home, 1), name="tab")
    for item in (home.write_tab, home.import_tab):
        item.setCheckable(True)
    home.write_tab.setChecked(True)
    home.history_btn = button("", home.open_draft_history, "file", tip="历史草稿（自动归档最近 15 篇）", name="history_btn")
    home.history_btn.setFocusPolicy(Qt.NoFocus)
    home.schedule_btn = button("", home.schedule_publish, "clock", tip="提醒与热点草稿")
    undo = button("", lambda: edit_action(home, "undo"), "undo", tip="撤销")
    redo = button("", lambda: edit_action(home, "redo"), "redo", tip="重做")
    undo.setFocusPolicy(Qt.NoFocus)
    redo.setFocusPolicy(Qt.NoFocus)
    home.focus_btn = button("", lambda checked: home.proof.setHidden(checked), "focus", tip="专注写作")
    home.focus_btn.setCheckable(True)
    row(editor, home.write_tab, home.import_tab, None, undo, redo, home.history_btn, home.schedule_btn, home.focus_btn, spacing=3)
    editor.addWidget(article_bar(home))
    home.tabs = QStackedWidget()
    home.tabs.addWidget(editor_panel(home))
    home.tabs.addWidget(source_panel(home))
    editor.addWidget(home.tabs, 1)
    split.addWidget(preview_panel(home), 10)
    for field in (home.title_input, home.subtitle_input, home.input_text, home.wechat_url_input, home.topics):
        palette = field.palette()
        palette.setColor(QPalette.PlaceholderText, QColor("#747784"))
        field.setPalette(palette)
    home.templates.refresh(home)
    home.image_label.setPixmap(QPixmap.fromImage(cover(0, COFFEE_TITLE, photo(SAMPLE), True, width=648)))
    home.update_button_states()
    adapt(home)
    home.title_input.setFocus()
