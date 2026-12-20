"""Notify existing Qt clients that Chrome login import is no longer available."""
from PyQt5.QtCore import QThread, pyqtSignal

from ..services.publication_policy import AUTO_PUBLICATION_DISABLED


class ChromeSessionImportThread(QThread):
    progress = pyqtSignal(str)
    finished = pyqtSignal(dict)
    error = pyqtSignal(str)

    def __init__(
        self,
        *,
        phone: str,
        chrome_user_data_dir: str = "",
        chrome_profile_directory: str = "",
        timeout_s: int = 300,
    ):
        super().__init__()

    def run(self):
        self.error.emit(AUTO_PUBLICATION_DISABLED)
