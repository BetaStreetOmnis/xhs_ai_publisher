import hashlib
import os
from pathlib import Path
import subprocess
import sys
from urllib.parse import parse_qs, urlsplit

import pytest

from scripts.release_manifest import PACKAGES, write_manifest
from src.core.pages.simple_backend_config import BAILIAN, BAILIAN_URL
from src.core.services.llm_service import llm_service

ROOT = Path(__file__).resolve().parents[2]


def test_release_manifest_requires_all_platforms(tmp_path):
    for name in PACKAGES[:-1]:
        (tmp_path / name).write_bytes(name.encode())
    with pytest.raises(ValueError):
        write_manifest(tmp_path)
    last = tmp_path / PACKAGES[-1]
    last.touch()
    with pytest.raises(ValueError):
        write_manifest(tmp_path)
    last.write_bytes(last.name.encode())
    write_manifest(tmp_path)
    assert (tmp_path / "SHA256SUMS.txt").read_text().splitlines() == [
        f"{hashlib.sha256(name.encode()).hexdigest()}  {name}" for name in PACKAGES
    ]


def test_bailian_env_never_reuses_the_saved_openai_key(monkeypatch):
    monkeypatch.setenv("XHS_LLM_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
    monkeypatch.setenv("XHS_LLM_MODEL", "qwen-plus")
    monkeypatch.setenv("DASHSCOPE_API_KEY", "test-bailian")
    config = {"provider": "OpenAI", "api_key": "test-openai"}
    assert llm_service._resolve_api_key(config) == "test-bailian"
    assert llm_service._apply_env_model_config_overrides(config)["provider"] == BAILIAN
    assert config["api_key"] == "test-openai"


def test_bailian_referral_and_privacy():
    parsed = urlsplit(BAILIAN_URL)
    assert (parsed.scheme, parsed.netloc, parsed.path) == ("https", "www.aliyun.com", "/product/bailian")
    assert parse_qs(parsed.query) == {"source": ["5176.29345612"], "userCode": ["arsbu2yd"]}
    for name, tag in (("readme.md", "readme-zh"), ("readme_en.md", "readme-en"), ("docs/outlines.md", "outlines")):
        text = (ROOT / name).read_text(encoding="utf8")
        assert text.count(f"](https://xhs.koudaimao.top/bailian#{tag})") == 1
        assert ("打开次数" in text and "返佣" in text) or ("counts opens" in text and "commission" in text)
    for name in ("website/index.html", "docs/releases/v2.0.0-rc.3.md"):
        text = (ROOT / name).read_text(encoding="utf8")
        assert BAILIAN_URL in text and ("返佣" in text or "commission" in text)
    assert "apiKeyInput" not in (ROOT / "website/index.html").read_text(encoding="utf8")


def test_bailian_settings_and_key_isolation(tmp_path):
    code = """
from unittest.mock import patch
from PyQt5.QtWidgets import QApplication, QMessageBox
from PyQt5.QtGui import QDesktopServices
from src.core.pages.simple_backend_config import SimpleBackendConfigPage, BAILIAN, BAILIAN_URL, api_key_manager
app = QApplication([])
page = SimpleBackendConfigPage()
assert page.bailian_help.isHidden()
page.api_key.setText("unrelated")
page.model_provider.setCurrentText(BAILIAN)
assert not page.api_key.text()
assert not page.bailian_help.isHidden() and "返佣" in page.bailian_notice.text()
assert page.model_name.text() == "qwen-plus"
assert page.api_endpoint.text() == "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
with patch.object(QDesktopServices, "openUrl") as opened:
    page.bailian_open.click()
    assert opened.call_args.args[0].toString() == BAILIAN_URL
page.api_key.setText("sample-key")
with patch.object(QMessageBox, "information") as saved, patch.object(QMessageBox, "warning") as warning:
    with patch.object(api_key_manager, "add_key", return_value=False):
        page.save_config()
        assert warning.called and not saved.called
    page.save_config()
    assert saved.called and not page.config.get_model_config().get("api_key")
    assert api_key_manager.get_key(BAILIAN, "default") == "sample-key"
page.model_provider.setCurrentText("OpenAI")
assert page.bailian_help.isHidden() and not page.api_key.text()
"""
    result = subprocess.run([sys.executable, "-c", code], cwd=ROOT, timeout=60, capture_output=True,
                            env={**os.environ, "XHS_DATA_DIR": str(tmp_path), "QT_QPA_PLATFORM": "offscreen"})
    assert result.returncode == 0, result.stdout + result.stderr


def test_database_timer_does_not_start_a_worker_after_close(tmp_path):
    code = """
from unittest.mock import patch
from PyQt5.QtWidgets import QApplication
from src.core.pages.database_management import DatabaseManagementPage
app = QApplication([])
page = DatabaseManagementPage()
assert not page.pending_check.isActive()
page.show()
assert page.pending_check.isActive()
page.toggle_auto_check()
assert page.auto_check_timer.isActive()
with patch.object(page, "worker") as worker:
    worker.isRunning.return_value = True
    assert not page.prepare_shutdown()
    worker.terminate.assert_not_called()
assert page.prepare_shutdown()
assert not page.pending_check.isActive() and not page.auto_check_timer.isActive()
with patch("src.core.pages.database_management.DatabaseWorker") as worker:
    page.pending_check.timeout.emit()
    page.auto_check_timer.timeout.emit()
    app.processEvents()
    worker.assert_not_called()
"""
    result = subprocess.run([sys.executable, "-c", code], cwd=ROOT, timeout=60, capture_output=True,
                            env={**os.environ, "XHS_DATA_DIR": str(tmp_path), "QT_QPA_PLATFORM": "offscreen"})
    assert result.returncode == 0, result.stdout + result.stderr
