"""Single-note handoff to a visible creator page. No login or submit actions."""
from dataclasses import dataclass
import re
from pathlib import Path
from time import monotonic
from urllib.parse import urlsplit

from PIL import Image

CREATOR_ORIGIN = "https://creator.xiaohongshu.com"
EDITOR_PATH = "/publish/publish"
EDITOR_URL = CREATOR_ORIGIN + EDITOR_PATH + "?target=image"
TITLE = 'input[placeholder*="标题"]:visible, input.d-text:visible, textarea[placeholder*="标题"]:visible'
BODY = ('.ProseMirror[contenteditable="true"]:visible, .ql-editor[contenteditable="true"]:visible, '
        '[contenteditable="true"][data-placeholder*="正文"]:visible, textarea[placeholder*="正文"]:visible')
IMAGE_INPUT = ('input[type="file"][accept*="image" i], input[type="file"][accept*=".jpg" i], '
               'input[type="file"][accept*=".png" i], input[type="file"][accept*=".jpeg" i]')
IMAGE_TAB = '.creator-tab:visible:not(button):not(a), [role="tab"]:visible:not(button):not(a), button[type="button"][role="tab"]:visible'
PREVIEWS = '.img-preview-area .img-preview:visible, .upload-image .img-preview:visible, .image-list .image-item:visible'
BLOCKING = ('[role="dialog"]:visible, .el-dialog:visible, .ant-modal:visible, '
            'iframe[src*="captcha"]:visible, .login-container:visible, .captcha:visible')
FAILURE = 'text=/^(上传失败|图片上传失败|上传出错|重新上传|请完成验证|登录已失效)/'


class FillStopped(Exception):
    """Safe, actionable message for the author. Never include browser traces or credentials."""


@dataclass(frozen=True)
class Note:
    title: str
    body: str
    images: tuple[str, ...]
    image_anchors: tuple[str, ...] = ()

    def validate_text(self):
        if not self.title.strip() or not self.body.strip():
            raise FillStopped("请先填写标题和正文。")

    def validate(self):
        self.validate_text()
        if len(self.title) > 20 or len(self.body) > 1000:
            raise FillStopped("标题请控制在 20 字以内，正文和话题共 1000 字以内。不会自动截断。")
        if not 1 <= len(self.images) <= 18:
            raise FillStopped("一次可填写 1 到 18 张图片。请调整页数或导出后自行处理。")
        self.validate_images()

    def validate_images(self):
        for index, path in enumerate(self.images, 1):
            try:
                with Image.open(path) as image:
                    if image.format not in {"JPEG", "PNG", "WEBP"}:
                        raise ValueError
                    image.verify()
            except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as error:
                raise FillStopped(f"第 {index} 张图片无法使用，请检查 JPG、PNG 或 WebP 原图。") from error


def creator_path(url):
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.netloc != "creator.xiaohongshu.com":
        return ""
    return parsed.path.rstrip("/")


def _guard(page, cancelled):
    if cancelled() or page.is_closed():
        raise FillStopped("填写已停止。")
    if creator_path(page.url) != EDITOR_PATH:
        raise FillStopped("当前不是创作中心图文页。请在浏览器中自行登录，打开「上传图文」。")
    if page.locator(BLOCKING).count() or page.locator(FAILURE).first.is_visible():
        raise FillStopped("页面有弹窗、验证或上传异常，已停止。请在浏览器中核对。")


def _unique(page, selector):
    matches = page.locator(selector)
    count = matches.count()
    if count > 1:
        raise FillStopped("页面有多个相似控件，已停止，请手动填写。")
    return matches.element_handle(timeout=1500) if count else None


def _value(field):
    # Chromium innerText collapses spaces and counts a blank <div><br></div> twice.
    value = field.evaluate(r"""el => {
        if (!el.isContentEditable) return el.value;
        const read = node => {
            if (node.nodeType === Node.TEXT_NODE) return node.data;
            if (node.nodeName === 'BR') return '\n';
            const nodes = Array.from(node.childNodes);
            if (nodes.length === 1 && nodes[0].nodeName === 'BR') return '';
            return nodes.map((child, i) => {
                const block = child.nodeName === 'P' || child.nodeName === 'DIV';
                return (block && i ? '\n' : '') + read(child);
            }).join('');
        };
        return read(el);
    }""")
    return value.replace("\r\n", "\n").replace("\xa0", " ").strip()


def _empty(field):
    if field and _value(field):
        raise FillStopped("创作中心已有文字，已停止以保留原稿。请在空白图文页重试。")


