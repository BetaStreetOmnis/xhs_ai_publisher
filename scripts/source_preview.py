"""Export just the tracked desktop source and runtime assets from the current commit."""

import argparse
from pathlib import Path
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
FILES = ("LICENSE", "START-HERE.txt", "Start.bat", "Start.command", "main.py",
         "scripts/start_desktop.py", "requirements.txt", "assets", "images", "src", "templates")
PREFIX = "Little-Monk/"


def package(destination):
    destination = Path(destination).resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "archive", "--format=zip", "--prefix=" + PREFIX,
                    "--output=" + str(destination), "HEAD", "--", *FILES], cwd=ROOT, check=True)
    with zipfile.ZipFile(destination) as archive:
        if archive.testzip():
            raise ValueError("Archive integrity check failed")
        for entry in FILES:
            if not any(name in (PREFIX + entry, PREFIX + entry + "/") for name in archive.namelist()):
                raise ValueError(f"Missing source package entry: {entry}")
        for name in archive.namelist():
            if not name.isascii():
                raise ValueError(f"File name incompatible with legacy ZIP extractors: {name}")
            path = Path(name)
            if (path.name in {".env", "settings.json", ".encryption_key", "keys.enc"}
                    or path.suffix in {".db", ".log", ".pyc"} or "__pycache__" in path.parts):
                raise ValueError(f"Unexpected runtime file: {name}")
        if not archive.getinfo(PREFIX + "Start.command").external_attr >> 16 & 0o100:
            raise ValueError("Start.command must be executable")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("destination", type=Path)
    package(parser.parse_args().destination)
