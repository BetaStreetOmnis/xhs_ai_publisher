"""Publication regression tests. Browser/account I/O is replaced; source is imported normally."""
import importlib
import json
import logging
import sys
from datetime import datetime, timedelta
from types import ModuleType, SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest

from src.core.services.publication_policy import PublicationNeedsReview


@pytest.fixture(scope="session")
def qt_application():
    from PyQt5.QtCore import QCoreApplication
    application = QCoreApplication.instance() or QCoreApplication([])
    yield application


@pytest.fixture
def runtime(monkeypatch, tmp_path, qt_application):
    monkeypatch.setenv("XHS_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(logging, "basicConfig", lambda **kwargs: None)
    # Keep legacy Desktop log destinations out of the real user's directories.
    for name in ("src.core.logger", "core.logger"):
        module = ModuleType(name)
        module.logger = logging.getLogger("publication-tests")
        monkeypatch.setitem(sys.modules, name, module)
    poster_module = importlib.import_module("src.core.write_xiaohongshu")
    web = importlib.import_module("src.web.app")
    scheduler = importlib.import_module("src.core.scheduler.schedule_manager")
    scheduler.schedule_manager.stop_scheduler()
    web.config.app.data_dir = str(tmp_path)
    manager = web.ContentManager()
    web.content_manager = manager
    monkeypatch.setattr(web, "ensure_basic_managers", lambda: None)
    result = SimpleNamespace(web=web, manager=manager,
                             poster_class=poster_module.XiaohongshuPoster,
                             scheduler=scheduler, directory=tmp_path, application=qt_application)
    yield result


def draft(runtime, title="真实项目记录", body="这是准备发布的真实项目记录"):
    return runtime.manager.create_content(title, body)


@pytest.mark.asyncio
@pytest.mark.parametrize("endpoint,payload", [
    ("/api/auth/login", {"phone": "test"}), ("/api/auth/logout", {}),
    ("/api/publish", {"title": "标题", "content": "正文", "auto_publish": True}),
    ("/api/publish", {"review_confirmed": True, "ai_usage": "none"}),
])
async def test_retired_account_routes_leave_drafts_untouched(runtime, endpoint, payload):
    existing = draft(runtime)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=runtime.web.app), base_url="http://localhost") as client:
        response = await client.post(endpoint, json=payload)
        assert response.status_code == 410
        assert (await client.get("/api/auth/status")).json()["data"]["logged_in"] is False
    assert [item.id for item in runtime.manager.list_contents()] == [existing]
    assert runtime.manager.get_content(existing).status == "draft"


@pytest.mark.asyncio
async def test_local_draft_api_with_service_token(runtime, monkeypatch):
    monkeypatch.setenv("XHS_WEB_API_TOKEN", "test-access-token")
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=runtime.web.app), base_url="http://localhost") as client:
        payload = {"title": "离线笔记", "content": "正文"}
        assert (await client.post("/api/content", json=payload)).status_code == 401
        response = await client.post("/api/content", json=payload, headers={"Authorization": "Bearer test-access-token"})
    assert response.status_code == 200
    assert response.json()["data"]["status"] == "draft"


def test_web_restart_requires_verification_for_interrupted_tasks(runtime):
    content_id = draft(runtime)
    runtime.manager.update_content_status(content_id, "publishing")
    loaded = runtime.web.ContentManager()
    assert loaded.get_content(content_id).status == "needs_review"
    assert json.loads(loaded.content_file.read_text())[content_id]["status"] == "needs_review"


def test_scheduler_failure_stops_all_following_tasks(runtime):
    module = runtime.scheduler
    manager = module.ScheduleManager()
    manager.stop_scheduler()
    first = module.ScheduleTask("one", "first", datetime.now())
    second = module.ScheduleTask("two", "second", datetime.now())
    manager.tasks = [first, second]
    manager.handle_task_result("one", False, "未能确认结果，请人工核验")
    assert first.status == second.status == "needs_review"
    assert first.retry_count == 1
    assert not manager.get_pending_tasks()
    assert manager.running is False


def test_scheduler_restart_recovers_running_to_review(runtime):
    module = runtime.scheduler
    task = module.ScheduleTask("interrupted", "body", datetime.now() - timedelta(minutes=2))
    task.status = "running"
    path = runtime.directory / "schedule_tasks.json"
    path.write_text(json.dumps([task.to_dict()]))
    manager = module.ScheduleManager()
    manager.stop_scheduler()
    assert manager.tasks[0].status == "needs_review"
    assert not manager.get_pending_tasks()
    assert json.loads(path.read_text())[0]["status"] == "needs_review"


