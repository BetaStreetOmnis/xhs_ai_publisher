"""Shared native desktop theme and the line icons from the approved studio design."""
from PyQt5.QtCore import Qt, QSize
from PyQt5.QtGui import QIcon, QPixmap, QPainter
from PyQt5.QtSvg import QSvgRenderer
from PyQt5.QtWidgets import QToolButton, QVBoxLayout, QWidget

from src.core.ui.qt_font import get_ui_text_font_family_css

RED = "#e91c40"
PATHS = {
    "check": "M5 12l5 5L20 7",
    "file": "M6 3h8l5 5v13H5V3h1m7 1v5h5M9 13h6m-6 4h4",
    "frame": "M5 3h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2M3 17l6-6 4 4 3-3 5 5M8 7h.01",
    "phone": "M8 2h8a2 2 0 0 1 2 2v16a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2M11 18h2",
    "focus": "M8 3H4v4m12-4h4v4M4 17v4h4m8 0h4v-4M8 12h8",
    "write": "M12 4H5a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2h13a2 2 0 0 0 2-2v-7M9 15l1-4 8-8a2.1 2.1 0 0 1 3 3l-8 8-4 1Zm7-10 3 3",
    "coffee": "M3 9h14v6a5 5 0 0 1-5 5H8a5 5 0 0 1-5-5zM17 10h2a3 3 0 0 1 0 6h-2M6 3v2m4-2v2m4-2v2",
    "plus": "M12 4v16M4 12h16",
    "download": "M12 3v12m-5-5 5 5 5-5M4 15v4a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-4",
    "grid": "M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z",
    "flame": "M11 2c4 3 6 6 5 10 2-1 3-3 3-4 5 8-1 14-7 14a8 8 0 0 1-7-12c1 2 2 3 3 3-1-5 4-6 3-11zM12 22c-4-1-3-5 0-7 3 2 4 6 0 7z",
    "clock": "M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0M12 7v5l3.5 2",
    "tools": "M3 8h18v12H3zM8 8V5a1 1 0 0 1 1-1h6a1 1 0 0 1 1 1v3M3 13h18M8 12v3m8-3v3",
    "gear": "M9 3h6l.8 2.2 2 1.2 2.2-.2 2.5 4.4-1.7 1.7v2l1.2 1.3-2.6 4.1-2.4-.6-1.7 1-.6 1.6H9.4L8.5 20l-1.8-1-2.1.5-2.5-4.3 1.5-1.6v-2.8L2 9.5l2.5-4.2 2.3.6 1.5-1ZM15.4 12.5a3.4 3.4 0 1 1-6.8 0 3.4 3.4 0 1 1 6.8 0",
    "undo": "M9 5 3 11l6 6M3 11h11c4 0 6.5 3 7 7",
    "redo": "M15 5l6 6-6 6m6-6H10c-4 0-6.5 3-7 7",
    "smile": "M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0M8.5 14a4 4 0 0 0 7 0M9 9h.1m5.9 0h.1",
    "hash": "M10 3 6 21M18 3l-4 18M4 9h17M3 15h17",
    "copy": "M9 9h11v12H9zM15 6V3H4v12h2",
    "spark": "m10 4 2.3 6.7L19 13l-6.7 2.3L10 22l-2.3-6.7L1 13l6.7-2.3zM19 2v6m-3-3h6",
    "right": "m9 5 7 7-7 7",
    "left": "m15 5-7 7 7 7",
    "expand": "M4 9V4h5m6 0h5v5m0 6v5h-5M9 20H4v-5",
}


def icon(name, color="#555966"):
    result = QIcon()
    for state, ink in [(QIcon.Off, color), (QIcon.On, RED)]:
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
               f'<path d="{PATHS[name]}" stroke="{ink}" stroke-width="1.85" fill="none" '
               'stroke-linejoin="round" stroke-linecap="round"/></svg>')
        pixmap = QPixmap(64, 64)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        QSvgRenderer(svg.encode()).render(painter)
        painter.end()
        result.addPixmap(pixmap, QIcon.Normal, state)
    return result


