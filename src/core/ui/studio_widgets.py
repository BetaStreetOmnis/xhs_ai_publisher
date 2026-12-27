"""Photo strip and proofing widgets for the native note editor."""
from PyQt5.QtCore import Qt, QRectF, QSize, pyqtSignal
from PyQt5.QtGui import QColor, QIcon, QPainter, QPainterPath, QPixmap, QPen
from PyQt5.QtWidgets import (
    QAbstractButton, QAbstractItemView, QDialog, QDialogButtonBox, QFileDialog,
    QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QLineEdit, QPushButton,
    QSizePolicy, QVBoxLayout, QWidget,
)

from src.core.services.photo_layout import STYLES, SAMPLE, cover, photo
from src.core.services.note_export import COFFEE_TITLE
from src.core.ui.studio_theme import icon, ACCENT


def button(title, slot, glyph=None, *, tip="", flat=True, primary=False, name=""):
    item = QPushButton(title)
    item.setObjectName(name)
    item.setProperty("flat", flat and not primary)
    item.setProperty("primary", primary)
    if glyph:
        item.setIcon(icon(glyph, "white" if primary else ACCENT if glyph == "spark" else "#555966"))
        item.setIconSize(QSize(17, 17))
    if tip:
        item.setToolTip(tip)
    item.setAccessibleName(tip or title)
    item.setCursor(Qt.PointingHandCursor)
    item.clicked.connect(slot)
    return item


class Topics(QLineEdit):
    """Show a single editable field as separate topic labels while reading."""

    def paintEvent(self, event):
        tokens = self.text().split()
        if not tokens or self.hasFocus():
            return super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        x = 0
        for token in tokens:
            word = token.replace("#", "# ", 1)
            width = min(self.width()-x, self.fontMetrics().horizontalAdvance(word)+18)
            if width < 22:
                break
            p.setBrush(QColor("#f1f4f9"))
            p.setPen(Qt.NoPen)
            p.drawRoundedRect(x, 1, width, self.height()-2, 6, 6)
            p.setPen(QColor("#3f5981"))
            p.drawText(x, 0, width, self.height(), Qt.AlignCenter,
                       self.fontMetrics().elidedText(word, Qt.ElideRight, width-12))
            x += width+8
        p.end()


class ProofArea(QWidget):
    def paintEvent(self, event):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#f6f6f8"))
        p.setPen(QColor("#e0e1e7"))
        p.drawLine(0, 0, 0, self.height())
        for y in range(8, self.height(), 16):
            for x in range(8, self.width(), 16):
                p.drawPoint(x, y)
        p.end()


def rounded_photo(p, pix, rect, radius):
    path = QPainterPath()
    path.addRoundedRect(rect, radius, radius)
    p.save()
    p.setClipPath(path)
    p.drawPixmap(rect, pix, QRectF(pix.rect()))
    p.restore()


class PagePreview(QLabel):
    def __init__(self):
        super().__init__()
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        self.setAlignment(Qt.AlignCenter)
        self.setWordWrap(True)
        self.source = None

    def setPixmap(self, pixmap):
        self.source = pixmap
        self.clear()
        self.update()

    def paintEvent(self, event):
        if not self.source or self.source.isNull():
            return super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        size = self.source.size().scaled(self.size(), Qt.KeepAspectRatio)
        rect = QRectF(0, 0, size.width(), size.height())
        rect.moveCenter(QRectF(self.rect()).center())
        rounded_photo(p, self.source, rect, 9)
        p.end()


class Miniature(QAbstractButton):
    def __init__(self, title="", selectable=True):
        super().__init__()
        self.setText(title)
        self.setAccessibleName(title)
        self.setCheckable(selectable)
        self.setCursor(Qt.PointingHandCursor)
        self.pix = QPixmap()
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        h = self.height() - (24 if self.text() else 0)
        size = self.pix.size().scaled(max(1, self.width()-6), max(1, h-6), Qt.KeepAspectRatio)
        box = QRectF((self.width()-size.width())/2, (h-size.height())/2, size.width(), size.height())
        rounded_photo(p, self.pix, box, 6)
        if self.isChecked() or self.hasFocus() or self.underMouse():
            p.setPen(QPen(QColor(ACCENT if self.isChecked() else "#ababb8"), 2))
            p.drawRoundedRect(box.adjusted(-2, -2, 2, 2), 8, 8)
        if self.text():
            if self.isChecked():
                x = int(box.right()) - 21
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(ACCENT))
                p.drawEllipse(x, 7, 17, 17)
                p.drawPixmap(x+2, 9, 13, 13, icon("check", "white").pixmap(26, 26))
            p.setPen(QColor(ACCENT if self.isChecked() else "#515563"))
            f = self.font()
            f.setPixelSize(12)
            f.setBold(self.isChecked())
            p.setFont(f)
            p.drawText(0, h, self.width(), 24, Qt.AlignCenter, self.text())
        p.end()