def test_scheduler_does_not_repeat_hotspots_after_submission(runtime):
    module = runtime.scheduler
    manager = module.ScheduleManager()
    manager.stop_scheduler()
    task = module.ScheduleTask("hot", "body", datetime.now(), task_type="hotspot", interval_hours=2)
    manager.tasks = [task]
    manager.handle_task_result("hot", True, "under_review")
    assert task.status == "needs_review"
    assert not manager.get_pending_tasks()


def test_scheduler_persistence_failure_prevents_dispatch(runtime, monkeypatch):
    module = runtime.scheduler
    manager = module.ScheduleManager()
    manager.stop_scheduler()
    task = module.ScheduleTask("disk", "body", datetime.now())
    emitted = []
    manager.task_execute_requested.connect(emitted.append)
    def fail():
        raise OSError("disk full")
    monkeypatch.setattr(manager, "save_tasks", fail)
    with pytest.raises(OSError):
        manager.execute_task(task)
    assert not emitted


def test_atomic_content_write_failure_preserves_previous_file(runtime, monkeypatch):
    content_id = draft(runtime)
    before = runtime.manager.content_file.read_bytes()
    module = importlib.import_module(runtime.manager.__class__.__module__)
    def fail(*args):
        raise OSError("replace failed")
    monkeypatch.setattr(module.os, "replace", fail)
    with pytest.raises(OSError):
        runtime.manager.update_content_status(content_id, "queued")
    assert runtime.manager.content_file.read_bytes() == before
    assert not list(runtime.manager.storage_dir.glob('.contents-*'))


def test_corrupt_history_does_not_silently_reset_duplicate_protection(runtime):
    runtime.manager.content_file.write_text("{bad json")
    with pytest.raises(json.JSONDecodeError):
        runtime.web.ContentManager()


def test_atomic_schedule_write_failure_preserves_previous_file(runtime, monkeypatch):
    module = runtime.scheduler
    manager = module.ScheduleManager()
    manager.stop_scheduler()
    manager.tasks = [module.ScheduleTask("saved", "body", datetime.now())]
    manager.save_tasks()
    before = (runtime.directory / "schedule_tasks.json").read_bytes()
    def fail(*args):
        raise OSError("replace failed")
    monkeypatch.setattr(module.os, "replace", fail)
    with pytest.raises(OSError):
        manager.save_tasks()
    assert (runtime.directory / "schedule_tasks.json").read_bytes() == before
    assert not list(runtime.directory.glob('.schedule-*'))


class Page:
    def __init__(self, text="", dialog=False, url="https://creator.xiaohongshu.com/error"):
        self.text = text
        self.dialog = dialog
        self.url = url

    def locator(self, selector):
        return SimpleNamespace(count=AsyncMock(return_value=int(self.dialog)),
                               nth=lambda index: SimpleNamespace(is_visible=AsyncMock(return_value=True)))

    def get_by_text(self, text, exact=False):
        return SimpleNamespace(first=SimpleNamespace(is_visible=AsyncMock(return_value=text == self.text)))


def confirmation_poster(runtime, text="", dialog=False):
    poster = runtime.poster_class.__new__(runtime.poster_class)
    poster.page = Page(text, dialog)
    poster.last_publish_status = "unknown"
    poster._has_blocking_auth_issue = AsyncMock(return_value=False)
    poster._dump_page_debug = AsyncMock()
    return poster


@pytest.mark.asyncio
async def test_final_publish_button_cannot_be_called_directly(runtime):
    poster = confirmation_poster(runtime)
    button = SimpleNamespace(click=AsyncMock())
    with pytest.raises(PublicationNeedsReview, match="自动提交已停用"):
        await poster._click_final_publish_button(button)
    button.click.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("text, status", [("审核中", "under_review"), ("发布成功", "submitted"), ("发布完成", "submitted")])
async def test_browser_confirmation_keeps_submission_distinct_from_publication(runtime, text, status):
    poster = confirmation_poster(runtime, text)
    assert await poster._wait_for_publication_result(timeout_seconds=1)
    assert poster.last_publish_status == status
    assert status != "published"


@pytest.mark.asyncio
@pytest.mark.parametrize("text", ["", "发布中", "已发布"])
async def test_url_change_and_nonterminal_labels_do_not_mean_success(runtime, text):
    poster = confirmation_poster(runtime, text)
    with pytest.raises(PublicationNeedsReview):
        await poster._wait_for_publication_result(timeout_seconds=0.01)
    assert poster.last_publish_status == "unknown"