def _image_input(page, cancelled):
    _guard(page, cancelled)
    _empty(_unique(page, TITLE))
    _empty(_unique(page, BODY))
    if page.locator(PREVIEWS).count():
        raise FillStopped("该页面已有图片，已停止。请先核对原稿。")
    tabs = page.locator(IMAGE_TAB).filter(has_text=re.compile(r"^\s*(上传图文|图文)\s*$"))
    if tabs.count() > 1:
        raise FillStopped("图文入口不唯一，已停止，请手动选择图文。")
    if tabs.count() == 1:
        tab = tabs.element_handle(timeout=1500)
        if (tab.get_attribute("aria-selected") != "true"
                and "active" not in (tab.get_attribute("class") or "").split()):
            _guard(page, cancelled)
            if not tab.evaluate("el => !el.closest('a,button[type=submit],form')"):
                raise FillStopped("无法确认图文标签，已停止。")
            tab.click(timeout=3000)
    deadline = monotonic() + 8
    while monotonic() < deadline:
        _guard(page, cancelled)
        field = _unique(page, IMAGE_INPUT)
        if field:
            return field
        page.wait_for_timeout(200)
    raise FillStopped("找不到图文上传入口，请确认已选择「上传图文」。")


def fill_editor(page, note, cancelled, progress, timeout=60):
    """Called once after the author confirms the account. Never retry an upload."""
    uploader = _image_input(page, cancelled)
    _empty(_unique(page, TITLE))
    _empty(_unique(page, BODY))
    if page.locator(PREVIEWS).count() or uploader.evaluate("el => el.files.length"):
        raise FillStopped("该页面已有图片，已停止。请先核对原稿。")
    if uploader.evaluate("el => /video/i.test(el.accept)"):
        raise FillStopped("当前上传控件也接受视频，无法确认是图文入口。请手动选择图文。")
    if not uploader.is_enabled() or (len(note.images) > 1 and uploader.get_attribute("multiple") is None):
        raise FillStopped("当前页面不支持一次上传所选图片，请手动处理。")

    progress("正在上传图片，请保持创作中心页面打开…")
    _guard(page, cancelled)
    # An element handle stays bound to this document and cannot follow an unrelated navigation.
    uploader.set_input_files(list(note.images), timeout=12000)
    deadline = monotonic() + timeout
    while monotonic() < deadline:
        _guard(page, cancelled)
        title, body = _unique(page, TITLE), _unique(page, BODY)
        count = page.locator(PREVIEWS).count()
        loading = page.locator('[role="progressbar"]:visible, .uploading:visible').count()
        if title and body and not loading and count in (0, len(note.images)):
            break
        page.wait_for_timeout(250)
    else:
        raise FillStopped("图片或编辑区未就绪。请检查浏览器中的图片，不会自动重传。")

    progress("正在填写标题和正文…")
    _guard(page, cancelled)
    _empty(title)
    _empty(body)
    _guard(page, cancelled)
    title.fill(note.title, timeout=3000)
    _guard(page, cancelled)
    _empty(body)
    _guard(page, cancelled)
    body.fill(note.body, timeout=3000)
    page.wait_for_timeout(450)
    _guard(page, cancelled)
    if _value(title) != note.title.strip() or _value(body) != note.body.strip():
        raise FillStopped("网页上的文字与原稿有差异，请手动检查换行、话题及字数。")
    count = page.locator(PREVIEWS).count()
    if count and count != len(note.images):
        raise FillStopped("网页预览图片数量与原稿不一致，请手动核对，不会自动重传。")
    return count


def launch_browser(playwright):
    from playwright.sync_api import Error

    for channel in ("chrome", "msedge", None):
        if channel is None and not Path(playwright.chromium.executable_path).is_file():
            continue
        try:
            return playwright.chromium.launch(channel=channel, headless=False,
                                              chromium_sandbox=True, timeout=12000)
        except Error:
            continue
    raise FillStopped("未能启动浏览器。请安装 Chrome 或 Edge，或使用「导出笔记」。")


def prepare_editor(page):
    """Allow a normal landing-page redirect after the author manually logs in."""
    if creator_path(page.url) in ("/new/home", "/home"):
        page.goto(EDITOR_URL, wait_until="domcontentloaded", timeout=15000)
    if creator_path(page.url) != EDITOR_PATH:
        raise FillStopped("请先在打开的浏览器中登录小红书创作中心，再进入「上传图文」。")
