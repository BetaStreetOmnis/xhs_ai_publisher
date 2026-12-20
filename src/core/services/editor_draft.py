"""Single local working draft plus bounded automatic snapshot history."""
from datetime import datetime
import json
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from uuid import uuid4

from src.core.services.note_export import COFFEE_BODY, COFFEE_TITLE
from src.core.services.runtime_paths import get_data_dir


HISTORY_LIMIT = 15


def _valid_record(data):
    if not isinstance(data, dict) or not all(
        isinstance(data.get(k), str) for k in ("title", "body", "source", "kind")
    ):
        raise ValueError("无法识别的编辑记录")
    images = data.get("images", [])
    if not isinstance(images, list) or not all(
        isinstance(x, str) and x and Path(x).name == x and x.startswith("page-") for x in images
    ):
        raise ValueError("无效的草稿图片记录")
    photos = data.get("photos", [])
    if (
        not isinstance(photos, list)
        or len(photos) > 9
        or not all(isinstance(x, str) and Path(x).name == x and x.startswith("photo-") for x in photos)
    ):
        raise ValueError("无效的配图记录")
    return images, photos


def _is_worth_archiving(data):
    title = str(data.get("title") or "").strip()
    body = str(data.get("body") or "").strip()
    source = str(data.get("source") or "").strip()
    topics = str(data.get("topics") or "").strip()
    images = data.get("images") or []
    photos = data.get("photos") or []
    if not (title or body or source or topics or images or photos):
        return False
    if (
        bool(data.get("sample_photo"))
        and title == COFFEE_TITLE.strip()
        and body == COFFEE_BODY.strip()
        and not source
    ):
        return False
    return True


def _record_signature(data, base_dir: Path):
    def _file_sig(names):
        out = []
        for name in names:
            p = base_dir / name
            try:
                out.append((Path(name).suffix.lower(), p.stat().st_size))
            except OSError:
                out.append((Path(name).suffix.lower(), -1))
        return tuple(out)

    return (
        str(data.get("title") or ""),
        str(data.get("body") or ""),
        str(data.get("topics") or ""),
        str(data.get("source") or ""),
        str(data.get("article_url") or ""),
        _file_sig(data.get("images") or ()),
        _file_sig(data.get("photos") or ()),
    )