@pytest.mark.asyncio
async def test_unknown_dialog_stops_even_when_success_text_exists(runtime):
    poster = confirmation_poster(runtime, "发布成功", dialog=True)
    with pytest.raises(PublicationNeedsReview):
        await poster._wait_for_publication_result(timeout_seconds=1)
    assert poster.last_publish_status == "unknown"


@pytest.mark.asyncio
async def test_blocking_auth_issue_stops_confirmation(runtime):
    poster = confirmation_poster(runtime, "发布成功")
    poster._has_blocking_auth_issue.return_value = True
    with pytest.raises(PublicationNeedsReview):
        await poster._wait_for_publication_result(timeout_seconds=1)


def test_hotspot_model_failure_cannot_return_fallback_payload(runtime, monkeypatch):
    browser = importlib.import_module("src.core.browser")
    config = ModuleType("src.config.config")
    config.Config = lambda: SimpleNamespace(get_title_config=lambda: {})
    hotspot = ModuleType("src.core.services.hotspot_service")
    hotspot.hotspot_service = SimpleNamespace(fetch=lambda *args, **kwargs: [SimpleNamespace(title="实际新闻事件")])
    llm = ModuleType("src.core.services.llm_service")
    def fail(**kwargs):
        raise RuntimeError("provider unavailable")
    llm.llm_service = SimpleNamespace(generate_xiaohongshu_content=fail)
    for module in (config, hotspot, llm):
        monkeypatch.setitem(sys.modules, module.__name__, module)
    with pytest.raises(PublicationNeedsReview):
        browser.BrowserThread._build_hotspot_payload_sync({"hotspot_source": "baidu", "use_hotspot_context": False})


@pytest.mark.asyncio
@pytest.mark.parametrize("automatic", [True, False])
async def test_core_blocks_browser_fill_before_browser_io(runtime, monkeypatch, automatic):
    monkeypatch.setenv("XHS_ENABLE_STEALTH_SCRIPT", "true")
    monkeypatch.setenv("XHS_ENABLE_FORCE_DOM_ACTIONS", "true")
    poster = runtime.poster_class.__new__(runtime.poster_class)
    poster.ensure_browser = AsyncMock()
    with pytest.raises(PublicationNeedsReview, match="自动提交已停用"):
        await poster.post_article("标题", "正文", [], auto_publish=automatic)
    poster.ensure_browser.assert_not_awaited()
    assert not poster._allow_force_dom_actions(manual_mode=True)


def schedule_manager(runtime):
    manager = runtime.scheduler.ScheduleManager()
    manager.stop_scheduler()
    manager.tasks = []
    return manager


def test_fixed_due_task_reminds_once_and_survives_restart(runtime):
    manager = schedule_manager(runtime)
    key = manager.add_task("待核实内容", datetime.now() - timedelta(seconds=1), title="标题")
    reminded, dispatched = [], []
    manager.task_reminded.connect(reminded.append)
    manager.task_execute_requested.connect(dispatched.append)
    manager.running = True
    manager.check_tasks()
    manager.check_tasks()
    assert reminded == [key]
    assert not dispatched
    assert manager.tasks[0].status == "reminded"
    loaded = runtime.scheduler.ScheduleManager()
    loaded.stop_scheduler()
    assert loaded.tasks[0].content == "待核实内容"
    assert loaded.tasks[0].status == "reminded"
    assert not loaded.get_pending_tasks()


def test_legacy_tasks_migrate_to_single_run_without_account_login(runtime):
    task = runtime.scheduler.ScheduleTask("legacy", "body", datetime.now(), task_type="hotspot")
    record = task.to_dict()
    record.pop("execution_policy")
    record["interval_hours"] = 2
    path = runtime.directory / "schedule_tasks.json"
    path.write_text(json.dumps([record]))
    manager = runtime.scheduler.ScheduleManager()
    manager.stop_scheduler()
    assert manager.tasks[0].interval_hours == 0
    assert "不会自动发布" in manager.tasks[0].error_message
    assert json.loads(path.read_text())[0]["execution_policy"] == "reminder_or_draft_v1"


