# Guide d'installation Windows - Secure Print Service

Ce guide explique comment installer et configurer le Secure Print Service sur Windows
pour qu'il démarre automatiquement avec les droits appropriés.

Le service est conçu pour fonctionner **uniquement en local** (127.0.0.1) et sur
**Windows** (gestion d'imprimantes via `pywin32`).

---

## 1. Vue d'ensemble des modes d'installation

Il existe maintenant deux niveaux d'installation :

- **Mode recommandé (pour les admins / utilisateurs finaux)**  
  Utiliser l'installeur Windows classique `SecurePrintServiceSetup.exe`.
  - Interface graphique standard.
  - Copie l'application dans `C:\Program Files\Secure Print Service`.
  - Crée une **tâche planifiée** pour démarrer le service automatiquement
    à chaque démarrage de Windows, avec **privilèges élevés**.

- **Mode avancé (pour les développeurs / cas particuliers)**  
  Utiliser directement les scripts PowerShell :
  - `scripts\install_windows.ps1` : installation & auto-start.
  - `scripts\uninstall_windows.ps1` : désinstallation.

Pour les équipes IT, **l'installeur est fortement recommandé** ; les scripts restent
disponibles mais ne sont plus nécessaires au quotidien.

---

## 2. Installation recommandée via installeur Windows

### 2.1. Prérequis

- Windows 10 ou supérieur.
- Droits administrateur sur le poste.
- Fichier `SecurePrintServiceSetup.exe` fourni (par ex. sur clé USB).

### 2.2. Étapes d'installation

1. Copier `SecurePrintServiceSetup.exe` sur le poste (bureau ou dossier temporaire).
2. Clic droit → **Exécuter en tant qu'administrateur**.
3. Suivre l'assistant :
   - Choisir (ou accepter) le répertoire d'installation
     (par défaut `C:\Program Files\Secure Print Service`).
   - Optionnel : cocher « Créer un raccourci sur le bureau ».
   - Laisser cochée l'option  
     **« Démarrer Secure Print Service automatiquement (tâche planifiée, privilèges élevés) »**  
     pour que le service démarre à chaque boot avec les bons droits.
4. En fin d'installation :
   - L'assistant propose de **lancer l'application immédiatement** (optionnel).

### 2.3. Ce que fait l'installeur

Lorsque l'option de démarrage automatique est cochée, l'installeur :

- Copie l'exécutable dans `{app}` (par défaut `C:\Program Files\Secure Print Service`).
- Copie la documentation dans `{app}\docs`.
- Copie `scripts\install_windows.ps1` dans `{app}\scripts`.
- Exécute silencieusement `install_windows.ps1` via PowerShell
  en utilisant les droits administrateur acquis par l'installeur.
  - Le script crée (ou met à jour) la **tâche planifiée Windows** :
    - Nom de la tâche : `Secure Print Service`.
    - Déclencheur : **Au démarrage**.
    - Run level : **Privilèges les plus élevés**.
    - Redémarrage automatique en cas d'échec (jusqu'à 3 tentatives).

Résultat : le service démarre automatiquement à chaque démarrage de Windows, sans que
l'utilisateur ait à lancer de script ou l'exécutable manuellement.

---

## 3. Vérifier l'installation

### 3.1. Vérifier la tâche planifiée

Depuis PowerShell (en admin ou non) :

```powershell
Get-ScheduledTask -TaskName "Secure Print Service"
```

La tâche doit exister et être `Ready` (prête).

### 3.2. Démarrer le service immédiatement

Si vous ne l'avez pas lancé en fin d'installation, vous pouvez démarrer la tâche :

```powershell
Start-ScheduledTask -TaskName "Secure Print Service"
```

### 3.3. Vérifier que le service fonctionne

- Vérifier la présence de l'icône dans la **zone de notification** (tray icon).
- Vérifier l'API de santé :

```powershell
Invoke-WebRequest -Uri "http://127.0.0.1:8765/health" -Method GET
```

