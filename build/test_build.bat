@echo off
REM Test the built executable

echo ========================================
echo Testing SecurePrintService.exe
echo ========================================
echo.

python "%~dp0test_exe.py"

if %errorLevel% neq 0 (
    echo.
    echo Tests failed!
    pause
    exit /b 1
)

echo.
echo All tests passed!
pause
