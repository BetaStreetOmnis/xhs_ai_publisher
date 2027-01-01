"""Wrap the tested Windows standalone directory in a per-user NSIS installer."""
from pathlib import Path
import argparse
import subprocess
import tempfile

from build_nuitka import VERSION, windows_version


def uninstall_list(root: Path) -> str:
    files, directories = [], []
    for item in sorted(root.rglob("*")):
        path = str(item.relative_to(root)).replace("/", "\\")
        if item.is_symlink() or any(c in path for c in ('$', '"', '\n', '\r')):
            raise ValueError(f"Unsupported installer path: {path!r}")
        if item.is_dir():
            directories.append(f'RMDir "$INSTDIR\\{path}"')
        else:
            files.append(f'Delete "$INSTDIR\\{path}"')
    return "\n".join(files + directories[::-1]) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("compiler", type=Path)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    payload = args.bundle.resolve(strict=True)
    for file in ("XHS-AI-Publisher.exe", "assets/fonts/NotoSansSC.ttf", "playwright/driver/node.exe"):
        if not (payload / file).is_file():
            raise SystemExit(f"Missing packaged file: {file}")
    args.output.mkdir(parents=True, exist_ok=True)
    dest = args.output.resolve() / f"Little-Monk-{VERSION}-windows-x64-setup.exe"
    with tempfile.TemporaryDirectory() as temp:
        manifest = Path(temp) / "uninstall.nsh"
        manifest.write_text(uninstall_list(payload), encoding="utf-8-sig")
        subprocess.run([
            str(args.compiler), "/V2", "/INPUTCHARSET", "UTF8",
            f"/DPAYLOAD={payload}", f"/DDEST={dest}", f"/DVERSION={VERSION}",
            f"/DNUMERIC_VERSION={windows_version(VERSION)}", f"/DREMOVE_LIST={manifest}",
            str(Path(__file__).with_name("windows_installer.nsi").resolve()),
        ], check=True)
