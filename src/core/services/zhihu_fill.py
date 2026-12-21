"""Assist with a single visible Zhihu article. Never activate publish controls."""
import re
from time import monotonic
from urllib.parse import urlsplit

from src.core.services.desktop_fill import BLOCKING, FAILURE, FillStopped, _unique, _value


_TITLE = 'textarea[placeholder*="标题"]:visible, input[placeholder*="标题"]:visible'
_BODY = ('.public-DraftEditor-content[contenteditable="true"]:visible, '
         '.DraftEditor-root [contenteditable="true"]:visible, .ProseMirror[contenteditable="true"]:visible')
# A cover picker is not an article image picker. Don't guess based on file type alone.
_TOOLBAR = (':is(.RichTextEditor-toolbar, .Editable-toolbar, .DraftEditor-toolbar, '
            '[role="toolbar"], .RichTextEditor-image)')
_PICKER = _TOOLBAR + ' input[type="file"][accept*="image" i]'
_IMAGE_BUTTON = (_TOOLBAR + ' button[type="button"]:is([aria-label="图片"], [aria-label="插入图片"], '
                 '[title="图片"], [title="插入图片"], [data-tooltip="图片"]):visible')
_MEDIA = "img, video, iframe, figure, [data-block-type='atomic']"


def is_zhihu_login(url):
    parsed = urlsplit(url)
    return (parsed.scheme == "https" and parsed.netloc in ("www.zhihu.com", "zhuanlan.zhihu.com")
            and parsed.path.rstrip("/") == "/signin")


def _check(page, cancelled, path):
    if cancelled() or page.is_closed():
        raise FillStopped("填写已停止。")
    url = urlsplit(page.url)
    current = url.path.rstrip("/")
    if (url.scheme != "https" or url.netloc != "zhuanlan.zhihu.com"
            or not re.fullmatch(r"/write|/p/[0-9]+/edit", current)
            or (path and path != "/write" and current != path)):
        raise FillStopped("请在知乎「写文章」的空白编辑页确认账号。未继续填写。")
    if page.locator(BLOCKING).count() or page.locator(FAILURE).first.is_visible():
        raise FillStopped("知乎页面有弹窗、验证或上传异常。请在网页检查，助手不会重试。")
    return current


def _body_text(body):
    # Draft.js stores each paragraph, even an empty one, in its own block.
    blocks = body.evaluate("""el => Array.from(el.querySelectorAll('[data-block="true"]'),
                              block => block.textContent)""")
    return "\n".join(blocks).replace("\xa0", " ").strip() if blocks else _value(body)


def _require_blank(page, body):
    if (_body_text(body) or body.query_selector(_MEDIA)
            or page.locator(".Post-Cover img:visible, .WriteCover img:visible").count()):
        raise FillStopped("知乎已有正文或配图。请保留原稿，另开一篇空白文章。")


def _image_picker(page, cancelled, path):
    from playwright.sync_api import TimeoutError as BrowserTimeout

    picker = _unique(page, _PICKER)
    if picker:
        return picker
    # Some versions create the file input only when the article toolbar is used.
    button = _unique(page, _IMAGE_BUTTON)
    if not button or button.evaluate("el => !!el.closest('[class*=cover i], a') || el.disabled"):
        return None
    _check(page, cancelled, path)
    try:
        with page.expect_file_chooser(timeout=1800) as pending:
            button.click(timeout=1500)
        picker = pending.value.element
        if "image" in (picker.get_attribute("accept") or "").lower():
            return picker
    except BrowserTimeout:
        return None


def _anchor_line(body, anchor):
    # Use the editor's current text, never a saved numeric paragraph offset.
    handle = body.evaluate_handle("""(el, text) => {
        const blocks = el.querySelectorAll('[data-block="true"]');
        const nodes = Array.from(blocks.length ? blocks : el.childNodes);
        const matches = nodes.filter(n => n.textContent.replaceAll('\\u00a0', ' ').trim() === text);
        return matches.length === 1 ? matches[0] : null;
    }""", anchor)
    if not handle.as_element():
        raise FillStopped("正文已填写，无法定位图注。请手动插图，助手不会重试。")
    return handle.as_element()


