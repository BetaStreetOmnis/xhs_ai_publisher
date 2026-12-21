"""Offline browser fixtures. No requests reach Zhihu."""
import pytest
from PIL import Image
from playwright.sync_api import sync_playwright

from src.core.services.desktop_fill import FillStopped, Note
from src.core.services.platform_draft import ZHIHU_WRITE
from src.core.services.zhihu_fill import fill_zhihu, is_zhihu_login

pytestmark = pytest.mark.browser

EDITOR = """<!doctype html><meta charset="utf-8">
<form>
<div class="Post-Cover"><input type=file accept="image/*"></div>
<textarea placeholder="请输入标题（最多 100 个字）" maxlength="100"></textarea>
<div class="RichTextEditor-toolbar">
<input id="picker" hidden type=file multiple accept="image/*">
</div>
<div class="public-DraftEditor-content" contenteditable="true" style="min-height:30px"></div>
<button type="submit">发布</button>
</form>
<script>
window.sent = 0;
window.uploads = 0;
const editor = document.querySelector('[contenteditable]');
document.querySelector('form').onsubmit = e => {e.preventDefault(); sent++};
document.querySelector('textarea').oninput = () => history.replaceState({}, '', '/p/1234/edit');
document.querySelector('#picker').onchange = e => {
    uploads++;
    for (const file of e.target.files) {
        const img = document.createElement('img');
        img.alt = file.name;
        editor.appendChild(img);
    }
};
</script>"""


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as engine:
        web = engine.chromium.launch(headless=True, chromium_sandbox=True)
        yield web
        web.close()


@pytest.fixture
def page(browser):
    context = browser.new_context(service_workers="block")
    context.route("**/*", lambda r: r.fulfill(status=200, content_type="text/html", body=EDITOR)
                  if r.request.is_navigation_request() else r.abort())
    page = context.new_page()
    page.goto(ZHIHU_WRITE)
    yield page
    assert page.evaluate("sent") == 0
    assert page.locator(".Post-Cover input").evaluate("el => el.files.length") == 0
    context.close()


@pytest.fixture
def note(tmp_path):
    files = []
    for i in (1, 2):
        path = tmp_path / f"照片{i}.jpg"
        Image.new("RGB", (12, 10)).save(path)
        files.append(str(path))
    return Note("这是一篇比小红书标题更长的知乎文章，写写咖啡", "今天 ☕\n\n一段文字。\n最后一行", tuple(files))


def fill(page, note):
    return fill_zhihu(page, note, lambda: False, lambda _: None)


def test_article_and_pictures_without_submission(page, note):
    assert fill(page, note) == 2
    assert page.locator("textarea").input_value() == note.title
    assert page.evaluate("uploads") == 1
    assert page.locator("[contenteditable] img").evaluate_all("imgs => imgs.map(img => img.alt)") == [
        "照片1.jpg", "照片2.jpg"]
    with pytest.raises(FillStopped):
        fill(page, note)
    assert page.evaluate("uploads") == 1


def test_text_only_worker(page, note):
    from playwright.sync_api import Error
    from src.core.pages.desktop_fill_dialog import FillWorker

    worker = FillWorker(Note(note.title, note.body, ()), None, "zhihu")
    counts = []
    worker.filled.connect(counts.append)
    worker._fill_once(page, Error)
    assert counts == [0] and page.evaluate("uploads") == 0
    # Chromium innerText counts the placeholder <br> of a blank paragraph twice.
    assert page.locator("[contenteditable]").evaluate(
        "el => Array.from(el.childNodes, node => node.textContent)") == note.body.split("\n")


