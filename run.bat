@echo off
setlocal EnableExtensions
cd /d "%~dp0"

set "VENV_PY=.venv\Scripts\python.exe"
set "VENV_PYW=.venv\Scripts\pythonw.exe"

if not exist "%VENV_PY%" goto setup
"%VENV_PY%" -c "import customtkinter, tkinter" >nul 2>nul
if errorlevel 1 goto setup
if not exist "%VENV_PYW%" goto setup
goto launch

:setup
call "%~dp0setup_venv.bat"
if errorlevel 1 (
    echo.
    echo Setup failed. See messages above.
    pause
    exit /b 1
)

:launch
start "" "%VENV_PYW%" "%~dp0iperf3_gui.py"
