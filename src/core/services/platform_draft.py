"""Local platform drafts. No browser profiles, network calls or automatic posts."""
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import re
import shutil
import tempfile
import unicodedata
from urllib.parse import parse_qs, quote, urlencode, urlsplit
from uuid import uuid4

try:
    from PyQt5.QtCore import QTextBoundaryFinder
except ImportError:
    QTextBoundaryFinder = None


ZHIHU_WRITE = "https://zhuanlan.zhihu.com/write"
X_COMPOSE = "https://x.com/compose/post"
X_LIMIT = 280
_URL = re.compile(r"https?://[^\s\u3000-\u303f，。！？；：、（）〈〉《》“”]+", re.I)


@dataclass(frozen=True)
class LinkedArticle:
    title: str
    body: str
    url: str
    images: tuple[str, ...] = ()
    blocks: tuple = ()


def x_intent_url(text):
    """Encode only the current, user-selected post in the X composer URL."""
    return "https://x.com/intent/tweet?text=" + quote(text, safe="")


def _graphemes(text):
    if QTextBoundaryFinder is None:
        groups = []
        for ch in text:
            cat = unicodedata.category(ch)
            cp = ord(ch)
            is_ext = (
                cat in ("Mn", "Mc", "Me")
                or ch in ("\u200d", "\ufe0f", "\ufe0e")
                or 0x1F3FB <= cp <= 0x1F3FF
                or (
                    groups
                    and (
                        groups[-1].endswith("\u200d")
                        or (0x1F1E6 <= ord(groups[-1][-1]) <= 0x1F1FF and 0x1F1E6 <= cp <= 0x1F1FF)
                    )
                )
            )
            if groups and is_ext:
                groups[-1] += ch
            else:
                groups.append(ch)
        return groups
    raw = text.encode("utf-16-le")
    cursor = QTextBoundaryFinder(QTextBoundaryFinder.Grapheme, text)
    start = 0
    groups = []
    while (end := cursor.toNextBoundary()) != -1:
        chunk = raw[start * 2:end * 2].decode("utf-16-le")
        start = end
        # Qt 5.15 on Windows/Linux splits emoji ZWJ sequences after U+200D.
        if groups and (groups[-1].endswith("\u200d") or chunk.startswith("\u200d")):
            groups[-1] += chunk
        else:
            groups.append(chunk)
    return groups


def _units(text):
    # Approximation for the draft preview only. The site makes the final count.
    def letters(value):
        for group in _graphemes(value):
            cp = ord(unicodedata.normalize("NFC", group)[0])
            light = cp <= 0x10ff or 0x2000 <= cp <= 0x200d or 0x2010 <= cp <= 0x201f or 0x2032 <= cp <= 0x2037
            yield group, 1 if light and "\ufe0f" not in group and "\u20e3" not in group else 2

    start = 0
    for match in _URL.finditer(text):
        yield from letters(text[start:match.start()])
        url = match.group().rstrip(".,!?:;")
        yield url, 23
        start = match.start() + len(url)
    yield from letters(text[start:])


