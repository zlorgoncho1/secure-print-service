# Documentation API - Secure Print Service

## Vue d'ensemble

L'API du **Secure Print Service** expose des endpoints HTTP locaux pour gérer
l'impression sécurisée de documents PDF.  
L'API est accessible uniquement sur `127.0.0.1` (localhost) pour des raisons
de sécurité.

- **URL de base** : `http://127.0.0.1:8765`
- **Format** : JSON pour les requêtes/réponses (sauf upload de fichier)

---

## Authentification

L'API utilise un système de **token de session** :

- Un seul token **actif par machine** à la fois.
- Le token est généré via `POST /sync`.
- Le token doit être fourni pour `POST /print` et `POST /disconnect`.
- Le token est invalidé via `POST /disconnect` ou lors d'un nouveau `POST /sync`.

### Format du token

- 64 caractères hexadécimaux (`0-9`, `a-f`, `A-F`).
- Exemple :  
  `9f3c7a21b4d58e6f0c12ab34d9e7f5c2a1b3d4e5f6a7b8c9d0e1f2a3b4c5d6e7`

Toute valeur qui ne respecte pas ce format (longueur ≠ 64 ou caractères non
hexadécimaux) sera rejetée avec une **erreur 401**.

---

## Endpoints

### 1. `POST /sync`

Génère un nouveau token de session et retourne les informations de
l'imprimante configurée.

**Requête** :

```http
POST /sync HTTP/1.1
Host: 127.0.0.1:8765
Content-Type: application/json
```

Corps vide (`{}`) ou absent.

**Réponse** (200 OK) :

```json
{
  "token": "9f3c7a21b4d58e6f0c12ab34d9e7f5c2a1b3d4e5f6a7b8c9d0e1f2a3b4c5d6e7",
  "status": "connected",
  "printer": "HP LaserJet Pro" 
}
```

- `token` : nouveau token hexadécimal (64 caractères).
- `status` : `"connected"` si la génération a réussi.
- `printer` : nom de l'imprimante actuellement configurée, ou `null`.

**Comportement** :

- Génère un nouveau token cryptographiquement sécurisé.
- Invalide automatiquement l'ancien token s'il existe.
- Retourne l'imprimante configurée (ou `null` si aucune).

**Codes d'erreur possibles** :

- `500` : erreur lors de la génération du token.

**Exemple (curl)** :

```bash
curl -X POST http://127.0.0.1:8765/sync
```

---

### 2. `POST /print`

Imprime un fichier PDF sur l'imprimante configurée.

**Requête** :

```http
POST /print HTTP/1.1
Host: 127.0.0.1:8765
Content-Type: multipart/form-data
```

Champs `form-data` :

- `token` (requis) : token de session obtenu via `/sync`.
- `pdf` (requis) : fichier PDF à imprimer.

**Example (curl)** :

```bash
curl -X POST http://127.0.0.1:8765/print \
  -F "token=9f3c7a21b4d58e6f0c12ab34d9e7f5c2a1b3d4e5f6a7b8c9d0e1f2a3b4c5d6e7" \
  -F "pdf=@document.pdf"
```

**Validation effectuée** :

- Token :
  - Présent.
  - Format correct (64 hex).
  - Valide et actif côté serveur.
- Fichier :
  - Type MIME `application/pdf` ou `application/x-pdf`.
  - Extension `.pdf`.
  - Taille ≤ `MAX_PDF_SIZE` (50 MB par défaut).
  - Structure interne PDF valide (via PyPDF2).
- Imprimante :
  - Une imprimante par défaut doit être configurée.
  - L'imprimante doit être physique (pas de PDF/XPS virtuel).
  - L'imprimante doit être disponible (connectée, accessible).

**Réponse** (200 OK) :

```json
{
  "success": true,
  "message": "PDF printed successfully to HP LaserJet Pro"
}
```

**Codes d'erreur** :

- `400` :
  - PDF invalide.
  - Imprimante non configurée.
  - Type de fichier incorrect.
  - Nom de fichier invalide (pas `.pdf`).
- `401` :
  - Token manquant.
  - Token invalide (format incorrect ou token inconnu/expiré).
- `413` :
  - Fichier trop volumineux (> 50 MB).
- `500` :
  - Erreur lors de l'impression (imprimante indisponible, problème système).

**Comportement interne** :

- Le PDF est enregistré dans un répertoire temporaire non visible
  (`config.TEMP_DIR`).
- L'impression est lancée silencieusement via le spooler Windows
  (aucune fenêtre ou popup n'est affichée).
- Le fichier temporaire est supprimé automatiquement (avec retries).
- Les imprimantes virtuelles sont filtrées et bloquées par configuration.

---

### 3. `POST /disconnect`

Invalide le token de session actif.

**Requête** :

```http
POST /disconnect HTTP/1.1
Host: 127.0.0.1:8765
Content-Type: application/json

{
  "token": "9f3c7a21b4d58e6f0c12ab34d9e7f5c2a1b3d4e5f6a7b8c9d0e1f2a3b4c5d6e7"
}
```

**Réponse** (200 OK) :

```json
{
  "success": true,
  "message": "Disconnected successfully"
}
```

**Codes d'erreur** :

- `401` :
  - Token manquant.
  - Token invalide (format incorrect ou token inconnu).
- `500` :
  - Erreur lors de l'invalidation du token.

**Comportement** :

- Invalide le token actif côté serveur.
- Après invalidation, toutes les requêtes `/print` échouent en 401 tant qu'un
  nouveau `/sync` n'a pas été effectué.

---

### 4. `GET /health`

Endpoint de vérification de santé du service (monitoring).

**Requête** :

```http
GET /health HTTP/1.1
Host: 127.0.0.1:8765
```

**Réponse** (200 OK) :

```json
{
  "status": "healthy",
  "service": "Secure Print Service",
  "version": "1.0.0"
}
```

**Utilisation** :

- Vérifier que le service est démarré.
- Récupérer la version du micro-service.

---

## Codes de réponse HTTP (récapitulatif)

- `200` : Requête réussie.
- `400` : Requête invalide (paramètres manquants, PDF invalide, etc.).
- `401` : Non autorisé (token manquant, invalide ou mal formé).
- `413` : Entité trop grande (PDF > taille maximale configurée).
- `500` : Erreur interne du serveur.

---

## Bonnes pratiques d'intégration

1. **Isoler la logique d'appel dans un service** (frontend).
2. **Masquer le token** côté UI (ne jamais l'afficher en clair complet).
3. **Toujours invalider le token** via `/disconnect` à la fin d'une session.
4. **Gérer explicitement les codes 400/401/413/500** pour afficher des
   messages utilisateur clairs.
5. **Ne jamais exposer l'API au réseau** (uniquement 127.0.0.1).

Pour des exemples d'intégration détaillés (TypeScript / Angular), voir
`docs/FRONTEND_IMPLEMENTATION.md`.

