"""Offline record helpers retained for compatibility. Chrome import is retired."""
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional

from .chrome_profile_service import ChromeProfilesDetection
from .publication_policy import require_manual_publication


@dataclass
class ChromeLoginStateImportResult:
    profile_directory: str
    user_data_dir: str
    cookies_file: str
    storage_state_file: str
    imported_cookie_count: int = 0


def is_xhs_cookie(cookie: Dict[str, object]) -> bool:
    try:
        domain = str(cookie.get("domain") or "")
        url = str(cookie.get("url") or "")
        return ("xiaohongshu.com" in domain) or ("xiaohongshu.com" in url)
    except Exception:
        return False


def is_xhs_origin(origin: str) -> bool:
    return "xiaohongshu.com" in str(origin or "")


def ordered_profile_directories(
    detected: Optional[ChromeProfilesDetection],
    preferred_profile_directory: str = "",
) -> List[str]:
    if not detected or not detected.profiles:
        return []

    seen = set()
    ordered: List[str] = []

    def add(directory: str) -> None:
        directory = str(directory or "").strip()
        if not directory or directory in seen:
            return
        seen.add(directory)
        ordered.append(directory)

    add(preferred_profile_directory)
    add(getattr(detected, "default_profile_directory", "") or "")
    for profile in detected.profiles:
        add(getattr(profile, "directory", "") or "")
    return ordered


def filter_xhs_state(raw_state: Optional[Dict[str, object]]) -> Dict[str, object]:
    cookies = []
    try:
        cookies = list((raw_state or {}).get("cookies") or [])
    except Exception:
        cookies = []
    cookies = [cookie for cookie in cookies if isinstance(cookie, dict) and is_xhs_cookie(cookie)]

    origins = []
    try:
        origins = list((raw_state or {}).get("origins") or [])
    except Exception:
        origins = []

    kept_origins = []
    for origin_entry in origins:
        if not isinstance(origin_entry, dict):
            continue
        origin = str(origin_entry.get("origin") or "").strip()
        if origin and is_xhs_origin(origin):
            kept_origins.append(origin_entry)

    return {"cookies": cookies, "origins": kept_origins}


def import_login_state_from_system_chrome(
    *,
    target_storage_dir: str,
    chrome_user_data_dir: str = "",
    preferred_profile_directory: str = "",
    timeout_s: int = 0,
    allow_manual_wait: bool = False,
    allow_when_chrome_running: bool = False,
    progress_callback: Optional[Callable[[str], None]] = None,
) -> Optional[ChromeLoginStateImportResult]:
    require_manual_publication()