class EditorDraft:
    def __init__(self):
        self.root = get_data_dir() / "editor"
        self.manifest = self.root / "current.json"
        self.history_dir = self.root / "history"
        self._sources = ()
        self._stored = []
        self._photos = {}

    def read(self):
        if not self.manifest.exists():
            return None
        data = json.loads(self.manifest.read_text(encoding="utf-8"))
        images, photos = _valid_record(data)
        self._photos = {str(self.root / x): x for x in photos}
        data["photos"] = [str(self.root / x) for x in photos]
        self._stored = images
        self._sources = tuple(str(self.root / x) for x in images)
        data["images"] = list(self._sources)
        return data

    def save(self, data, images, photos=()):
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        sources = tuple(str(x) for x in images)
        names = self._stored
        with TemporaryDirectory(dir=self.root) as folder:
            stage = Path(folder)
            if sources != self._sources:
                names = []
                for source in sources:
                    name = f"page-{uuid4().hex}{Path(source).suffix.lower()}"
                    shutil.copyfile(source, stage / name)
                    names.append(name)
            stored_photos = {}
            for path in dict.fromkeys(photos):
                name = self._photos.get(path)
                if not name:
                    name = f"photo-{uuid4().hex}{Path(path).suffix.lower()}"
                    shutil.copyfile(path, stage / name)
                stored_photos[path] = name
            tmp = stage / "current.json"
            record = dict(data, images=names, photos=[stored_photos[x] for x in photos])
            tmp.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
            for name in [*names, *stored_photos.values()]:
                if (stage / name).exists():
                    os.replace(stage / name, self.root / name)
            os.replace(tmp, self.manifest)
        obsolete = set(self._stored) - set(names)
        obsolete.update(set(self._photos.values()) - set(stored_photos.values()))
        self._photos = {str(self.root / name): name for name in stored_photos.values()}
        for old in obsolete:
            try:
                (self.root / old).unlink(missing_ok=True)
            except OSError:
                pass
        self._sources = sources
        self._stored = names
        return [str(self.root / stored_photos[x]) for x in photos]

    def _snapshot_dirs(self) -> list[Path]:
        if not self.history_dir.is_dir():
            return []
        return sorted(
            (
                p
                for p in self.history_dir.iterdir()
                if p.is_dir() and not p.name.startswith(".") and (p / "manifest.json").is_file()
            ),
            key=lambda p: p.name,
            reverse=True,
        )

    def archive_current(self, reason: str = "", max_items: int = HISTORY_LIMIT) -> str | None:
        """Snapshot current.json and its referenced pages/photos before destructive replacement."""
        if not self.manifest.is_file():
            return None
        try:
            raw = json.loads(self.manifest.read_text(encoding="utf-8"))
            images, photos = _valid_record(raw)
        except (ValueError, OSError, json.JSONDecodeError):
            return None
        if not _is_worth_archiving(raw):
            return None

        existing = self._snapshot_dirs()
        if existing:
            try:
                latest_raw = json.loads((existing[0] / "manifest.json").read_text(encoding="utf-8"))
                if _record_signature(raw, self.root) == _record_signature(latest_raw, existing[0]):
                    return existing[0].name
            except (ValueError, OSError, json.JSONDecodeError):
                pass

        self.history_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        now = datetime.now()
        snap_id = f"{now:%Y%m%d_%H%M%S_%f}_{uuid4().hex[:6]}"
        with TemporaryDirectory(prefix=".hist-", dir=self.history_dir) as tmp:
            stage = Path(tmp) / "snap"
            stage.mkdir()
            kept_images = []
            for name in images:
                src = self.root / name
                if src.is_file():
                    shutil.copyfile(src, stage / name)
                    kept_images.append(name)
            kept_photos = []
            for name in photos:
                src = self.root / name
                if src.is_file():
                    shutil.copyfile(src, stage / name)
                    kept_photos.append(name)
            snap_record = dict(
                raw,
                images=kept_images,
                photos=kept_photos,
                archived_at=now.strftime("%Y-%m-%d %H:%M:%S"),
                reason=str(reason or ""),
            )
            (stage / "manifest.json").write_text(
                json.dumps(snap_record, ensure_ascii=False), encoding="utf-8"
            )
            os.replace(stage, self.history_dir / snap_id)

        limit = max(1, int(max_items))
        for old_dir in self._snapshot_dirs()[limit:]:
            shutil.rmtree(old_dir, ignore_errors=True)
        return snap_id

    def list_history(self) -> list[dict]:
        """Return newest-first summary metadata for archived local drafts."""
        items = []
        for folder in self._snapshot_dirs():
            try:
                data = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
                images, photos = _valid_record(data)
            except (ValueError, OSError, json.JSONDecodeError):
                continue
            items.append(
                {
                    "id": folder.name,
                    "title": str(data.get("title") or ""),
                    "body": str(data.get("body") or ""),
                    "topics": str(data.get("topics") or ""),
                    "source": str(data.get("source") or ""),
                    "archived_at": str(data.get("archived_at") or ""),
                    "reason": str(data.get("reason") or ""),
                    "image_count": len(images),
                    "photo_count": len(photos),
                }
            )
        return items

    def restore_snapshot(self, snapshot_id: str, *, archive_existing: bool = True):
        """Atomically restore an archived snapshot into current.json, preserving any active edits first."""
        if (
            not isinstance(snapshot_id, str)
            or not snapshot_id
            or Path(snapshot_id).name != snapshot_id
            or snapshot_id.startswith(".")
        ):
            raise ValueError("无效的历史草稿编号")
        snap_dir = self.history_dir / snapshot_id
        manifest_path = snap_dir / "manifest.json"
        if not manifest_path.is_file():
            raise FileNotFoundError("未找到对应的历史草稿")
        snap_data = json.loads(manifest_path.read_text(encoding="utf-8"))
        images, photos = _valid_record(snap_data)

        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        old_files = set()
        if self.manifest.is_file():
            try:
                prev = json.loads(self.manifest.read_text(encoding="utf-8"))
                prev_imgs, prev_photos = _valid_record(prev)
                old_files.update(prev_imgs)
                old_files.update(prev_photos)
            except (ValueError, OSError, json.JSONDecodeError):
                pass

        with TemporaryDirectory(dir=self.root) as folder:
            stage = Path(folder)
            new_images = []
            for name in images:
                src = snap_dir / name
                if src.is_file():
                    fresh = f"page-{uuid4().hex}{Path(name).suffix.lower()}"
                    shutil.copyfile(src, stage / fresh)
                    new_images.append(fresh)
            new_photos = []
            for name in photos:
                src = snap_dir / name
                if src.is_file():
                    fresh = f"photo-{uuid4().hex}{Path(name).suffix.lower()}"
                    shutil.copyfile(src, stage / fresh)
                    new_photos.append(fresh)

            if archive_existing:
                self.archive_current(reason="恢复前")

            restored_record = {
                k: v for k, v in snap_data.items() if k not in ("archived_at", "reason")
            }
            restored_record["images"] = new_images
            restored_record["photos"] = new_photos
            tmp = stage / "current.json"
            tmp.write_text(json.dumps(restored_record, ensure_ascii=False), encoding="utf-8")
            for fresh in [*new_images, *new_photos]:
                os.replace(stage / fresh, self.root / fresh)
            os.replace(tmp, self.manifest)

        for obsolete in old_files - set(new_images) - set(new_photos):
            try:
                (self.root / obsolete).unlink(missing_ok=True)
            except OSError:
                pass
        return self.read()

    def clear_history(self) -> None:
        if self.history_dir.exists():
            shutil.rmtree(self.history_dir, ignore_errors=True)
