"""Start the source preview without changing the user's global Python installation."""

import hashlib
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def prepare_runtime(root=ROOT):
    if not (3, 10) <= sys.version_info[:2] <= (3, 12) or sys.maxsize <= 2**32:
        raise RuntimeError("请使用 64 位 Python 3.10、3.11 或 3.12。")
    requirements = root / "requirements.txt"
    runtime = root / ".xhs-runtime" / f"py{sys.version_info.major}{sys.version_info.minor}"
    python = runtime / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    marker = runtime / "installed.sha256"
    fingerprint = hashlib.sha256(requirements.read_bytes()).hexdigest()
    if not python.is_file():
        print("正在创建独立的 Python 环境…", flush=True)
        subprocess.run([sys.executable, "-m", "venv", str(runtime)], check=True)
    elif marker.is_file() and marker.read_text(encoding="ascii") == fingerprint:
        return python
    print("首次启动需联网安装依赖。完成后可离线排版。", flush=True)
    subprocess.run([str(python), "-m", "pip", "--disable-pip-version-check", "install",
                    "--prefer-binary", "-r", str(requirements)], check=True)
    marker.write_text(fingerprint, encoding="ascii")
    return python


def main():
    try:
        python = prepare_runtime()
        return subprocess.call([str(python), "main.py", *sys.argv[1:]], cwd=ROOT)
    except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f"启动失败，检查 Python 版本、网络和解压目录的写入权限后再试。\n{error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