class TemplateStrip(QWidget):
    def __init__(self, home):
        super().__init__()
        self.cache_key = None
        self.choices = []
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)
        for i, name in enumerate(STYLES):
            choice = Miniature(name)
            choice.clicked.connect(lambda _, n=i: home.select_style(n))
            row.addWidget(choice, 1)
            self.choices.append(choice)

    def refresh(self, home):
        path = home.photos[0] if home.photos else SAMPLE
        title = home.title_input.text() or COFFEE_TITLE
        sample = home.sample_photo or not home.photos
        key = (path, title, sample)
        if self.cache_key != key:
            try:
                img = photo(path, 540)
            except ValueError:
                return
            try:
                for i, item in enumerate(self.choices):
                    item.pix = QPixmap.fromImage(cover(i, title, img, sample, width=216))
                    item.update()
            except ValueError:
                self.cache_key = None
                return
            self.cache_key = key
        for i, item in enumerate(self.choices):
            item.setChecked(home.photo_style == i)


class PhotoStrip(QWidget):
    dropped = pyqtSignal(list)

    def __init__(self, home):
        super().__init__()
        self.home = home
        self.setAcceptDrops(True)
        self.dropped.connect(home.add_photos)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(9)
        self.items = []
        for index in range(4):
            item = Miniature(selectable=False)
            item.clicked.connect(self.manage)
            row.addWidget(item)
            self.items.append(item)
        self.add = button("添加图片", self.choose, "plus", flat=False, name="addPhoto")
        row.addWidget(self.add)
        self.hint = QLabel("拖入图片，或点击添加\n支持 JPG、PNG、WebP")
        self.hint.setObjectName("subtle")
        row.addWidget(self.hint)
        row.addStretch()
        self.paths = None
        self.refresh()

    def refresh(self):
        paths = self.home.photos
        if self.paths == paths:
            return
        self.paths = list(paths)
        self.add.setEnabled(len(paths) < 9)
        self.hint.setVisible(len(paths) < 2)
        for i, item in enumerate(self.items):
            item.setVisible(i < len(paths))
            if i < len(paths):
                item.setAccessibleName("管理封面" if not i else f"管理配图 {i+1}")
                try:
                    pix = QPixmap.fromImage(photo(paths[i], 224))
                    d = min(pix.width(), pix.height())
                    item.pix = pix.copy((pix.width()-d)//2, (pix.height()-d)//2, d, d)
                except ValueError:
                    item.pix = QPixmap()
                item.update()

    def dragEnterEvent(self, event):
        if any(url.isLocalFile() for url in event.mimeData().urls()):
            event.acceptProposedAction()

    def dropEvent(self, event):
        self.dropped.emit([u.toLocalFile() for u in event.mimeData().urls() if u.isLocalFile()])
        event.acceptProposedAction()

    def choose(self, checked=False, *, style=None):
        paths, _ = QFileDialog.getOpenFileNames(self, "添加图片", "", "图片 (*.jpg *.jpeg *.png *.webp)")
        if paths:
            self.home.add_photos(paths, style)

    def manage(self):
        if not self.home.photos:
            self.choose()
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("管理图片")
        dialog.resize(420, 450)
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel("拖动调整顺序，第一张用作封面。"))
        pictures = QListWidget()
        pictures.setDragDropMode(QAbstractItemView.InternalMove)
        pictures.setIconSize(QSize(60, 60))
        for i, path in enumerate(self.home.photos):
            item = QListWidgetItem(QIcon(path), f"配图 {i+1}")
            item.setData(Qt.UserRole, i)
            pictures.addItem(item)
        layout.addWidget(pictures)
        pictures.setCurrentRow(0)
        actions = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        remove = actions.addButton("移除选中", QDialogButtonBox.ActionRole)
        remove.clicked.connect(lambda: pictures.takeItem(pictures.currentRow()))
        actions.accepted.connect(dialog.accept)
        actions.rejected.connect(dialog.reject)
        layout.addWidget(actions)
        if dialog.exec() == QDialog.Accepted:
            order = [pictures.item(i).data(Qt.UserRole) for i in range(pictures.count())]
            self.home.set_photos([self.home.photos[i] for i in order],
                                 self.home.sample_photo and order[:1] == [0])
