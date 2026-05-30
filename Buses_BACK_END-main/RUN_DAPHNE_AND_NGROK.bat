@echo off
title Masar - Daphne and ngrok Runner
color 0B
echo ====================================================
echo           MASAR BUS TRACKING SYSTEM
echo       Starting Daphne ASGI + ngrok Tunnel
echo ====================================================
echo.

cd /d "%~dp0"

REM Detect ngrok path
set NGROK_CMD=ngrok
where ngrok >nul 2>nul
if %errorlevel% neq 0 (
    if exist "C:\Users\Fares\Downloads\ngrok-v3-stable-windows-amd64\ngrok.exe" (
        set NGROK_CMD="C:\Users\Fares\Downloads\ngrok-v3-stable-windows-amd64\ngrok.exe"
        echo [+] Detected ngrok at C:\Users\Fares\Downloads\ngrok-v3-stable-windows-amd64\ngrok.exe
    ) else (
        echo [!] Warning: ngrok not found in system PATH or Downloads folder.
        echo Please ensure ngrok is installed and configured.
    )
)

echo [+] Starting Daphne ASGI server (Port 8000)...
start "Daphne ASGI Server" cmd /k "color 0A && echo Starting Daphne ASGI Server... && python -m daphne -b 0.0.0.0 -p 8000 BusTrackingSystem.asgi:application"

echo [+] Starting ngrok http tunnel (Port 8000)...
start "ngrok Tunnel" cmd /k "color 0D && echo Starting ngrok tunnel on port 8000... && %NGROK_CMD% http 8000"

echo ====================================================
echo [SUCCESS] Daphne and ngrok are launching in separate windows.
echo Please check the new windows to ensure they start correctly.
echo ====================================================
echo.
pause
