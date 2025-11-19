@echo off
REM Build script for Secure Print Service
REM Runs the Python build script

echo ========================================
echo Secure Print Service - Build
echo ========================================
echo.

python "%~dp0build.py"

if %errorLevel% neq 0 (
    echo.
    echo Build failed!
    pause
    exit /b 1
)

echo.
echo Build successful!
pause
