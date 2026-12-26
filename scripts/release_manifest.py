"""Require one complete set of desktop downloads before opening a draft."""
import hashlib
from pathlib import Path
import sys

PACKAGES = (
    "XHS-AI-Publisher-windows-x64.zip",
    "XHS-AI-Publisher-macos-x64.tar.gz",
    "XHS-AI-Publisher-macos-arm64.tar.gz",
    "XHS-AI-Publisher-linux-x64.tar.gz",
)


def write_manifest(directory: Path):
    files = [directory / name for name in PACKAGES]
    if set(directory.iterdir()) != set(files):
        raise ValueError("Expected exactly four desktop archives")
    lines = []
    for path in files:
        if path.is_symlink() or not path.is_file() or not path.stat().st_size:
            raise ValueError(f"Invalid release file: {path.name}")
        digest = hashlib.sha256()
        with path.open("rb") as file:
            for chunk in iter(lambda: file.read(1024 * 1024), b""):
                digest.update(chunk)
        lines.append(f"{digest.hexdigest()}  {path.name}\n")
    (directory / "SHA256SUMS.txt").write_text("".join(lines), encoding="ascii")


if __name__ == "__main__":
    write_manifest(Path(sys.argv[1]))
