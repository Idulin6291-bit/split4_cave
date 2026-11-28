@echo off
cd /d "%~dp0"

set GCC=E:\cpp\Dev-Cpp\MinGW64\bin\gcc.exe
if not exist "%GCC%" set GCC=gcc

echo Compiling...
"%GCC%" -std=c99 -Wall -Wextra -o game.exe main.c game.c move.c action.c extra.c
if errorlevel 1 (
    echo.
    echo Compile failed. Read the errors above.
    pause
    exit /b 1
)

echo.
echo Compile OK. Starting game...
game.exe
