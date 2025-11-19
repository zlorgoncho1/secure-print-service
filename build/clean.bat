@echo off
REM Clean build artifacts for Secure Print Service

echo ========================================
echo Cleaning Build Artifacts
echo ========================================
echo.

REM Get directories
set BUILD_DIR=%~dp0
set PROJECT_ROOT=%BUILD_DIR%..

REM Clean build directories
if exist "%BUILD_DIR%build" (
    echo Removing "%BUILD_DIR%build"
    rmdir /s /q "%BUILD_DIR%build"
)

if exist "%BUILD_DIR%dist" (
    echo Removing "%BUILD_DIR%dist"
    rmdir /s /q "%BUILD_DIR%dist"
)

if exist "%PROJECT_ROOT%\dist" (
    echo Removing "%PROJECT_ROOT%\dist"
    rmdir /s /q "%PROJECT_ROOT%\dist"
)

REM Clean __pycache__
echo Cleaning __pycache__ directories...
for /d /r "%PROJECT_ROOT%" %%d in (__pycache__) do (
    if exist "%%d" (
        echo   Removing "%%d"
        rmdir /s /q "%%d" 2>nul
    )
)

REM Clean .pyc files
echo Cleaning .pyc files...
del /s /q "%PROJECT_ROOT%\*.pyc" 2>nul

echo.
echo ========================================
echo Clean completed successfully!
echo ========================================
pause
