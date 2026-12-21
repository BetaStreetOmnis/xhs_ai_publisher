"""Legacy V2 interface. A draft export never takes control of a browser."""
from .services.publication_policy import require_manual_publication


class ContentPublisher:
    async def initialize(self, browser_manager):
        require_manual_publication()

    async def publish_article(self, title, content, images=None, *, auto_publish=False):
        require_manual_publication(auto_publish)

    async def cleanup(self):
        pass
