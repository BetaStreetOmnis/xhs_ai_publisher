"""Offline sample rendering and ordered note export."""
from datetime import datetime
from pathlib import Path
import shutil
import tempfile
from uuid import uuid4

ASSETS = Path(__file__).resolve().parents[3] / "assets"
COFFEE_TITLE = "画完拉花，咖啡凉了"
COFFEE_TOPICS = "#咖啡店速写"
COFFEE_BODY = "今天靠窗那张小桌刚好空着。\n\n本子摊了半天，就画了杯子里那片叶子。\n拉花散得太快，最后几笔是凭印象补的。"


def artwork_options(service, config):
    """Use the same cover and page assets in workers and local edits."""
    template = config.get("selected_cover_template_id") or ""
    directory = service.resolve_showcase_dir() if template else None
    background = ""
    if template and directory:
        candidate = directory / f"{template}.png"
        if candidate.is_file():
            background = str(candidate)
    return {
        "cover_bg_image_path": background,
        "cover_asset_image_path": config.get("marketing_poster_asset_path") or "",
        "page_asset_paths": config.get("poster_page_asset_paths") or [],
    }


def render_edited_note(title, body, photos=()):
    """Rebuild pages from the editor, without reusing old AI text or calling a model."""
    from src.config.config import Config
    from src.core.services.system_image_template_service import system_image_template_service as service

    config = Config().get_templates_config()
    paragraphs = [part.strip() for part in body.split("\n\n") if part.strip()]
    # Keep multi-photo pages aligned with their paragraphs.
    options = artwork_options(service, config)
    if photos:
        options.update(cover_asset_image_path=photos[0], page_asset_paths=photos[1:])
    pages = paragraphs if options["page_asset_paths"] else [body]
    result = service.generate_post_images(
        title=title, content=body, content_pages=pages, page_count=len(pages),
        **options,
    )
    if not result or not result[0] or not result[1]:
        raise ValueError("排版没有生成完整的封面和正文，请换一个模板重试。")
    return [result[0], *result[1]]


def export_note(directory, title, body, images, *, images_only=False):
    """Commit all selected pages together, optionally including the note text."""
    if not images_only and (not title.strip() or not body.strip()):
        raise ValueError("请先填写标题和正文")
    if not images:
        raise ValueError("请先生成或载入图片")
    root = Path(directory)
    folder = root / f"笔记_{datetime.now():%Y%m%d_%H%M%S}_{uuid4().hex[:8]}"
    with tempfile.TemporaryDirectory(prefix=".xhs-export-", dir=root) as staging:
        staged = Path(staging) / "note"
        staged.mkdir()
        if not images_only:
            (staged / "笔记.txt").write_text(f"{title}\n\n{body}\n", encoding="utf-8")
        for index, image in enumerate(images, start=1):
            source = Path(image)
            label = "封面" if index == 1 else "正文"
            shutil.copyfile(source, staged / f"{index:02d}_{label}{source.suffix.lower()}")
        staged.rename(folder)
    return folder
