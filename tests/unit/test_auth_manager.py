"""The desktop no longer uses a browser page or an old token as evidence of login."""
from unittest.mock import AsyncMock, Mock

import pytest

from src.core.auth_manager import AuthManager
from src.core.services.publication_policy import PublicationNeedsReview


@pytest.mark.asyncio
@pytest.mark.parametrize("location", ["new/home", "login"])
async def test_old_session_is_never_probed_or_reused(location):
    page = Mock(url=f"https://creator.xiaohongshu.com/{location}")
    page.evaluate = AsyncMock(return_value=True)
    manager = AuthManager()
    manager.browser_manager = Mock(page=page)
    manager.poster = Mock()
    manager.poster._is_creator_logged_in = AsyncMock(return_value=True)
    manager.token = "old-token"
    assert await manager.is_logged_in() is False
    assert await manager.get_user_info() is None
    await manager.cleanup()
    page.evaluate.assert_not_called()
    manager.poster._is_creator_logged_in.assert_not_called()
    assert not manager.browser_manager.mock_calls


@pytest.mark.asyncio
async def test_legacy_auth_rejects_before_browser_io():
    browser = Mock()
    manager = AuthManager()
    for call in (manager.initialize(browser), manager.login("test"), manager.logout()):
        with pytest.raises(PublicationNeedsReview, match="账号登录"):
            await call
    assert not browser.mock_calls
