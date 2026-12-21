"""Offline Chromium tests. Every request is intercepted, including the initial document."""
import pytest
from PIL import Image
from playwright.sync_api import sync_playwright

from src.core.services import creator_session
from src.core.services.desktop_fill import EDITOR_URL, FillStopped, Note, fill_editor, prepare_editor

pytestmark = pytest.mark.browser

EDITOR = """<!doctype html><meta charset="utf-8">
<button type="button" role="tab" class="creator-tab" onclick="document.querySelector('#upload').disabled=false">上传图文</button>
<input type=file accept="video/mp4">
<input id="upload" type=file multiple disabled accept=".jpg,.jpeg,.png,image/webp">
<div class="image-list"></div>
<form hidden>
<input placeholder="填写标题会有更多赞哦～">
<div class="ProseMirror" contenteditable="true"></div>
<button type="submit">发布</button></form>
<script>
window.uploads = 0;
window.submissions = 0;
document.querySelector("form").onsubmit = event => { event.preventDefault(); submissions++ };
document.querySelector("#upload").onchange = event => {
    uploads++;
    const files = Array.from(event.target.files);
    setTimeout(() => {
        for (const file of files) {
            const item = document.createElement("div");
            item.className = "image-item";
            item.textContent = file.name;
            document.querySelector(".image-list").appendChild(item);
        }
        document.querySelector("form").hidden = false;
    }, 60);
};
</script>"""


@pytest.fixture(scope="module")
def engine():
    with sync_playwright() as instance:
        yield instance


@pytest.fixture(scope="module")
def browser(engine):
    web = engine.chromium.launch(headless=True, chromium_sandbox=True)
    yield web
    web.close()


@pytest.fixture
def page(browser):
    context = browser.new_context(service_workers="block")
    context.route("**/*", lambda route: route.fulfill(status=200, content_type="text/html", body=EDITOR)
                  if route.request.is_navigation_request() else route.abort())
    page = context.new_page()
    page.goto(EDITOR_URL)
    yield page
    assert page.evaluate("submissions") == 0
    context.close()


@pytest.fixture
def note(tmp_path):
    files = []
    for i in (1, 2):
        path = tmp_path / f"配图 {i}.png"
        Image.new("RGB", (30, 40), (i*100, 50, 50)).save(path)
        files.append(str(path))
    return Note("窗边的下午", "咖啡 ☕\n\n带了本书。\n#周末  #散步", tuple(files))


def run_fill(page, note, timeout=3):
    note.validate()
    prepare_editor(page)
    return fill_editor(page, note, lambda: False, lambda _: None, timeout)


@pytest.mark.parametrize("textarea", [False, True])
def test_fill_in_order_without_clicking_publish(page, note, textarea):
    if textarea:
        page.locator(".ProseMirror").evaluate("el => el.outerHTML = '<textarea placeholder=正文></textarea>'")
    assert run_fill(page, note) == 2
    assert page.locator(".image-item").all_text_contents() == ["配图 1.png", "配图 2.png"]
    assert page.locator("form input").input_value() == note.title
    if textarea:
        assert page.locator("textarea").input_value() == note.body
    else:
        lines = page.locator(".ProseMirror").evaluate("el => [...el.childNodes].map(n => n.textContent)")
        assert lines == note.body.split("\n")
    with pytest.raises(FillStopped, match="已有"):
        run_fill(page, note)
    assert page.evaluate("uploads") == 1


@pytest.mark.parametrize("url", ["https://creator.xiaohongshu.com/login", "https://example.org/publish/publish"])
def test_other_origins_and_login_do_not_receive_note(page, note, url):
    page.goto(url)
    with pytest.raises(FillStopped):
        run_fill(page, note)
    assert page.evaluate("uploads") == 0


@pytest.mark.parametrize("modification", [
    "document.body.insertAdjacentHTML('beforeend','<div role=dialog>请验证</div>')",
    "document.querySelector('form').hidden=false;document.querySelector('form input').value='旧稿'",
    "document.querySelector('#upload').removeAttribute('multiple')",
    "document.body.insertAdjacentHTML('beforeend','<input type=file accept=\"image/*\">')",
])
def test_blocked_or_ambiguous_page_stops_before_upload(page, note, modification):
    page.evaluate("() => {" + modification + "}")
    with pytest.raises(FillStopped):
        run_fill(page, note)
    assert page.evaluate("uploads") == 0


@pytest.mark.parametrize("modification", [
    "document.querySelector('#upload').onchange=()=>{uploads++;document.body.insertAdjacentHTML('beforeend','<p>上传失败</p>')}",
    "document.querySelector('#upload').onchange=()=>{uploads++;history.pushState({}, '', '/login')}",
    "document.querySelector('#upload').onchange=()=>{uploads++}",
])
def test_failed_or_interrupted_upload_never_repeats(page, note, modification):
    page.evaluate("() => {" + modification + "}")
    with pytest.raises(FillStopped):
        run_fill(page, note, timeout=.6)
    assert page.evaluate("uploads") == 1
    assert page.locator("form input").input_value() == ""