@pytest.mark.parametrize("script", [
    """document.querySelector("textarea").value = "原稿" """,
    """document.querySelector("[contenteditable]").innerHTML = '<p data-block="true">原稿</p>'""",
    """document.querySelector("[contenteditable]").innerHTML = '<figure><img></figure>'""",
    """document.body.insertAdjacentHTML('beforeend','<div role="dialog">请验证</div>')""",
    """document.body.append(document.querySelector("textarea").cloneNode())""",
    """document.querySelector("textarea").maxLength = 3""",
    """history.replaceState({}, '', '/signin')""",
    """history.replaceState({}, '', '/p/1234')""",
])
def test_do_not_replace_article(page, note, script):
    page.evaluate(script)
    before = page.locator("textarea").first.input_value(), page.locator("[contenteditable]").inner_html()
    with pytest.raises(FillStopped):
        fill(page, note)
    assert before == (page.locator("textarea").first.input_value(), page.locator("[contenteditable]").inner_html())
    assert not page.evaluate("uploads")


def test_no_cover_fallback(page, note):
    page.locator("#picker").evaluate("el => el.remove()")
    with pytest.raises(FillStopped, match="手动添加"):
        fill(page, note)
    # Chromium innerText counts the placeholder <br> of a blank paragraph twice.
    assert page.locator("[contenteditable]").evaluate(
        "el => Array.from(el.childNodes, node => node.textContent)") == note.body.split("\n")
    assert not page.evaluate("uploads")


def test_wrong_site_or_cancelled(page, note):
    assert is_zhihu_login("https://www.zhihu.com/signin?next=/write")
    assert not is_zhihu_login("https://www.zhihu.com.example.org/signin")
    with pytest.raises(FillStopped):
        fill_zhihu(page, note, lambda: True, lambda _: None)
    page.goto("https://zhuanlan.zhihu.com.example.org/write")
    with pytest.raises(FillStopped):
        fill(page, note)
    assert not page.locator("textarea").input_value()
    assert not page.evaluate("uploads")


def test_dynamic_file_chooser(page, note):
    page.evaluate("""() => {
        const picker = document.querySelector('#picker');
        document.body.appendChild(picker);
        const button = document.createElement('button');
        button.type = 'button';
        button.title = '插入图片';
        button.textContent = '插图';
        button.onclick = () => picker.click();
        document.querySelector('.RichTextEditor-toolbar').appendChild(button);
    }""")
    assert fill(page, note) == 2
    assert page.evaluate("uploads") == 1


def test_focus_change_stops_typing(page, note):
    page.evaluate("""() => {
        document.querySelector('[contenteditable]').onkeyup = e => {
            if (e.key === 'Enter') document.querySelector('textarea').focus();
        };
    }""")
    with pytest.raises(FillStopped, match="焦点"):
        fill(page, note)
    assert page.locator("textarea").input_value() == note.title
    assert not page.evaluate("uploads")


def test_inline_photos_before_their_own_captions(page, note):
    page.evaluate("""() => {
        document.querySelector('#picker').onchange = e => {
            const line = window.getSelection().anchorNode;
            const img = document.createElement('img');
            img.alt = e.target.files[0].name;
            line.parentNode.insertBefore(img, line);
            uploads++;
        }
    }""")
    article = Note(note.title, "开头\n\n图一\n\n中间一段。\n\n图二\n\n结尾", note.images, ("图一", "图二"))
    assert fill(page, article) == 2
    assert page.locator('[contenteditable] img').evaluate_all(
        'els => els.map(el => [el.alt,el.nextSibling.textContent])') == [
            ["照片1.jpg", "图一"], ["照片2.jpg", "图二"]]


def test_inline_ambiguous_or_edited_caption_never_uploads(page, note):
    for anchors in (("缺失", "重复"), ("重复", "结尾"), ("结尾", "开头")):
        with pytest.raises(FillStopped, match="图注"):
            fill(page, Note(note.title, "开头\n重复\n重复\n结尾", note.images, anchors))
        assert not page.evaluate("uploads")
        assert not page.locator("textarea").input_value()


def test_inline_picker_appending_at_end_stops_after_one(page, note):
    with pytest.raises(FillStopped, match="位置"):
        fill(page, Note(note.title, "开头\n图一\n图二\n结尾", note.images, ("图一", "图二")))
    assert page.evaluate("uploads") == 1
