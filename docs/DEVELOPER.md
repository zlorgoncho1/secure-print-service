# Documentation Développeur - Secure Print Service

## 1. Architecture

### 1.1 Structure modulaire

Le code est organisé en modules avec responsabilités claires :

```text
src/
  api/          # Module API (FastAPI)
    server.py      # Initialisation FastAPI, middleware, DI
    endpoints.py   # Routes HTTP (/sync, /print, /disconnect, /health)
  token/        # Module Token/Session
    token_manager.py  # Génération/validation/invalidation de tokens
  printing/     # Module Impression
    printer_manager.py  # Gestion imprimantes (liste, sélection, filtrage)
    print_service.py    # Service d'impression silencieuse, fichiers temporaires
  config/       # Module Configuration (immutables)
    config.py
  logging/      # Module Logging
    logger.py       # Logger centralisé, rotation, masquage données sensibles
  ui/           # Module UI Tray
    tray_icon.py    # Icône de barre système, menu, sélection imprimante
  main.py       # Point d’entrée applicatif (exe)
```

Principes :

- Séparation des responsabilités (SRP).
- L’API dépend des autres modules, jamais l’inverse.
- Configuration centralisée et immuable (`src/config/config.py`).
- Modules testables indépendamment (unitaires + intégration).

### 1.2 Flux de données

```text
Frontend → API Endpoints → TokenManager (validation)
                        → PrintService → PrinterManager
                        → Logger (audit, sécurité)
```

## 2. Comportement runtime

- Serveur HTTP local **FastAPI + uvicorn** sur `127.0.0.1:8765`.
- Icône de tray `TrayIcon` (pystray + Pillow) pour :
  - voir l’état (Connected / Not Connected),
  - choisir l’imprimante physique par défaut,
  - quitter le service.
- Système de token :
  - un seul token actif par machine,
  - génération via `POST /sync`,
  - format : **64 caractères hexadécimaux** (`0-9a-f`),
  - validation stricte côté API (Pydantic + contrôles manuels).
- Impression :
  - validation du PDF via PyPDF2 (structure + au moins une page),
  - taille maximale contrôlée (`config.MAX_PDF_SIZE`),
  - filtrage des imprimantes virtuelles (PDF, XPS, etc.),
  - impression silencieuse via spooler Windows (pywin32),
  - fichiers temporaires dans `config.TEMP_DIR` avec suppression
    automatique (retries + cleanup au démarrage).
- Logging :
  - rotation, masquage des chemins et tokens,
  - fonctions dédiées : `log_print_attempt`, `log_security_event`,
    `log_api_request`, `log_token_event`.

## 3. Environnement de développement

### 3.1 Prérequis

- Windows 10/11.
- Python 3.8+ (développé et testé en 3.12).
- `pip install -r requirements.txt`.

### 3.2 Lancement en mode développement

Depuis la racine du projet :

```bash
python run.py
```

Ce script ajoute automatiquement la racine au `PYTHONPATH` et appelle
`src.main.main()`.

## 4. Tests

### 4.1 Structure des tests

```text
tests/
  test_api.py              # Tests d’intégration API
  test_token_manager.py    # Tests unitaires TokenManager
  test_printer_manager.py  # Tests unitaires PrinterManager
  test_print_service.py    # Tests unitaires PrintService
  test_config.py           # Tests Configuration
  test_logging.py          # Tests Logging
  test_tray_icon.py        # Tests UI Tray
```

### 4.2 Exécution des tests

```bash
pytest tests/
```

Avec couverture :

```bash
pytest tests/ --cov=src --cov-report=html
```

### 4.3 Tests de l’exécutable

```bash
python build/test_exe.py
```

Ce script :
- démarre `dist/SecurePrintService.exe`,
- teste `/health`, `/sync`, `/disconnect`,
- affiche le résultat et arrête l’exe proprement.

## 5. Build & Packaging

### 5.1 Build de l’exécutable (PyInstaller)

Prérequis :

