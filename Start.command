#!/bin/sh
cd "$(dirname "$0")" || exit 1
export PYTHONUTF8=1
export PATH="$PATH:/opt/homebrew/bin:/usr/local/bin"
start_app() {
    for candidate in python3 python3.12 python3.11 python3.10 \
        /Library/Frameworks/Python.framework/Versions/3.12/bin/python3 \
        /Library/Frameworks/Python.framework/Versions/3.11/bin/python3 \
        /Library/Frameworks/Python.framework/Versions/3.10/bin/python3; do
        if "$candidate" -c 'import sys; sys.exit(not ((3, 10) <= sys.version_info[:2] <= (3, 12) and sys.maxsize > 2**32))' 2>/dev/null; then
            "$candidate" scripts/start_desktop.py "$@"
            return $?
        fi
    done
    echo "请先安装 64 位 Python 3.10、3.11 或 3.12，再打开此文件。"
    echo "Install 64-bit Python 3.10–3.12 from https://www.python.org/downloads/"
    return 1
}
start_app "$@"
code=$?
if [ "$code" -ne 0 ] && [ -t 0 ]; then
    printf '按回车键退出 / Press Return to exit '
    read -r reply
fi
exit "$code"
