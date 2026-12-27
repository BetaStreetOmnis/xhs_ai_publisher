import argparse
import xml.etree.ElementTree as ET

import pytest

from scripts import build_nuitka
from src.version import __version__


def test_windows_signing_input_matches_build_metadata(monkeypatch):
    monkeypatch.setattr(build_nuitka.platform, "system", lambda: "Windows")
    args = argparse.Namespace(onefile=False, output_dir="dist", assume_yes=False, with_console=False)
    command = build_nuitka.build_command(args)
    assert "--playwright-include-browser=none" in command
    assert "--include-package=playwright" in command
    icon = build_nuitka.ROOT / "scripts/icons/icon.ico"
    assert icon.is_file() and f"--windows-icon-from-ico={icon}" in command
    assert f"--file-description={build_nuitka.DISPLAY_NAME} {__version__}" in command
    version = build_nuitka.windows_version(__version__)
    assert f"--product-version={version}" in command
    assert f"--file-version={version}" in command
    policy = ET.parse(build_nuitka.ROOT / "docs/windows-signpath.xml")
    targets = policy.findall("./{*}zip-file/{*}pe-file")
    assert len(targets) == 1
    target = targets[0]
    assert target.get("path") == f"{build_nuitka.APP_NAME}.exe"
    assert f"--product-name={target.get('product-name')}" in command
    assert target.get("product-version") == target.get("file-version") == "${version}"
    assert target.find("{*}authenticode-sign") is not None


def test_windows_file_version_format():
    assert build_nuitka.windows_version("2.0.0-rc.3") == "2.0.0.3"
    assert build_nuitka.windows_version("2.0.0") == "2.0.0.0"
    for invalid in ("2.0", "2.0.0-rc.x", "65536.0.0", "2.0.0-rc.65536"):
        with pytest.raises(ValueError):
            build_nuitka.windows_version(invalid)


def test_standalone_requires_driver_but_excludes_browsers(monkeypatch, tmp_path):
    monkeypatch.setattr(build_nuitka.platform, "system", lambda: "Windows")
    driver = tmp_path / "main.dist" / "playwright" / "driver"
    package = driver / "package"
    package.mkdir(parents=True)
    with pytest.raises(RuntimeError, match="Playwright"):
        build_nuitka.verify_desktop_bundle(str(tmp_path))
    (driver / "node.exe").touch()
    (package / "cli.js").touch()
    build_nuitka.verify_desktop_bundle(str(tmp_path))
    (package / ".local-browsers").mkdir()
    with pytest.raises(RuntimeError, match="browsers"):
        build_nuitka.verify_desktop_bundle(str(tmp_path))