def test_desktop_dialog_to_isolated_browser(note, monkeypatch):
    """Run the real worker and browser together, with the account page replaced offline."""
    from PyQt5.QtCore import QTimer
    from PyQt5.QtWidgets import QApplication, QWidget
    from src.core.pages import desktop_fill_dialog as ui

    app = QApplication.instance() or QApplication([])
    owner = QWidget()
    records = []
    observed = []

    def offline_browser(engine):
        web = engine.chromium.launch(headless=True, chromium_sandbox=True)

        def new_page(**kwargs):
            context = web.new_context(service_workers="block", **kwargs)
            context.route("**/*", lambda route: route.fulfill(status=200, content_type="text/html", body=EDITOR)
                          if route.request.url == EDITOR_URL else route.abort())
            return context.new_page()

        monkeypatch.setattr(web, "new_page", new_page)
        return web

    original = ui.fill_editor

    def verified_fill(page, *args):
        observed.append(page.evaluate("[uploads, submissions]"))
        count = original(page, *args)
        observed.append(page.evaluate("[uploads, submissions]"))
        return count

    monkeypatch.setattr(creator_session, "launch_browser", offline_browser)
    monkeypatch.setattr(ui, "fill_editor", verified_fill)
    dialog = ui.DesktopFillDialog(owner, note)
    worker = dialog.worker
    worker.ready.connect(dialog.confirm.click)
    worker.filled.connect(lambda count: records.append(count))
    worker.filled.connect(worker.requestInterruption)

    def stop():
        worker.requestInterruption()
        dialog.done(0)

    worker.stopped.connect(stop)
    timer = QTimer()
    timer.setSingleShot(True)
    timer.timeout.connect(stop)
    timer.start(15000)
    dialog.open_button.click()
    try:
        dialog.exec()
    finally:
        timer.stop()
        worker.requestInterruption()
        worker.wait()
        app.processEvents()
    assert observed == [[0, 0], [1, 0]]
    assert records == [2]
    assert "尚未发布" in dialog.heading.text()


def test_remember_across_browser_restarts_and_forget(engine, tmp_path, monkeypatch):
    """Only a synthetic site marker, no real creator session or live requests."""
    data = tmp_path / "测试 用户"
    monkeypatch.setenv("XHS_DATA_DIR", str(data))
    monkeypatch.setattr(creator_session, "_CHANNELS", {"chromium": "Chromium"})
    launch = engine.chromium.launch_persistent_context
    monkeypatch.setattr(engine.chromium, "launch_persistent_context",
                        lambda **opts: launch(**dict(opts, headless=True, service_workers="block")))
    monkeypatch.setattr(creator_session, "launch_browser",
                        lambda p: p.chromium.launch(headless=True, chromium_sandbox=True))

    def visit(remember, expected, write=None):
        with creator_session.creator_page(engine, remember) as page:
            page.route("**/*", lambda route: route.fulfill(status=200, content_type="text/html", body=EDITOR))
            page.goto("https://creator.test/example")
            assert page.evaluate("localStorage.getItem('example')") == expected
            if write:
                page.evaluate("value => localStorage.setItem('example', value)", write)
            assert page.evaluate("[uploads, submissions]") == [0, 0]

    visit(False, None, "temporary")
    assert not creator_session.has_creator_profile()
    visit(True, None, "remembered")
    visit(False, None, "other")
    visit(True, "remembered")
    creator_session.forget_creator_profile()
    assert not creator_session.has_creator_profile()
    visit(True, None)


def test_login_redirect_requires_a_second_confirmation(engine, note, monkeypatch):
    """A click on a login page must never carry over to a newly authenticated page."""
    from contextlib import contextmanager, nullcontext
    from unittest.mock import Mock
    from src.core.pages import desktop_fill_dialog as ui

    @contextmanager
    def expired(engine, remember, site):
        assert site == "xhs"
        assert remember
        browser = engine.chromium.launch(headless=True, chromium_sandbox=True)
        try:
            page = browser.new_page(service_workers="block")
            page.route("**/*", lambda route: route.fulfill(status=200, content_type="text/html",
                       body="<script>history.replaceState({}, '', '/login')</script>"))
            yield page
        finally:
            browser.close()

    worker = ui.FillWorker(note, None)
    worker.remember = True
    worker.confirmed.set()
    messages = []
    fill = Mock()
    monkeypatch.setattr("playwright.sync_api.sync_playwright", lambda: nullcontext(engine))
    monkeypatch.setattr(ui, "creator_page", expired)
    monkeypatch.setattr(ui, "fill_editor", fill)
    monkeypatch.setattr(worker, "isInterruptionRequested", lambda: bool(messages))
    worker.message.connect(messages.append)
    worker.run()
    assert not worker.confirmed.is_set()
    assert messages and "请先在浏览器完成登录" in messages[0]
    fill.assert_not_called()
