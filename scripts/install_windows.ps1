# Script d'installation Windows pour Secure Print Service
# Ce script configure le démarrage automatique du service au boot

param(
    [switch]$StartupFolder,
    [string]$ExecutablePath = ""
)

$ErrorActionPreference = "Stop"
$TaskName = "Secure Print Service"
$StartupFolderPath = "$env:APPDATA\Microsoft\Windows\Start Menu\Programs\Startup"

# Fonction pour vérifier les droits administrateur
function Test-Administrator {
    $currentUser = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = New-Object Security.Principal.WindowsPrincipal($currentUser)
    return $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

# Fonction pour obtenir le chemin de l'exécutable
function Get-ExecutablePath {
    if ($ExecutablePath -and (Test-Path $ExecutablePath)) {
        return (Resolve-Path $ExecutablePath).Path
    }
    
    # Chercher dans le répertoire courant
    $scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
    $parentDir = Split-Path -Parent $scriptDir
    
    # Chercher spécifiquement SecurePrintService.exe dans dist/
    $distExe = Join-Path $parentDir "dist\SecurePrintService.exe"
    if (Test-Path $distExe) {
        return (Resolve-Path $distExe).Path
    }
    
    # Chercher un .exe dans le répertoire parent (fallback)
    $exePath = Get-ChildItem -Path $parentDir -Filter "*.exe" -Recurse -ErrorAction SilentlyContinue | 
               Where-Object { $_.Name -like "*print*" -or $_.Name -like "*secure*" } | 
               Select-Object -First 1
    
    if ($exePath) {
        return $exePath.FullName
    }
    
    # Chercher main.py
    $mainPy = Join-Path $parentDir "src\main.py"
    if (Test-Path $mainPy) {
        $python = (Get-Command python -ErrorAction SilentlyContinue).Source
        if ($python) {
            return "$python `"$mainPy`""
        }
    }
    
    throw "Impossible de trouver l'exécutable. Spécifiez le chemin avec -ExecutablePath"
}

# Fonction pour installer via Startup Folder
function Install-StartupFolder {
    param([string]$ExePath)
    
    Write-Host "Installation via dossier Startup..." -ForegroundColor Cyan
    
    $shortcutPath = Join-Path $StartupFolderPath "Secure Print Service.lnk"
    
    try {
        $WshShell = New-Object -ComObject WScript.Shell
        $Shortcut = $WshShell.CreateShortcut($shortcutPath)
        $Shortcut.TargetPath = $ExePath
        $Shortcut.WorkingDirectory = Split-Path -Parent $ExePath
        $Shortcut.Save()
        
        Write-Host "✓ Raccourci créé dans le dossier Startup" -ForegroundColor Green
        Write-Host "  Chemin: $shortcutPath" -ForegroundColor Gray
        return $true
    }
    catch {
        Write-Host "✗ Erreur lors de la création du raccourci: $_" -ForegroundColor Red
        return $false
    }
}

# Fonction pour installer via Scheduled Task
function Install-ScheduledTask {
    param([string]$ExePath)
    
    Write-Host "Installation via Tâche Planifiée (recommandé)..." -ForegroundColor Cyan
    
    # Supprimer la tâche existante si elle existe
    $existingTask = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    if ($existingTask) {
        Write-Host "Suppression de la tâche existante..." -ForegroundColor Yellow
        Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue
    }
    
    try {
        # Créer l'action
        $action = New-ScheduledTaskAction -Execute $ExePath
        
        # Créer le déclencheur (au démarrage)
        $trigger = New-ScheduledTaskTrigger -AtStartup
        
        # Créer les paramètres
        $settings = New-ScheduledTaskSettingsSet `
            -AllowStartIfOnBatteries `
            -DontStopIfGoingOnBatteries `
            -StartWhenAvailable `
            -RestartCount 3 `
            -RestartInterval (New-TimeSpan -Minutes 1)
        
        # Créer le principal (avec privilèges élevés)
        $principal = New-ScheduledTaskPrincipal `
            -UserId "$env:USERDOMAIN\$env:USERNAME" `
            -LogonType S4U `
            -RunLevel Highest
        
        # Enregistrer la tâche
        Register-ScheduledTask `
            -TaskName $TaskName `
            -Action $action `
            -Trigger $trigger `
            -Settings $settings `
            -Principal $principal `
            -Description "Secure Print Service - Démarrage automatique au boot" | Out-Null
        
        Write-Host "✓ Tâche planifiée créée avec succès" -ForegroundColor Green
        Write-Host "  Nom: $TaskName" -ForegroundColor Gray
        Write-Host "  Déclencheur: Au démarrage" -ForegroundColor Gray
        Write-Host "  Privilèges: Élevés" -ForegroundColor Gray
        
        return $true
    }
    catch {
        Write-Host "✗ Erreur lors de la création de la tâche planifiée: $_" -ForegroundColor Red
        return $false
    }
}

# Fonction principale
function Main {
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host "Installation Secure Print Service" -ForegroundColor Cyan
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host ""
    
    # Vérifier les droits administrateur (requis pour Scheduled Task)
    $isAdmin = Test-Administrator
    if (-not $isAdmin -and -not $StartupFolder) {
        Write-Host "⚠ ATTENTION: Les droits administrateur sont requis pour créer une tâche planifiée." -ForegroundColor Yellow
        Write-Host "  Utilisez -StartupFolder pour une installation sans droits admin, ou" -ForegroundColor Yellow
        Write-Host "  exécutez ce script en tant qu'administrateur." -ForegroundColor Yellow
        Write-Host ""
        $response = Read-Host "Voulez-vous utiliser le dossier Startup à la place? (O/N)"
        if ($response -eq "O" -or $response -eq "o") {
            $StartupFolder = $true
        }
        else {
            Write-Host "Installation annulée." -ForegroundColor Red
            exit 1
        }
    }
    
    # Obtenir le chemin de l'exécutable
    try {
        $exePath = Get-ExecutablePath
        Write-Host "Exécutable trouvé: $exePath" -ForegroundColor Green
        Write-Host ""
    }
    catch {
        Write-Host "✗ Erreur: $_" -ForegroundColor Red
        exit 1
    }
    
    # Vérifier que l'exécutable existe
    if ($exePath -match '^".*"$') {
        # C'est une commande Python, on ne peut pas vérifier le chemin directement
        Write-Host "Commande Python détectée" -ForegroundColor Gray
    }
    elseif (-not (Test-Path $exePath)) {
        Write-Host "✗ Erreur: L'exécutable n'existe pas: $exePath" -ForegroundColor Red
        exit 1
    }
    
    # Choisir la méthode d'installation
    if ($StartupFolder) {
        $success = Install-StartupFolder -ExePath $exePath
    }
    else {
        $success = Install-ScheduledTask -ExePath $exePath
    }
    
    if ($success) {
        Write-Host ""
        Write-Host "========================================" -ForegroundColor Green
        Write-Host "Installation terminée avec succès!" -ForegroundColor Green
        Write-Host "========================================" -ForegroundColor Green
        Write-Host ""
        Write-Host "Le service démarrera automatiquement au prochain démarrage de Windows." -ForegroundColor Cyan
        Write-Host ""
        Write-Host "Pour démarrer immédiatement, exécutez:" -ForegroundColor Yellow
        if (-not $StartupFolder) {
            Write-Host "  Start-ScheduledTask -TaskName '$TaskName'" -ForegroundColor White
        }
        else {
            Write-Host "  & '$exePath'" -ForegroundColor White
        }
    }
    else {
        Write-Host ""
        Write-Host "✗ Installation échouée" -ForegroundColor Red
        exit 1
    }
}

# Exécuter le script principal
Main