La réponse doit être :

```json
{
  "status": "healthy",
  "service": "Secure Print Service",
  "version": "1.0.0"
}
```

- Vérifier les logs :  
  `%TEMP%\print_service\print_service.log`

---

## 4. Mode avancé : installation via script PowerShell

> Cette section est principalement destinée aux développeurs ou aux cas
> où l'on souhaite contrôler finement le chemin de l'exécutable.

### 4.1. Script `install_windows.ps1`

1. Ouvrir PowerShell en tant qu'administrateur.
2. Se placer dans le répertoire du projet ou du programme installé :

```powershell
cd "C:\chemin\vers\SecurePrintService"
```

3. Lancer le script :

```powershell
.\scripts\install_windows.ps1
```

Le script :

- Détecte automatiquement `SecurePrintService.exe` (dans `dist\` ou à côté).
- Crée/actualise la tâche planifiée `Secure Print Service`.
- Configure l'exécution avec privilèges élevés.

### 4.2. Spécifier manuellement le chemin de l'exécutable

Si le script ne trouve pas automatiquement l'exécutable :

```powershell
.\scripts\install_windows.ps1 -ExecutablePath "C:\chemin\vers\SecurePrintService.exe"
```

---

## 5. Désinstallation

### 5.1. Désinstallation via Panneau de configuration (recommandé)

Si l'installeur a été utilisé, vous pouvez désinstaller l'application comme
un logiciel classique :

- **Applications et fonctionnalités** (Windows 10/11)
  - Chercher « Secure Print Service ».
  - Cliquer sur **Désinstaller**.

Cette opération :

- Supprime les fichiers installés dans `{app}`.
- Supprime les entrées du menu Démarrer.
- Peut laisser la tâche planifiée en place selon la configuration ; si besoin,
  vous pouvez ensuite exécuter `scripts\uninstall_windows.ps1` pour nettoyer
  la configuration d'auto-démarrage.

### 5.2. Désinstallation via script PowerShell

Pour supprimer spécifiquement la tâche planifiée et, optionnellement, les
fichiers installés :

```powershell
cd "C:\chemin\vers\SecurePrintService"
.\scripts\uninstall_windows.ps1
```

Le script :

- Arrête et désactive la tâche planifiée `Secure Print Service`.
- Supprime la définition de la tâche.
- Peut supprimer le répertoire d'installation si vous le confirmez.

---

## 6. Dépannage (Windows)

### Le service ne démarre pas au boot

1. Vérifier la tâche planifiée :

```powershell
Get-ScheduledTask -TaskName "Secure Print Service" | Select-Object State, Enabled
```

2. Vérifier les logs :
   - `%TEMP%\print_service\print_service.log`
3. Relancer l'installeur `SecurePrintServiceSetup.exe` (ou le script
   `install_windows.ps1` en dernier recours).

### L'icône tray n'apparaît pas

- Vérifier que le processus `SecurePrintService.exe` est présent dans le Gestionnaire
  des tâches.
- Vérifier que l'icône n'est pas simplement masquée dans la zone de notification.
- Vérifier les logs pour détecter une erreur de démarrage.

### Le port 8765 est déjà utilisé

Le service ne pourra pas démarrer si le port 8765 est occupé.

- Arrêter l'application qui utilise déjà ce port.
- Ou modifier la configuration (développement) dans `src/config/config.py` puis
  reconstruire l'exécutable.

---

## 7. Résumé pour les équipes IT

- Vous recevez un fichier : `SecurePrintServiceSetup.exe`.
- Vous l'exécutez **en tant qu'administrateur**.
- Vous laissez cochée l'option de démarrage automatique.
- Le service apparaîtra dans la zone de notification et démarrera à chaque
  démarrage de Windows, de façon silencieuse.

Tous les détails complémentaires (API, intégration frontend, etc.) se trouvent
dans les autres documents du dossier `docs/`.

