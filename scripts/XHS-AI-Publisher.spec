# PyInstaller spec for macOS. Set bundle metadata before signing nested code.
import os
import sys

sys.path.insert(0, SPECPATH)
from build_nuitka import APP_NAME, DISPLAY_NAME, ROOT, VERSION

release, _, candidate = VERSION.partition("-rc.")
build = release + ("fc" + candidate if candidate else "")
analysis = Analysis(
    [str(ROOT / "main.py")],
    datas=[(str(ROOT / item), item) for item in ("templates", "assets", "images")],
)
exe = EXE(
    PYZ(analysis.pure), analysis.scripts, [],
    exclude_binaries=True, name=APP_NAME, console=False,
    codesign_identity=os.getenv("MAC_SIGN_IDENTITY") or None,
)
collection = COLLECT(exe, analysis.binaries, analysis.datas, name=APP_NAME)
app = BUNDLE(
    collection, name=APP_NAME + ".app", bundle_identifier="ai.otterview.xhs-publisher",
    version=release, icon=str(ROOT / "scripts/icons/icon.icns"),
    info_plist={
        "CFBundleVersion": build,
        "CFBundleDisplayName": DISPLAY_NAME,
        "CFBundleName": DISPLAY_NAME,
        "CFBundleGetInfoString": f"{DISPLAY_NAME} {VERSION}",
    },
)
