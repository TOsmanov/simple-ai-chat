@echo off
chcp 65001 >nul
title Simple AI Chat - Build

cd /d "%~dp0"

:: Checking the installation PyInstaller
python -c "import PyInstaller" >nul 2>&1
if errorlevel 1 (
    echo [INFO] PyInstaller not installed
    echo Install...
    pip install pyinstaller
    echo.
)

:: Build single-file executable
echo Building dist\simple_ai_chat.exe ...
python -m PyInstaller app\simple_ai_chat.spec --distpath dist --workpath build --noconfirm
if errorlevel 1 (
    echo [ERROR] Build failed
    pause
    exit /b 1
)

echo.
echo Done: dist\simple_ai_chat.exe
echo Note: config.yml will be created next to the exe on first run.
pause
