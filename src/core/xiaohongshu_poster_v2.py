"""Compatibility entry points for callers of the retired V2 integration."""
from .services.publication_policy import require_manual_publication
from .write_xiaohongshu import XiaohongshuPoster


class XiaohongshuPosterV2(XiaohongshuPoster):
    async def __aenter__(self):
        await self.start_session()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close_session()

    async def start_session(self):
        require_manual_publication()

    async def close_session(self):
        await self.close()

    async def get_login_status(self):
        return {"logged_in": False, "user_info": None, "session_active": False}


async def quick_publish(phone, title, content, images=None, auto_publish=False):
    require_manual_publication(auto_publish)


async def with_browser_session(func):
    require_manual_publication()