def _insert_figures(page, body, note, path, cancelled, message):
    # Work backwards so inserting one image cannot shift a later target.
    if body.query_selector(_MEDIA):
        raise FillStopped("正文中已有图片，已停止。请核对当前草稿。")
    for anchor in note.image_anchors:
        _anchor_line(body, anchor)
    pairs = list(zip(note.images, note.image_anchors))
    for count, (src, anchor) in enumerate(reversed(pairs), 1):
        message(f"正在按图注插图（{count} / {len(pairs)}）。请暂时不要操作网页。")
        path = _check(page, cancelled, path)
        body.focus()
        target = _anchor_line(body, anchor)
        target.evaluate("""el => {
            const range = document.createRange();
            range.selectNodeContents(el);
            range.collapse(true);
            const selection = window.getSelection();
            selection.removeAllRanges();
            selection.addRange(range);
        }""")
        picker = _image_picker(page, cancelled, path)
        if (not picker or picker.evaluate("el => !!el.closest('[class*=cover i]') || el.disabled")
                or len(body.query_selector_all("img")) != count-1):
            raise FillStopped("无法确认配图入口。请在知乎检查图文并手动补图。")
        path = _check(page, cancelled, path)
        picker.set_input_files(src)
        deadline = monotonic() + 15
        while monotonic() < deadline:
            path = _check(page, cancelled, path)
            if len(body.query_selector_all("img")) == count:
                break
            page.wait_for_timeout(200)
        else:
            raise FillStopped("未确认配图已插入。请在知乎检查图文，助手不会重试。")
        target = _anchor_line(body, anchor)
        if not body.evaluate("""(el, line) => {
            const images = el.querySelectorAll('img');
            const range = document.createRange();
            range.setStartAfter(images[0]);
            range.setEndBefore(line);
            return !!(images[0].compareDocumentPosition(line) & Node.DOCUMENT_POSITION_FOLLOWING)
                && !range.toString().trim();
        }""", target):
            raise FillStopped("网站插入的图片位置与图注不符。请手动检查，已停止继续添加图片。")
        if _body_text(body).split() != note.body.split():
            raise FillStopped("插图后正文内容变化，已停止。请在知乎核对。")
    return len(pairs)


def fill_zhihu(page, note, cancelled, message):
    note.validate_text()
    note.validate_images()
    if note.image_anchors:
        anchors = note.image_anchors
        lines = note.body.splitlines()
        if (len(anchors) != len(note.images) or any(not a or lines.count(a) != 1 for a in anchors)
                or len(set(anchors)) != len(anchors)
                or list(anchors) != sorted(anchors, key=lines.index)):
            raise FillStopped("图注已被修改或顺序不明确。请先导出检查，或选原图放在文末。")
    path = _check(page, cancelled, None)
    title = _unique(page, _TITLE)
    body = _unique(page, _BODY)
    if not title or not body:
        raise FillStopped("没有识别到知乎文章标题和正文。请等编辑器加载完成，或改用复制和导出。")
    if _value(title):
        raise FillStopped("知乎已有标题。请保留原稿，另开一篇空白文章。")
    _require_blank(page, body)
    limit = title.evaluate("el => el.maxLength")
    if limit >= 0 and len(note.title.encode("utf-16-le")) // 2 > limit:
        raise FillStopped("标题超过知乎编辑框的长度限制，请缩短后再填。")
    message("正在填写知乎文章，请暂时不要操作网页。")
    path = _check(page, cancelled, path)
    if _value(title):
        raise FillStopped("知乎标题已变化，请在网页检查。")
    title.fill(note.title)
    body.focus()
    _require_blank(page, body)
    if _value(title) != note.title:
        raise FillStopped("知乎标题与原稿不一致，已停止。请在网页核对。")
    for index, line in enumerate(note.body.split("\n")):
        path = _check(page, cancelled, path)
        if not body.evaluate("el => el.isConnected && el.contains(document.activeElement)"):
            raise FillStopped("知乎正文失去焦点，已停止。请在网页核对。")
        if index:
            page.keyboard.press("Enter")
            path = _check(page, cancelled, path)
            if not body.evaluate("el => el.isConnected && el.contains(document.activeElement)"):
                raise FillStopped("页面焦点变化，请在知乎核对已填写的部分。")
        if line:
            page.keyboard.insert_text(line)
    path = _check(page, cancelled, path)
    if _body_text(body) != note.body.replace("\xa0", " ").strip() or _value(title) != note.title:
        raise FillStopped("知乎页面的文字或换行与原稿不一致。请在网页核对，未继续添加配图。")
    if not note.images:
        return 0

    if note.image_anchors:
        return _insert_figures(page, body, note, path, cancelled, message)
    message("标题和正文已填写，正在检查知乎正文的配图入口。")
    picker = _image_picker(page, cancelled, path)
    if (not picker or picker.evaluate("el => !!el.closest('[class*=cover i]') || el.disabled")
            or (len(note.images) > 1 and picker.get_attribute("multiple") is None)
            or body.query_selector(_MEDIA)):
        raise FillStopped("文字已填入。未确认正文配图入口，请在知乎手动添加图片。")
    path = _check(page, cancelled, path)
    picker.set_input_files(list(note.images))
    deadline = monotonic() + 15
    while monotonic() < deadline:
        path = _check(page, cancelled, path)
        if len(body.query_selector_all("img")) == len(note.images):
            return len(note.images)
        page.wait_for_timeout(250)
    raise FillStopped("文字已填入，未能确认全部配图。请在知乎核对图片，避免重复上传。")
