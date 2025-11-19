# Script de désinstallation Windows pour Secure Print Service
# Supprime la tâche planifiée et le raccourci du dossier Startup

$ErrorActionPreference = "Stop"
$TaskName = "Secure Print Service"
$StartupFolderPath = "$env:APPDATA\Microsoft\Windows\Start Menu\Programs\Startup"
$ShortcutName = "Secure Print Service.lnk"

# Fonction pour vérifier les droits administrateur
function Test-Administrator {
    $currentUser = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = New-Object Security.Principal.WindowsPrincipal($currentUser)
    return $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

# Fonction principale
function Main {
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host "Désinstallation Secure Print Service" -ForegroundColor Cyan
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host ""
    
    $removedItems = @()
    $errors = @()
    
    # Supprimer la tâche planifiée
    Write-Host "Recherche de la tâche planifiée..." -ForegroundColor Cyan
    $task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    
    if ($task) {
        $isAdmin = Test-Administrator
        if (-not $isAdmin) {
            Write-Host "⚠ Les droits administrateur sont requis pour supprimer la tâche planifiée." -ForegroundColor Yellow
            Write-Host "  La tâche planifiée ne sera pas supprimée." -ForegroundColor Yellow
        }
        else {
            try {
                Write-Host "Suppression de la tâche planifiée '$TaskName'..." -ForegroundColor Yellow
                Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
                Write-Host "✓ Tâche planifiée supprimée" -ForegroundColor Green
                $removedItems += "Tâche planifiée"
            }
            catch {
                Write-Host "✗ Erreur lors de la suppression de la tâche: $_" -ForegroundColor Red
                $errors += "Tâche planifiée: $_"
            }
        }
    }
    else {
        Write-Host "Aucune tâche planifiée trouvée" -ForegroundColor Gray
    }
    
    Write-Host ""
    
    # Supprimer le raccourci du dossier Startup
    Write-Host "Recherche du raccourci dans le dossier Startup..." -ForegroundColor Cyan
    $shortcutPath = Join-Path $StartupFolderPath $ShortcutName
    
    if (Test-Path $shortcutPath) {
        try {
            Write-Host "Suppression du raccourci..." -ForegroundColor Yellow
            Remove-Item -Path $shortcutPath -Force
            Write-Host "✓ Raccourci supprimé" -ForegroundColor Green
            $removedItems += "Raccourci Startup"
        }
        catch {
            Write-Host "✗ Erreur lors de la suppression du raccourci: $_" -ForegroundColor Red
            $errors += "Raccourci: $_"
        }
    }
    else {
        Write-Host "Aucun raccourci trouvé dans le dossier Startup" -ForegroundColor Gray
    }
    
    Write-Host ""
    
    # Résumé
    if ($removedItems.Count -gt 0) {
        Write-Host "========================================" -ForegroundColor Green
        Write-Host "Éléments supprimés:" -ForegroundColor Green
        foreach ($item in $removedItems) {
            Write-Host "  ✓ $item" -ForegroundColor Green
        }
        Write-Host "========================================" -ForegroundColor Green
    }
    
    if ($errors.Count -gt 0) {
        Write-Host ""
        Write-Host "========================================" -ForegroundColor Red
        Write-Host "Erreurs rencontrées:" -ForegroundColor Red
        foreach ($error in $errors) {
            Write-Host "  ✗ $error" -ForegroundColor Red
        }
        Write-Host "========================================" -ForegroundColor Red
        exit 1
    }
    
    if ($removedItems.Count -eq 0) {
        Write-Host "Aucun élément à supprimer trouvé." -ForegroundColor Yellow
        Write-Host "Le service n'était peut-être pas installé." -ForegroundColor Yellow
    }
    else {
        Write-Host ""
        Write-Host "Désinstallation terminée avec succès!" -ForegroundColor Green
    }
}

# Exécuter le script principal
Main

