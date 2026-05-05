@echo off
chcp 65001 >nul
title Simple AI Chat

:: Checking the installation openvino-genai
python -c "import openvino_genai" >nul 2>&1
if errorlevel 1 (
    echo [WARNING] openvino-genai not installed
    echo Install...
    pip install openvino-genai huggingface-hub pypdf
    echo.
)

:: Run
echo Run...
python simple_ai_chat.py

pause