```bash
pip install -r requirements.txt
pip install -r build/requirements-build.txt
```

Build :

```bash
python build/build.py
```

Cela :
- nettoie les anciens artefacts,
- lance PyInstaller avec `build/build.spec`,
- crée `dist/SecurePrintService.exe`.

Spécifications principales (`build/build.spec`) :

- **Mode** : one-file (exécutable unique).
- **Console** : désactivée (tray app silent).
- **Hidden imports** : pywin32, pystray, FastAPI, uvicorn, etc.
- **Data** : fichier `VERSION`, binaires éventuels (Ghostscript) dans `bin/`.

Structure de sortie :

```text
dist/
  SecurePrintService.exe         # Exécutable final (portable)
  SecurePrintServiceSetup.exe    # Installeur Windows (Inno Setup), après compilation
```

### 5.2 Installeur Windows (Inno Setup)

Fichier : `build/installer.iss`

Usage :

1. Exécuter `python build/build.py` pour générer `dist/SecurePrintService.exe`.
2. Ouvrir `build/installer.iss` dans Inno Setup.
3. Compiler → `dist/SecurePrintServiceSetup.exe`.

L’installeur :
- copie l’exe dans `C:\Program Files\Secure Print Service` (par défaut),
- copie `scripts\install_windows.ps1` dans `{app}\scripts`,
- propose un raccourci bureau optionnel,
- crée une tâche planifiée « Secure Print Service » (via `install_windows.ps1`)
  pour démarrage automatique au boot avec privilèges élevés,
- peut lancer l’application immédiatement en fin d’installation.

Voir `docs/INSTALL_WINDOWS.md` pour les détails d’installation côté IT.

## 6. Déploiement

### 6.1 Chemin recommandé (admins / production)

1. Générer `SecurePrintServiceSetup.exe` (voir ci‑dessus).
2. Remettre l’installeur aux équipes IT.
3. Sur chaque poste :
   - exécuter l’installeur en tant qu’administrateur,
   - laisser cochée l’option de démarrage automatique (tâche planifiée),
   - choisir éventuellement le raccourci bureau.

Le service démarrera ensuite automatiquement à chaque boot.

### 6.2 Chemin avancé (scripts PowerShell)

Les scripts restent disponibles pour les cas avancés :

- `scripts\install_windows.ps1` :
  - détecte l’exe,
  - crée la tâche planifiée `Secure Print Service`.
- `scripts\uninstall_windows.ps1` :
  - supprime la tâche planifiée et le raccourci de démarrage.

En pratique, l’installeur Inno Setup appelle déjà `install_windows.ps1`
pour configurer la tâche planifiée.

## 7. Règles de sécurité et d’architecture

### 7.1 Sécurité

- Serveur **uniquement** sur `127.0.0.1`.
- PDF jamais accessible par l’utilisateur (temp dir non exposé).
- Token en mémoire uniquement (pas de persistance disque).
- Chemin temporaire non modifiable (config immuable).
- Imprimantes virtuelles bloquées (PDF/XPS/FAX, etc.).
- Taille des PDF limitée (`MAX_PDF_SIZE`) pour éviter le DoS.
- Logs avec masquage des chemins et tokens.

### 7.2 Architecture

- Code modulaire, pas de monolithe.
- API couche la plus haute, dépend des modules internes seulement.
- Config centralisée et immuable.
- Modules testables séparément.

## 8. Contribution

- Utiliser les **type hints** partout.
- Documenter les fonctions et classes via docstrings.
- Ajouter des tests pour toute nouvelle fonctionnalité.
- Utiliser le logger centralisé (`src.logging.logger`), jamais `print()`.

Checklist avant commit :

- [ ] Tests ok (`pytest`).
- [ ] Documentation mise à jour (README + docs pertinents).
- [ ] Pas de secrets / données sensibles dans le code ou les logs.
- [ ] Respect des règles de sécurité et d’architecture.

---

**Version** : 1.0.0  
**Dernière mise à jour** : 2025-11-19

