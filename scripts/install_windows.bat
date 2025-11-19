@echo off
REM Script d'installation Windows pour Secure Print Service (version batch)
REM Alternative simple utilisant schtasks.exe

setlocal enabledelayedexpansion

set TASK_NAME=Secure Print Service
set SCRIPT_DIR=%~dp0
set PARENT_DIR=%SCRIPT_DIR%..

echo ========================================
echo Installation Secure Print Service
echo ========================================
echo.

REM Vérifier les droits administrateur
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo ERREUR: Les droits administrateur sont requis pour ce script.
    echo Veuillez exécuter ce script en tant qu'administrateur.
    pause
    exit /b 1
)

REM Chercher l'exécutable
set EXE_PATH=
if exist "%PARENT_DIR%\*.exe" (
    for %%f in ("%PARENT_DIR%\*.exe") do (
        set EXE_PATH=%%f
        goto :found_exe
    )
)

REM Chercher main.py
if exist "%PARENT_DIR%\src\main.py" (
    where python >nul 2>&1
    if %errorLevel% equ 0 (
        for /f "delims=" %%p in ('where python') do set PYTHON=%%p
        set EXE_PATH=%PYTHON% "%PARENT_DIR%\src\main.py"
        goto :found_exe
    )
)

echo ERREUR: Impossible de trouver l'exécutable.
echo Veuillez spécifier le chemin dans le script.
pause
exit /b 1

:found_exe
echo Exécutable trouvé: %EXE_PATH%
echo.

REM Supprimer la tâche existante si elle existe
schtasks /query /tn "%TASK_NAME%" >nul 2>&1
if %errorLevel% equ 0 (
    echo Suppression de la tâche existante...
    schtasks /delete /tn "%TASK_NAME%" /f >nul 2>&1
)

REM Créer la tâche planifiée
echo Création de la tâche planifiée...
schtasks /create /tn "%TASK_NAME%" ^
    /tr "%EXE_PATH%" ^
    /sc onstart ^
    /ru "%USERDOMAIN%\%USERNAME%" ^
    /rl highest ^
    /f >nul 2>&1

if %errorLevel% neq 0 (
    echo ERREUR: Échec de la création de la tâche planifiée.
    pause
    exit /b 1
)

echo.
echo ========================================
echo Installation terminée avec succès!
echo ========================================
echo.
echo La tâche planifiée "%TASK_NAME%" a été créée.
echo Le service démarrera automatiquement au prochain démarrage de Windows.
echo.
echo Pour démarrer immédiatement, exécutez:
echo   schtasks /run /tn "%TASK_NAME%"
echo.
pause

