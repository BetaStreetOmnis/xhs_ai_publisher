import pytest

from src.core.services.note_export import export_note


def test_incomplete_export_leaves_no_partial_note(tmp_path):
    destination = tmp_path / "笔记"
    destination.mkdir()
    cover = tmp_path / "cover.png"
    cover.write_bytes(b"cover")
    with pytest.raises(FileNotFoundError):
        export_note(destination, "标题", "正文", [cover, tmp_path / "gone.png"])
    assert not list(destination.iterdir())


def test_reexport_preserves_prior_note_and_supports_image_only(tmp_path):
    image = tmp_path / "preview.png"
    image.write_bytes(b"first")
    first = export_note(tmp_path, "原稿", "第一版", [image])
    image.write_bytes(b"revision")
    second = export_note(tmp_path, "", "", [image], images_only=True)
    assert first != second
    assert (first / "01_封面.png").read_bytes() == b"first"
    assert (second / "01_封面.png").read_bytes() == b"revision"
    assert not (second / "笔记.txt").exists()