def test_hotspot_draft_persists_owned_images_and_sources(runtime):
    manager = schedule_manager(runtime)
    key = manager.add_task("", datetime.now(), task_type="hotspot", interval_hours=2)
    dispatched = []
    manager.task_execute_requested.connect(dispatched.append)
    task = manager.tasks[0]
    manager.execute_task(task)
    source = runtime.directory / "temporary.png"
    source.write_bytes(b"image fixture")
    payload = {"title": "核实前草稿", "content": "数据待核实", "images": [str(source)],
               "source_url": "https://example.com/source", "hotspot_title": "原始标题",
               "reference_snippets": [{"url": "https://example.com/story", "snippet": "摘要"}]}
    manager.handle_draft_result(key, payload)
    source.unlink()
    loaded = runtime.scheduler.ScheduleManager()
    loaded.stop_scheduler()
    stored = loaded.tasks[0]
    assert len(dispatched) == 1
    assert stored.status == "draft_ready"
    assert stored.interval_hours == 0
    assert stored.content == "数据待核实"
    assert stored.source_metadata["review_required"] is True
    assert stored.source_metadata["source_url"] == payload["source_url"]
    assert stored.source_metadata["reference_snippets"] == payload["reference_snippets"]
    from pathlib import Path
    assert Path(stored.images[0]).read_bytes() == b"image fixture"
    loaded.clear_completed_tasks()
    assert loaded.tasks[0].task_id == key
    assert Path(stored.images[0]).exists()
    assert not loaded.get_pending_tasks()


@pytest.mark.parametrize("payload", [{}, {"content": "草稿", "images": ["/missing.png"]}])
def test_invalid_hotspot_result_never_signals_saved(runtime, payload):
    manager = schedule_manager(runtime)
    key = manager.add_task("", datetime.now(), task_type="hotspot")
    manager.execute_task(manager.tasks[0])
    completed = []
    manager.task_completed.connect(completed.append)
    manager.handle_draft_result(key, payload)
    assert not completed
    assert manager.tasks[0].status == "needs_review"


def test_image_copy_failure_does_not_keep_temporary_paths(runtime, monkeypatch):
    manager = schedule_manager(runtime)
    source = runtime.directory / "temporary.png"
    source.write_bytes(b"fixture")
    def fail(*args):
        raise OSError("disk full")
    monkeypatch.setattr(runtime.scheduler.shutil, "copy2", fail)
    with pytest.raises(OSError):
        manager.add_task("body", datetime.now(), images=[str(source)])
    assert not manager.tasks


def test_deleted_hotspot_task_cannot_be_resurrected(runtime):
    manager = schedule_manager(runtime)
    key = manager.add_task("", datetime.now(), task_type="hotspot")
    manager.execute_task(manager.tasks[0])
    manager.remove_task(key)
    manager.handle_draft_result(key, {"content": "late callback"})
    assert not manager.tasks


def test_saved_signal_is_not_emitted_on_storage_failure(runtime, monkeypatch):
    manager = schedule_manager(runtime)
    key = manager.add_task("", datetime.now(), task_type="hotspot")
    manager.execute_task(manager.tasks[0])
    completed = []
    manager.task_completed.connect(completed.append)
    def fail():
        raise OSError("disk full")
    monkeypatch.setattr(manager, "save_tasks", fail)
    manager.handle_draft_result(key, {"content": "draft"})
    assert not completed
    assert manager.tasks[0].status == "needs_review"


@pytest.mark.asyncio
async def test_scheduled_worker_only_builds_draft_and_never_creates_poster(runtime, monkeypatch):
    from src.core.browser import BrowserThread
    worker = BrowserThread()
    generated = []
    worker.scheduled_task_draft_ready.connect(lambda key, payload: generated.append((key, payload)))
    payload = {"title": "标题", "content": "待核实草稿", "images": []}
    monkeypatch.setattr(worker, "_build_hotspot_payload_sync", lambda action: payload)
    await worker._run_scheduled_publish({"task_id": "hot", "task_type": "hotspot"})
    runtime.application.processEvents()
    assert generated == [("hot", payload)]
    assert worker.poster is None
    generated.clear()
    await worker._run_scheduled_publish({"task_id": "fixed", "task_type": "fixed"})
    assert not generated
    assert worker.poster is None



def test_late_legacy_acknowledgement_cannot_overwrite_saved_draft(runtime):
    manager = schedule_manager(runtime)
    key = manager.add_task("", datetime.now(), task_type="hotspot")
    manager.execute_task(manager.tasks[0])
    manager.handle_draft_result(key, {"content": "已保存草稿"})
    manager.handle_task_result(key, True, "under_review")
    manager.handle_task_result(key, False, "迟到的错误")
    assert manager.tasks[0].status == "draft_ready"
    assert manager.tasks[0].content == "已保存草稿"