def sidebar(window):
    rail = QWidget()
    rail.setObjectName("sidebar")
    rail.setFixedWidth(80)
    layout = QVBoxLayout(rail)
    layout.setContentsMargins(9, 14, 9, 12)
    layout.setSpacing(6)
    window.sidebar_buttons = []
    for index, (title, glyph) in enumerate([
        ("写笔记", "write"), ("设置", "gear"), ("模板库", "grid"),
        ("热榜", "flame"), ("工具箱", "tools"), ("提醒", "clock"),
    ]):
        button = QToolButton()
        button.setText(title)
        button.setIcon(icon(glyph))
        button.setIconSize(QSize(22, 22))
        button.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        button.setCheckable(True)
        button.setChecked(index == 0)
        button.setFixedSize(61, 60)
        button.setCursor(Qt.PointingHandCursor)
        button.clicked.connect(lambda _, i=index: window.switch_page(i))
        window.sidebar_buttons.append(button)
    for index in (0, 2, 3, 5, 4):
        layout.addWidget(window.sidebar_buttons[index])
    layout.addStretch()
    layout.addWidget(window.sidebar_buttons[1])
    return rail


def stylesheet():
    return """
    QMainWindow, QDialog, QStackedWidget, QScrollArea, QScrollArea > QWidget > QWidget {
        background: white; border: none;
    }
    QWidget { color: #23252e; font-family: FONT; font-size: 13px; }
    QLabel { background: transparent; border: none; }
    QLabel#pageTitle { font-weight: bold; font-size: 20px; }
    QFrame#studioBar { background: white; border-bottom: 1px solid #e9e9ef; }
    QLabel#brand { font-size: 17px; font-weight: bold; }
    QLabel#logo { background: #fa2345; border-radius: 9px; }
    QLabel#subtle { color: #6b6e7b; font-size: 12px; }
    QWidget#sidebar { background: #fcfcfe; border-right: 1px solid #e8e9ee; }
    #sidebar QToolButton { border: 1px solid transparent; border-radius: 12px;
        color: #5c606d; font-weight: 600; font-size: 12px; background: transparent; }
    #sidebar QToolButton:hover { background: #f1f1f5; }
    #sidebar QToolButton:checked { color: #e5193b; background: #ffedf0; }
    QPushButton { border: 1px solid #dddfe6; background: white; font-weight: 500;
        padding: 7px 12px; border-radius: 8px; }
    QPushButton:hover { background: #f6f6fa; border-color: #c9cbd4; }
    QPushButton:pressed { background: #f1f1f5; }
    QPushButton[flat="true"] { color: #565967; background: transparent; border-color: transparent; padding: 5px; }
    QPushButton[flat="true"]:hover { background: #f1f1f5; }
    QPushButton[primary="true"] { color: white; background: #ed2142; border-color: #ed2142;
        font-weight: bold; padding: 8px 18px; }
    QPushButton[primary="true"]:hover { background: #d51434; border-color: #d51434; }
    QPushButton:disabled, QPushButton[primary="true"]:disabled {
        color: #767985; background: #eeeff3; border-color: transparent; }
    QLineEdit, QTextEdit, QComboBox, QSpinBox, QDateTimeEdit, QListWidget, QTableWidget {
        padding: 7px; background: white; border: 1px solid #dfe1e8; border-radius: 7px;
        selection-background-color: #ffe0e7; selection-color: #32151c;
    }
    QLineEdit:focus, QTextEdit:focus, QComboBox:focus, QPushButton:focus, QToolButton:focus,
    #sidebar QToolButton:focus { border-color: #ed647a; }
    QGroupBox { border: 1px solid #e6e7ed; border-radius: 10px; margin-top: 14px;
        padding: 8px; background: white; font-weight: 600; }
    QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 6px; }
    QTabWidget::pane { border: none; border-top: 1px solid #e9e9ee; background: white; }
    QTabBar::tab { padding: 12px 16px; color: #626675; background: white; border-bottom: 2px solid transparent; }
    QTabBar::tab:selected { color: #20222b; border-bottom-color: #f42b49; font-weight: bold; }
    QTabBar::tab:hover { color: #d31639; }
    QListWidget::item { padding: 7px; border-radius: 6px; }
    QListWidget::item:selected { background: #ffedf0; color: #c71734; }
    QHeaderView::section { background: #f7f7fa; padding: 7px; border: none; color: #606371; }
    QTableWidget { gridline-color: #edecf1; }
    QScrollBar:vertical { background: transparent; width: 10px; margin: 0; }
    QScrollBar:horizontal { background: transparent; height: 10px; margin: 0; }
    QScrollBar::handle { background: #d1d2dc; border-radius: 4px; min-height: 26px; min-width: 26px; }
    QScrollBar::handle:hover { background: #a8aab8; }
    QScrollBar::add-line, QScrollBar::sub-line { height: 0; width: 0; }
    QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
    """.replace("FONT", get_ui_text_font_family_css())
