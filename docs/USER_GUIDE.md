# Guide Utilisateur - Secure Print Service

## Vue d'ensemble

Le **Secure Print Service** est un service d'impression sécurisé qui fonctionne en
arrière‑plan sur votre ordinateur Windows. Il permet d'imprimer des documents PDF
de manière sécurisée, sans possibilité de modification ou de récupération des
fichiers par l'utilisateur.

### Fonctionnement

Le service :
- tourne automatiquement en arrière‑plan au démarrage de Windows (tâche planifiée),
- expose une API locale (127.0.0.1 uniquement) pour recevoir des demandes d'impression,
- imprime automatiquement et silencieusement sur l'imprimante physique configurée,
- ne permet pas l'accès aux PDF ou leur modification.

---

## Interface Tray Icon

### Localisation

Le service apparaît dans la **zone de notification** (barre des tâches, à côté de
l'horloge). L'icône peut être masquée : cliquer sur la petite flèche pour l’afficher.

### État de l'icône

- Icône **verte** : service connecté (un token actif existe).
- Icône **rouge** : service non connecté (aucun token actif).

### Menu contextuel

Clic droit sur l'icône pour accéder au menu :

#### Status
- Affiche l'état actuel : « Connected » ou « Not Connected ».
- Mis à jour automatiquement toutes les ~3 secondes.

#### Select Printer
- Sous‑menu listant toutes les imprimantes **physiques** disponibles.
- L'imprimante actuellement sélectionnée est marquée d'une coche.
- Cliquer sur une imprimante pour la définir comme imprimante par défaut.
- Les imprimantes PDF virtuelles (Microsoft Print to PDF, PDFCreator, etc.)
  sont automatiquement exclues de la liste.

#### Quit
- Arrête le service (il redémarrera automatiquement au prochain boot si l’installation
  a été faite avec la tâche planifiée).

---

## Intégration avec le Frontend

### Connexion au service

Le frontend (application web ou logiciel métier) se connecte au service via l'API locale :

- URL de base : `http://127.0.0.1:8765`

### Flux d'impression

1. **POST `/sync`** – Génération du token
   - Le frontend appelle cet endpoint pour obtenir un token de session.
   - Le service génère un nouveau token (64 caractères hex) et invalide l'ancien.
   - Réponse : `{ "token": "...", "status": "connected", "printer": "..." }`.

2. **POST `/print`** – Impression du PDF
   - Le frontend envoie le PDF avec le token.
   - Le service valide le token, le type de fichier, la taille et la structure du PDF.
   - L'impression est lancée automatiquement et silencieusement.
   - Réponse : `{ "success": true, "message": "PDF printed successfully to ..." }`.

3. **POST `/disconnect`** – Déconnexion
   - Le frontend invalide le token pour fermer la session.
   - Après déconnexion, aucune impression n'est possible tant qu'un nouveau `/sync`
     n'est pas effectué.
   - Réponse : `{ "success": true, "message": "Disconnected successfully" }`.

### Exemple d'intégration (JavaScript)

```javascript
// 1. Connexion
const syncResponse = await fetch('http://127.0.0.1:8765/sync', { method: 'POST' });
const { token, printer } = await syncResponse.json();

// 2. Impression
const formData = new FormData();
formData.append('token', token);
formData.append('pdf', pdfFile); // File object

const printResponse = await fetch('http://127.0.0.1:8765/print', {
    method: 'POST',
    body: formData,
});
const result = await printResponse.json();

// 3. Déconnexion
await fetch('http://127.0.0.1:8765/disconnect', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ token }),
});
```

---

## Comportement attendu

### Impression automatique

- L'impression se fait automatiquement dès réception du PDF.
- Aucun popup ou fenêtre d'impression n’apparaît.
- Le PDF est imprimé immédiatement sur l'imprimante configurée.
- Le fichier temporaire est supprimé automatiquement après impression.

### Gestion des erreurs

En cas d'erreur :

- **Imprimante indisponible** : erreur 500, le frontend doit afficher un message à l’utilisateur.
- **Token invalide ou expiré** : erreur 401, le frontend doit refaire un `/sync`.
- **PDF invalide** : erreur 400 avec message explicite.
- **Imprimante non configurée** : erreur 400, l'utilisateur doit sélectionner une imprimante via le tray icon.

### Sécurité

- Un seul token actif par machine à la fois.
- Aucun accès aux PDF : les fichiers temporaires ne sont jamais exposés à l’utilisateur.
- Chemin temporaire fixe, non modifiable.
- Imprimantes virtuelles bloquées (PDF, XPS, etc.).

---

## FAQ (Questions fréquentes)

### Le service ne démarre pas au boot

Vérifications :
1. Vérifier que la tâche planifiée existe :
   ```powershell
   Get-ScheduledTask -TaskName "Secure Print Service"
   ```
2. Vérifier les logs : `%TEMP%\print_service\print_service.log`.
3. Vérifier que l’exécutable existe toujours à l’emplacement configuré.

Solution : réinstaller via l’installeur `SecurePrintServiceSetup.exe`, ou relancer le
script d’installation avancé si vous êtes développeur.

### L'icône tray n'apparaît pas

Vérifications :
1. Vérifier que le processus `SecurePrintService.exe` est présent dans le Gestionnaire des tâches.
2. Vérifier la zone de notification (icône éventuellement masquée).
3. Vérifier les logs pour des erreurs de démarrage.

Solution : redémarrer le service (tâche planifiée ou relancer l’exe) ou réinstaller.

### L'impression ne fonctionne pas

Vérifications :
1. Vérifier qu'une imprimante est sélectionnée via le tray icon.
2. Vérifier que l'imprimante est allumée et connectée.
3. Vérifier les logs pour des erreurs d'impression.
4. Tester l'impression depuis une autre application pour vérifier l’imprimante.

Solution : sélectionner une imprimante valide via le tray icon, puis réessayer.

### Erreur "Port déjà utilisé"

Le port 8765 est déjà utilisé par une autre application.

Solution :
- arrêter l'autre application qui utilise ce port,
- ou modifier le port dans la configuration (développement uniquement, nécessite recompilation).

### Erreur "Token invalide"

Le token a expiré ou a été invalidé.

Solution : le frontend doit refaire un appel à `/sync` pour obtenir un nouveau token.

### Comment changer l'imprimante ?

1. Clic droit sur l'icône tray.
2. Sélectionner « Select Printer ».
3. Choisir l'imprimante souhaitée dans la liste.
4. L'imprimante est immédiatement configurée comme imprimante par défaut.

### Le service peut‑il être désactivé ?

Oui, via le menu tray icon → « Quit ».  
Si le démarrage automatique est configuré (tâche planifiée), le service
sera relancé automatiquement au prochain démarrage de Windows.

### Où sont stockés les logs ?

Les logs sont dans : `%TEMP%\print_service\print_service.log`  
Rotation automatique (10 MB par fichier, 5 fichiers de sauvegarde).

---

## Dépannage

### Vérifier que le service fonctionne

1. Vérifier l'icône tray (visible dans la zone de notification).
2. Tester l'API de santé :
   ```powershell
   Invoke-WebRequest -Uri "http://127.0.0.1:8765/health" -Method GET
   ```
   La réponse doit être :
   ```json
   { "status": "healthy", "service": "Secure Print Service", "version": "1.0.0" }
   ```
3. Vérifier les logs :
   - `%TEMP%\print_service\print_service.log`

### Redémarrer le service

**Via la tâche planifiée (recommandé)** :

```powershell
Start-ScheduledTask -TaskName "Secure Print Service"
```

**Via le menu Démarrer / Gestionnaire des tâches** :
- arrêter l’exe si nécessaire,
- relancer « Secure Print Service » via le raccourci ou l’installeur.

### Réinstaller le service

**Chemin standard (recommandé)** :
- désinstaller via **Applications et fonctionnalités** (chercher « Secure Print Service »),
- relancer `SecurePrintServiceSetup.exe`.

**Chemin avancé (scripts)** :
- `.\scripts\uninstall_windows.ps1` pour supprimer la tâche planifiée et le démarrage automatique,
- `.\scripts\install_windows.ps1` pour recréer la tâche (réservé aux utilisateurs avancés).

---

## Support

Pour plus d'aide :
- Consulter les logs : `%TEMP%\print_service\print_service.log`.
- Voir la documentation API : `docs/API.md`.
- Voir le guide d'installation Windows : `docs/INSTALL_WINDOWS.md`.

---

**Version** : 1.0.0  
**Dernière mise à jour** : 2025-11-19