def x_parts(text):
    """Split only the copy, keeping links, emoji and the original text intact."""
    parts, line, weight = [], [], 0
    for group, cost in _units(text):
        if weight + cost > X_LIMIT:
            cut = len(line)
            for i in range(len(line)-1, len(line)//2, -1):
                if line[i][0] in ("\n", "。", "！", "？", "!", "?", " ", "，", "、", "."):
                    cut = i + 1
                    break
            head, line = line[:cut], line[cut:]
            parts.append(("".join(s for s, _ in head), sum(w for _, w in head)))
            weight -= parts[-1][1]
        line.append((group, cost))
        weight += cost
    if line:
        parts.append(("".join(s for s, _ in line), weight))
    return parts


def public_article_url(raw):
    """Only carry the public WeChat article identifier into the X draft."""
    try:
        url = urlsplit(str(raw or "").strip())
    except ValueError:
        return ""
    if url.scheme not in ("http", "https") or url.netloc.lower() != "mp.weixin.qq.com":
        return ""
    base = "https://mp.weixin.qq.com"
    if re.fullmatch(r"/s/[\w-]+", url.path, re.ASCII):
        return base + url.path
    if url.path == "/s":
        params = parse_qs(url.query)
        fields = ("__biz", "mid", "idx", "sn")
        if all(len(params.get(k, [])) == 1 for k in fields):
            return base + "/s?" + urlencode({k: params[k][0] for k in fields})
    return ""


def _excerpt(text, limit):
    if len(text) <= limit:
        return text
    # Prefer a complete sentence. Never split a compound emoji or a URL.
    piece = ""
    for token, _ in _units(text):
        if len(piece) + len(token) >= limit:
            break
        piece += token
    stop = max(piece.rfind(c) for c in "\n。！？!?")
    if stop >= len(piece) // 2:
        return piece[:stop + 1].rstrip()
    return piece.rstrip(" ，、,：:") + "…" if piece else ""


def xhs_draft(title, body, topics=""):
    suffix = "\n\n" + topics.strip() if topics.strip() else ""
    budget = 1000 - len(suffix)
    caption = _excerpt(body, budget) if budget > 0 else body
    return _excerpt(title, 20) or title, (caption or body) + suffix


def x_share_text(title, body, url):
    """Keep the source visible in the editable preview. No remote requests."""
    link = public_article_url(url)
    if not link:
        return ""
    text = "\n\n".join(filter(None, [title.strip(), body.strip()]))
    budget = X_LIMIT - 23 - 2 - 2  # Link, two newlines and an optional ellipsis.
    prefix = ""
    for group, weight in _units(text):
        if group == link:
            break
        if weight > budget:
            complete = max(prefix.rfind(c) for c in "\n。！？!?")
            prefix = (prefix[:complete + 1].strip() if complete >= len(prefix) // 2
                      else prefix.rstrip(" ，、,：:") + "…")
            break
        prefix += group
        budget -= weight
    return "\n\n".join(filter(None, (prefix.strip(), link)))


def export_platform_draft(directory, platform, title, body, images=(), *, layout=None):
    if platform not in ("小红书", "知乎", "X") or not body.strip() or (platform != "X" and not title.strip()):
        raise ValueError("请先填写文章标题和正文，或输入 X 帖子。")
    root = Path(directory)
    dest = root / f"{platform}_{datetime.now():%Y%m%d_%H%M%S}_{uuid4().hex[:6]}"
    with tempfile.TemporaryDirectory(prefix=".platform-", dir=root) as temp:
        draft = Path(temp) / "draft"
        draft.mkdir()
        if platform == "小红书":
            (draft / "小红书笔记.txt").write_text(f"{title}\n\n{body}\n", encoding="utf-8")
        elif platform == "知乎":
            if layout:
                body = layout.markdown(body, images)
            (draft / "知乎文章.md").write_text(f"# {title}\n\n{body}\n", encoding="utf-8")
        else:
            for index, (part, _) in enumerate(x_parts(body), 1):
                (draft / f"X-{index:02d}.txt").write_text(part, encoding="utf-8")
        for index, image in enumerate(images, 1):
            source = Path(image)
            shutil.copyfile(source, draft / f"配图-{index:02d}{source.suffix.lower()}")
        draft.rename(dest)
    return dest


def export_all_drafts(directory, drafts, *, layout=None):
    """Publish the local folder only after every file has been written."""
    root = Path(directory)
    dest = root / f"一稿三发_{datetime.now():%Y%m%d_%H%M%S}_{uuid4().hex[:6]}"
    with tempfile.TemporaryDirectory(prefix=".platforms-", dir=root) as temp:
        stage = Path(temp) / "drafts"
        stage.mkdir()
        for platform in ("小红书", "知乎", "X"):
            folder = export_platform_draft(stage, platform, *drafts[platform], layout=layout)
            folder.rename(stage / platform)
        stage.rename(dest)
    return dest
