"""Compatibility boundary for old scripts. No browser, credentials or login state."""
import asyncio
import time

from .services.publication_policy import (
    AUTO_PUBLICATION_DISABLED, PublicationNeedsReview, require_manual_publication,
)


class XiaohongshuPoster:
    def __init__(self, user_id=None, browser_environment=None):
        self.page = None
        self.last_publish_status = "unknown"

    def attach_browser_session(self, *, playwright=None, browser=None, context=None, page=None):
        require_manual_publication()

    async def initialize(self):
        require_manual_publication()

    async def ensure_browser(self):
        require_manual_publication()

    async def login(self, phone, country_code="+86"):
        require_manual_publication()

    async def post_article(self, title, content, images=None, auto_publish=False):
        require_manual_publication(auto_publish)

    async def _click_final_publish_button(self, button):
        require_manual_publication()

    def _allow_force_dom_actions(self, *, manual_mode=False):
        return False

    async def close(self, force=False):
        self.page = None

    async def cleanup(self):
        await self.close()

    async def _has_blocking_auth_issue(self):
        return self.page is None or getattr(self, "_auth_issue", False)

    # Read-only status checks for legacy, already-submitted records.
    async def _check_publication_dialogs(self):
        # Dialogs may contain account warnings or content declarations. Leave
        # their confirmation to the user rather than guessing from button text.
        dialogs = self.page.locator("div[role='dialog'], .el-dialog, .ant-modal")
        for index in range(await dialogs.count()):
            if await dialogs.nth(index).is_visible():
                raise PublicationNeedsReview("检测到发布弹窗，请在浏览器中人工核验；程序不会自动确认")

    async def _wait_for_publication_result(self, timeout_seconds=30):
        deadline = time.monotonic() + timeout_seconds
        while time.monotonic() < deadline:
            if await self._has_blocking_auth_issue():
                raise PublicationNeedsReview("发布过程中登录状态异常，请人工核验提交结果")
            await self._check_publication_dialogs()
            for text, status in (("审核中", "under_review"), ("发布成功", "submitted"), ("发布完成", "submitted")):
                if await self.page.get_by_text(text, exact=True).first.is_visible():
                    self.last_publish_status = status
                    return True
            # A URL change or a 'publishing' label does not establish acceptance.
            await asyncio.sleep(0.5)
        raise PublicationNeedsReview("未能确认发布结果，请到小红书人工核验，不要自动重发")


if __name__ == "__main__":
    raise SystemExit(AUTO_PUBLICATION_DISABLED)
