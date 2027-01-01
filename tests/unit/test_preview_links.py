"""Keep the public writing sheets, screenshots and starter links in sync."""

from html import unescape
import json
from pathlib import Path
import re

import pytest

from src.core.pages.simple_backend_config import BAILIAN_URL
from src.core.ui.note_workspace import OUTLINES
from src.version import __version__


ROOT = Path(__file__).resolve().parents[2]
RELEASE = f"https://github.com/BetaStreetOmnis/xhs_ai_publisher/releases/download/preview-v{__version__}/"


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


def test_fill_in_sheets_match_desktop_and_have_complete_examples():
    page = read("website/outlines.html")
    docs = read("docs/outlines.md")
    entries, _ = json.JSONDecoder().raw_decode(page.split("const entries = ", 1)[1])
    assert len(entries) == len(OUTLINES) == 5
    assert [(item["name"], item["body"]) for item in entries] == list(OUTLINES.items())
    for item in entries:
        assert item["body"] in docs
        fields = re.findall(r"【[^】]+】", item["body"])
        assert len(fields) == len(item["fields"]) and all(item["fields"])
    assert RELEASE + "Little-Monk-outlines.zip" in docs
    assert 'rel="sponsored noopener noreferrer"' in page
    assert BAILIAN_URL in unescape(page) and "返佣" in page
    assert "https://xhs.koudaimao.top/bailian#outlines" in docs and "返佣" in docs


@pytest.mark.parametrize(
    "name",
    ["readme.md", "readme_en.md", "website/index.html", f"docs/releases/v{__version__}.md"],
)
def test_preview_downloads_and_readme_images(name):
    text = read(name)
    for suffix in ("windows-x64-setup.exe", "macos-arm64.dmg", "macos-x64.dmg"):
        assert RELEASE + f"Little-Monk-{__version__}-{suffix}" in text
    candidate = __version__.split("-", 1)[1]
    assert RELEASE + f"SHA256SUMS-{candidate}.txt" in text
    assert RELEASE + "XHS-AI-Publisher-linux-x64.tar.gz" in text
    if name != "website/index.html":
        assert RELEASE + f"Little-Monk-{candidate}-source.zip" in text
    if name.startswith("readme"):
        tag = "readme-zh" if name == "readme.md" else "readme-en"
        assert f"https://xhs.koudaimao.top/bailian#{tag}" in text
        assert "**Star**" in text and 'href="#three"' in text and '<a name="three">' in text
        assert "https://xhs.koudaimao.top/outlines" in text
        sources = re.findall(r'(?:src|srcset)="([^"]+)"', text)
        sources += re.findall(r'https://raw\.githubusercontent\.com/BetaStreetOmnis/xhs_ai_publisher/main/([^"\s)]+)', text)
        assert sources
        for path in sources:
            assert (ROOT / path).is_file(), path
    else:
        assert BAILIAN_URL in unescape(text)
