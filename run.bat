@echo off
REM Script de lancement Windows pour Secure Print Service

echo ========================================
echo Secure Print Service - Lancement
echo ========================================
echo.

python run.py

if %errorLevel% neq 0 (
    echo.
    echo Erreur lors du lancement!
    pause
    exit /b 1
)

