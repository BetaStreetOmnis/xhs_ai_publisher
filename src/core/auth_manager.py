"""Compatibility facade. No account state is read, probed, stored or cleared."""
from .services.publication_policy import require_manual_publication


class AuthManager:
    async def initialize(self, browser_manager, poster=None):
        require_manual_publication()

    def set_poster(self, poster):
        require_manual_publication()

    async def login(self, phone, country_code="+86"):
        require_manual_publication()

    async def logout(self):
        require_manual_publication()

    async def is_logged_in(self):
        return False

    async def get_user_info(self):
        return None

    async def cleanup(self):
        pass
