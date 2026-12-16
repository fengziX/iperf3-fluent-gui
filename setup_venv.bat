@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv || exit /b 1
)
".venv\Scripts\python.exe" -m pip install --no-cache-dir -i https://pypi.tuna.tsinghua.edu.cn/simple customtkinter || exit /b 1
echo venv ready
