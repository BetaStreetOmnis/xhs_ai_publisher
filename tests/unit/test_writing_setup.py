"""The writing path must remain optional and never silently send a draft."""

import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]


def test_first_use_keeps_draft_and_requires_explicit_ai_action(tmp_path):
    code = """
import os
from pathlib import Path
from unittest.mock import patch
from PyQt5.QtGui import QDesktopServices
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication, QMessageBox
from main import XiaohongshuUI, ui_font
from src.config.config import Config
from src.core.pages.simple_backend_config import BAILIAN, BAILIAN_URL, api_key_manager
from src.core.services.llm_service import llm_service
from src.core.ui.note_workspace import OUTLINES, append_outline
from src.core.services.hotspot_service import hotspot_service

app = QApplication([])
app.setFont(ui_font(12))
with patch.object(QMessageBox, 'information') as info, patch.object(QMessageBox, 'warning') as warning, \\
     patch.object(QDesktopServices, 'openUrl', return_value=True) as browser, \\
     patch('requests.sessions.Session.request', side_effect=AssertionError('offline')) as network, \\
     patch('src.core.pages.home.ContentGeneratorThread.start') as generate:
    assert hotspot_service._cache_path.parent == Path(os.environ["XHS_DATA_DIR"])
    hotspot_service.save_cache({"weibo": [{"title": "本地缓存热点", "rank": 1},
                                           {"title": "另一条热点", "rank": 2}]})
    window = XiaohongshuUI()
    home, page = window.home_page, window.backend_config_page
    try:
        window.resize(820, 540)
        window.show()
        home.import_tab.click()
        home.header_input.setText('公园散步')
        original = '周六九点从北门进，人还不多。'
        home.input_text.setPlainText(original)
        for outline in OUTLINES.values():
            home.input_text.selectAll()
            append_outline(home.input_text, outline)
            assert home.input_text.toPlainText() == original + '\\n\\n' + outline
            home.input_text.undo()
            assert home.input_text.toPlainText() == original
        assert not home.article_bar.isVisible() and home.byline.isHidden()
        home.link_btn.click()
        assert home.wechat_url_input.isVisible()
        home.link_btn.click()
        assert not home.article_bar.isVisible()
        # A hidden hot list must not query the web when its first cached row is restored.
        hot = window.data_center_page
        assert hot._tables["weibo"].rowCount() == 2 and not hot.isVisible()
        assert not hot._context_timer.isActive()
        QTest.qWait(550)
        assert window.size().width() == 820 and window.size().height() == 540
        for btn in (home.ai_write_btn, home.generate_btn, home.outline_btn, home.more_source_btn):
            assert btn.isVisible() and window.rect().contains(btn.mapTo(window, btn.rect().bottomRight()))
        window.switch_page(1)
        assert page.model_provider.currentText() == 'OpenAI'
        page.api_key.setText('unsaved-placeholder')
        window.switch_page(0)
        home.ai_write_btn.click()
        assert page.model_provider.currentText() == 'OpenAI' and page.api_key.text() == 'unsaved-placeholder'
        page.api_key.clear()
        window.switch_page(0)
        home.ai_write_btn.click()
        assert page.model_provider.currentText() == BAILIAN
        window.switch_page(0)
        assert page.model_provider.currentText() == 'OpenAI'
        home.ai_write_btn.click()
        assert page.model_provider.currentText() == BAILIAN and page.bailian_help.isVisible()
        assert page.save_btn.text() == '保存并返回'
        assert Config().get_model_config()['provider'] == 'OpenAI'
        page.save_btn.click()
        assert warning.called and page.isVisible()
        assert not generate.called and not browser.called and not network.called
        page.bailian_open.click()
        assert browser.call_count == 1 and browser.call_args.args[0].toString() == BAILIAN_URL
        page.api_key.setText('demo-do-not-use')
        with patch.object(api_key_manager, 'add_key', return_value=False):
            page.save_btn.click()
            assert page.isVisible() and Config().get_model_config()['provider'] == 'OpenAI'
        with patch.object(page.config, 'update_model_config', return_value=False):
            page.save_btn.click()
            assert page.isVisible() and Config().get_model_config()['provider'] == 'OpenAI'
        page.save_btn.click()
        app.processEvents()
        assert page.api_key.text() == '' and not page.return_to_draft
        assert home.input_text.isVisible() and home.input_text.toPlainText() == original
        assert not page.isVisible() and not generate.called and not network.called
        saved = Config()
        assert saved.get_title_config()['title'] == '公园散步'
        assert saved.get_model_config()['provider'] == BAILIAN
        assert 'demo-do-not-use' not in Path(saved.config_file).read_text(encoding='utf-8')
        assert llm_service.is_model_configured(saved.get_model_config())[0]
        with patch.object(llm_service, 'is_model_configured') as check:
            home.generate_btn.click()
            for _ in range(450):
                QTest.qWait(40)
                if not home.busy() and home.images:
                    break
            assert not check.called and not generate.called and len(home.images) >= 2
            assert home.subtitle_input.toPlainText() == original
            assert home.ai_write_btn.isEnabled() and home.generate_btn.text() == '排版原文'
        home.import_tab.click()
        home.ai_write_btn.click()
        assert generate.call_count == 1 and not page.isVisible()
        assert browser.call_count == 1 and not network.called
        window.switch_page(3)
        assert hot.isVisible()
        with patch('src.core.pages.data_center_page.HotspotContextThread.start') as fetch:
            hot._tables["weibo"].setCurrentCell(1, 1)
            assert hot._context_timer.isActive()
            window.switch_page(0)
            assert not hot._context_timer.isActive() and not hot._pending_context_query
            hot._maybe_fetch_pending_context()
            assert not fetch.called
            window.switch_page(3)
            hot._tables["weibo"].setCurrentCell(0, 1)
            hot._maybe_fetch_pending_context()
            assert fetch.call_count == 1 and not network.called
    finally:
        window.close()
        app.processEvents()
"""
    env = {key: value for key, value in os.environ.items()
           if not (key.endswith("API_KEY") or key.startswith("XHS_LLM_"))}
    result = subprocess.run([sys.executable, "-c", code], cwd=ROOT, timeout=100, capture_output=True,
                            env={**env, "XHS_DATA_DIR": str(tmp_path), "QT_QPA_PLATFORM": "offscreen",
                                 "PYTHONUTF8": "1", "PYTHON_DOTENV_DISABLED": "1"})
    assert result.returncode == 0, (result.stdout + result.stderr).decode("utf-8", "replace")
