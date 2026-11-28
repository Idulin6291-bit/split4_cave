@echo off
cd /d "%~dp0"

if not exist game.exe (
    echo game.exe not found.
    echo Please run build_run.bat first.
    pause
    exit /b 1
)

game.exe
