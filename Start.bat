@echo off
setlocal
pushd "%~dp0" || exit /b 1
chcp 65001 >nul
set "PYTHONUTF8=1"
set "PYTHON_MANAGER_AUTOMATIC_INSTALL=false"
python -c "import sys; sys.exit(not ((3, 10) <= sys.version_info[:2] <= (3, 12) and sys.maxsize > 2**32))" >nul 2>&1
if not errorlevel 1 (
    python scripts\start_desktop.py %*
    goto done
)
for %%V in (3.12 3.11 3.10) do (
    py -%%V -c "import sys; sys.exit(sys.maxsize <= 2**32)" >nul 2>&1
    if not errorlevel 1 (
        py -%%V scripts\start_desktop.py %*
        goto done
    )
)
echo 请先安装 64 位 Python 3.10、3.11 或 3.12，再打开此文件。
echo Install 64-bit Python 3.10-3.12 from https://www.python.org/downloads/
popd
if not defined CI pause
exit /b 1
:done
set "result=%errorlevel%"
popd
if not "%result%"=="0" if not defined CI pause
exit /b %result%