def test_hotspot_builder_keeps_sources_and_avoids_second_marketing_generation(runtime, monkeypatch):
    browser = importlib.import_module("src.core.browser")
    captured = []
    config = ModuleType("src.config.config")
    config.Config = lambda: SimpleNamespace(get_title_config=lambda: {})
    hotspot = ModuleType("src.core.services.hotspot_service")
    snippets = [{"url": "https://example.com/report", "snippet": "未经核实的摘要"}]
    hotspot.hotspot_service = SimpleNamespace(
        fetch=lambda *args, **kwargs: [SimpleNamespace(title="热榜标题", url="https://example.com/list")],
        fetch_baidu_search_snippets=lambda *args, **kwargs: snippets,
    )
    llm = ModuleType("src.core.services.llm_service")
    def generate(**kwargs):
        captured.append(kwargs["topic"])
        return SimpleNamespace(title="待核实标题", content="待核实正文")
    llm.llm_service = SimpleNamespace(generate_xiaohongshu_content=generate)
    renderer = ModuleType("src.core.services.system_image_template_service")
    renderer.system_image_template_service = SimpleNamespace(
        resolve_showcase_dir=lambda: None, generate_post_images=lambda **kwargs: ("cover.png", []),
    )
    for module in (config, hotspot, llm, renderer):
        monkeypatch.setitem(sys.modules, module.__name__, module)
    payload = browser.BrowserThread._build_hotspot_payload_sync({"cover_template_id": "showcase_marketing_poster"})
    assert len(captured) == 1
    assert "不要编造亲身体验" in captured[0]
    assert "不确定的信息明确写为待核实" in captured[0]
    assert payload["content"] == "待核实正文"
    assert payload["source_url"] == "https://example.com/list"
    assert payload["reference_snippets"] == snippets


@pytest.mark.asyncio
@pytest.mark.parametrize("automatic", [True, False])
async def test_old_poster_entrypoints_never_start_a_session(automatic):
    from src.core.content_publisher import ContentPublisher
    from src.core.write_xiaohongshu_tep import XiaohongshuPoster
    from src.core.xiaohongshu_poster_v2 import XiaohongshuPosterV2, quick_publish, with_browser_session

    callback = AsyncMock()
    publisher = ContentPublisher()
    v2 = XiaohongshuPosterV2()
    old = XiaohongshuPoster()
    for call in (old.initialize(), old.ensure_browser(), old.login("test"),
                 old.post_article("标题", "正文", auto_publish=automatic),
                 v2.start_session(), v2.login("test"),
                 v2.post_article("标题", "正文", auto_publish=automatic),
                 quick_publish("test", "标题", "正文", auto_publish=automatic),
                 with_browser_session(callback), publisher.initialize(object()),
                 publisher.publish_article("标题", "正文", auto_publish=automatic)):
        with pytest.raises(PublicationNeedsReview, match="自动提交已停用"):
            await call
    with pytest.raises(PublicationNeedsReview):
        old.attach_browser_session(page=callback)
    with pytest.raises(PublicationNeedsReview):
        async with v2:
            pytest.fail("must not start a session")
    assert not (await v2.get_login_status())["logged_in"]
    callback.assert_not_called()


def test_disabled_profile_import_leaves_browser_and_disk_alone(tmp_path, qt_application):
    from src.core.processor.chrome_session_import import ChromeSessionImportThread
    from src.core.services.chrome_login_state_service import import_login_state_from_system_chrome

    with pytest.raises(PublicationNeedsReview):
        import_login_state_from_system_chrome(
            target_storage_dir=str(tmp_path/"export"), chrome_user_data_dir=str(tmp_path/"profile"),
            allow_manual_wait=True, allow_when_chrome_running=True)
    errors, results = [], []
    worker = ChromeSessionImportThread(phone="test", chrome_user_data_dir=str(tmp_path/"profile"))
    worker.error.connect(errors.append)
    worker.finished.connect(results.append)
    worker.run()
    assert len(errors) == 1 and "已停用" in errors[0] and not results
    assert not list(tmp_path.iterdir())


@pytest.mark.asyncio
async def test_web_does_not_read_return_or_delete_legacy_sessions(runtime):
    web = runtime.web
    old_file = runtime.directory / "sessions.json"
    previous = '{"old": {"browser_data": "old-browser-state"}}'
    old_file.write_text(previous)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=web.app), base_url="http://localhost") as client:
        assert (await client.get("/api/sessions")).status_code == 410
        assert (await client.delete("/api/sessions/old")).status_code == 410
        status = (await client.get("/api/status")).json()["data"]
        assert status["current_session"] is None
        assert not status["logged_in"] and not status["browser_ready"]
        assert "old-browser-state" not in json.dumps(status)
    assert old_file.read_text() == previous
