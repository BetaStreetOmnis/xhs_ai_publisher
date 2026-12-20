"""A browser-owned, desktop-only profile. Never read or export login material."""
from contextlib import contextmanager
import os
from pathlib import Path
import shutil
import stat

from PyQt5.QtCore import QLockFile

from src.core.services.desktop_fill import FillStopped, launch_browser
from src.core.services.runtime_paths import get_data_dir


_CHANNELS = {"chrome": "Chrome", "msedge": "Edge", "chromium": "Chromium"}


def _root(site="xhs"):
    directory = {"xhs": "creator-browser", "zhihu": "zhihu-browser"}[site]
    return get_data_dir().absolute() / directory


def has_creator_profile(site="xhs"):
    # This says nothing about whether the site still accepts the session.
    return (_root(site) / "channel").is_file()


def _check_path(path):
    if not os.path.lexists(path):
        return
    info = path.lstat()
    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise FillStopped("助手浏览器目录包含异常链接。请检查本机数据目录，或使用临时窗口。")


@contextmanager
def _exclusive_profile(site="xhs"):
    root = _root(site)
    root.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    lock = QLockFile(str(root.with_suffix(".lock")))
    lock.setStaleLockTime(0)
    if not lock.tryLock(0):
        raise FillStopped("无法锁定助手浏览器目录。请关闭其他助手窗口，或检查目录权限。")
    try:
        _check_path(root)
        marker = root / "channel"
        _check_path(marker)
        channel = None
        if marker.is_file():
            channel = marker.read_bytes().decode("ascii", errors="replace")
            if channel not in _CHANNELS:
                raise FillStopped("无法识别已保存的浏览器配置。请检查数据目录或使用临时窗口。")
            _check_path(root / channel)
        yield root, channel
    finally:
        lock.unlock()


def forget_creator_profile(site="xhs"):
    """Only remove the dedicated browser's files, never the draft or a system profile."""
    try:
        with _exclusive_profile(site) as (root, channel):
            if channel is None:
                return
            profile = root / channel
            if profile.exists():
                shutil.rmtree(profile)
            (root / "channel").unlink()
    except OSError:
        raise FillStopped("未能清除全部数据。请关闭助手浏览器，检查目录权限后重试。") from None


def _launch_persistent(playwright, root, saved):
    from playwright.sync_api import Error

    root.mkdir(mode=0o700, exist_ok=True)
    for channel in ([saved] if saved else _CHANNELS):
        profile = root / channel
        _check_path(profile)
        if not saved and profile.exists():
            # Never adopt an unmarked directory, even if it looks like a browser profile.
            continue
        if channel == "chromium" and not Path(playwright.chromium.executable_path).is_file():
            continue
        if not saved:
            profile.mkdir(mode=0o700)
        try:
            context = playwright.chromium.launch_persistent_context(
                user_data_dir=str(profile), channel=None if channel == "chromium" else channel,
                headless=False, chromium_sandbox=True, no_viewport=True, timeout=12000,
            )
        except Error:
            if not saved:
                shutil.rmtree(profile)
            continue
        if not saved:
            try:
                (root / "channel").write_text(channel, encoding="ascii")
            except OSError:
                context.close()
                shutil.rmtree(profile)
                raise
        return context
    if saved:
        raise FillStopped(f"无法打开已保存的 {_CHANNELS[saved]} 窗口。请检查浏览器是否已安装或被占用，也可临时登录。")
    raise FillStopped("未能启动浏览器。请安装 Chrome 或 Edge，或使用「导出笔记」。")


@contextmanager
def creator_page(playwright, remember, site="xhs"):
    if not remember:
        browser = launch_browser(playwright)
        try:
            yield browser.new_page(no_viewport=True)
        finally:
            browser.close()
        return

    try:
        with _exclusive_profile(site) as (root, saved):
            context = _launch_persistent(playwright, root, saved)
            try:
                # Never navigate a restored editor tab that might contain a draft.
                pages = context.pages
                page = pages[0] if len(pages) == 1 and pages[0].url == "about:blank" else context.new_page()
                yield page
            finally:
                context.close()
    except OSError:
        raise FillStopped("无法使用本机浏览器目录。请检查磁盘空间和权限，或改用临时窗口。") from None
