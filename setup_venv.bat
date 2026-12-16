@echo off
setlocal EnableExtensions
cd /d "%~dp0"

rem Reuse a healthy venv; rebuild otherwise
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -c "import customtkinter, tkinter" >nul 2>nul
    if not errorlevel 1 if exist ".venv\Scripts\pythonw.exe" (
        echo venv ready
        exit /b 0
    )
    echo Existing .venv unusable, rebuilding...
    rmdir /s /q ".venv"
)

rem Locate a base Python 3.10+ with tkinter; no fixed install path assumed
set "PY="
call :probe py -3
if not defined PY call :probe python
if not defined PY call :probe python3
if not defined PY (
    for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*" "%ProgramFiles%\Python3*") do (
        if not defined PY call :probe "%%~D\python.exe"
    )
)
if not defined PY (
    echo [ERROR] Python 3.10+ with tkinter not found.
    echo Install Python 3.12 64-bit from https://www.python.org/downloads/ and run again.
    exit /b 1
)
echo Using Python: %PY%

"%PY%" -m venv .venv
if errorlevel 1 (
    echo [ERROR] Failed to create .venv
    exit /b 1
)

".venv\Scripts\python.exe" -m pip install --no-cache-dir -i https://pypi.tuna.tsinghua.edu.cn/simple customtkinter
if errorlevel 1 (
    echo Mirror install failed, retrying with default PyPI...
    ".venv\Scripts\python.exe" -m pip install --no-cache-dir customtkinter
    if errorlevel 1 (
        echo [ERROR] Failed to install customtkinter
        exit /b 1
    )
)
echo venv ready
exit /b 0

:probe
if defined PY exit /b 0
%* -c "import sys, tkinter; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>nul
if errorlevel 1 exit /b 0
for /f "usebackq delims=" %%P in (`%* -c "import sys; print(sys.executable)" 2^>nul`) do set "PY=%%P"
exit /b 0
