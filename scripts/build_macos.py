"""Build the macOS bundle with PyInstaller, then verify its embedded driver."""
import argparse
import plistlib
from pathlib import Path
import platform
import subprocess
import sys

from build_nuitka import APP_NAME, ROOT, VERSION, verify_desktop_bundle


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    if platform.system() != "Darwin":
        parser.error("Build on macOS with the target architecture")
    output = args.output_dir.resolve()
    work = output / "_work"
    work.mkdir(parents=True, exist_ok=True)
    subprocess.run([
        sys.executable, "-m", "PyInstaller", "--noconfirm",
        "--distpath", str(output), "--workpath", str(work / "build"),
        str(ROOT / "scripts" / f"{APP_NAME}.spec"),
    ], cwd=ROOT, check=True)
    verify_desktop_bundle(str(output))
    app = output / f"{APP_NAME}.app"
    with (app / "Contents/Info.plist").open("rb") as file:
        metadata = plistlib.load(file)
    if metadata.get("CFBundleVersion") != VERSION.replace("-rc.", "fc"):
        raise RuntimeError("macOS bundle version does not match the release")
    subprocess.run(["codesign", "--verify", "--deep", "--strict", str(app)], check=True)


if __name__ == "__main__":
    main()
