@echo off
setlocal
pushd "%~dp0"
if errorlevel 1 (
    echo [ERROR] Could not open the project directory.
    exit /b 1
)

set "VENV_PYTHON=%CD%\.venv\Scripts\python.exe"
if not exist "%VENV_PYTHON%" (
    echo [ERROR] The project virtual environment was not found.
    echo Set it up with the documented steps in README.md, then try again.
    set "EXIT_CODE=1"
    goto finish
)

"%VENV_PYTHON%" -c "import sys; import dotenv, pyautogui, pynput, win32api; raise SystemExit(sys.version_info < (3, 11))" >nul 2>&1
if errorlevel 1 (
    echo [ERROR] The project environment is missing required packages or uses an unsupported Python version.
    echo Run "uv sync --locked" from the project directory, then try again.
    set "EXIT_CODE=1"
    goto finish
)

"%VENV_PYTHON%" autoskip_dialogue.py
set "EXIT_CODE=%ERRORLEVEL%"
if not "%EXIT_CODE%"=="0" echo [ERROR] Auto-skip exited with code %EXIT_CODE%.

:finish
popd
pause
exit /b %EXIT_CODE%
