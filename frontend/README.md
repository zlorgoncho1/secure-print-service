# Secure Print Service - Frontend Test Client

Interface Angular pour tester l'API Secure Print Service en local.

## Vue d'ensemble

Cette application Angular permet de tester toutes les fonctionnalités de l'API Secure Print Service (`http://127.0.0.1:8765`) via une interface utilisateur moderne et intuitive.

### Fonctionnalités

- **Gestion de connexion** : Se connecter et obtenir un token d'authentification
- **Upload de PDF** : Glisser-déposer ou sélectionner des fichiers PDF pour impression
- **Monitoring** : Vérification automatique de la santé du service toutes les 5 secondes
- **Gestion des erreurs** : Messages d'erreur clairs et actions suggérées
- **Design responsive** : Fonctionne sur desktop, tablette et mobile

## Prérequis

- **Node.js** : Version 18.x ou supérieure
- **npm** : Version 9.x ou supérieure
- **Angular CLI** : Version 17.x (installé automatiquement)
- **Service Backend** : Secure Print Service doit être démarré sur `http://127.0.0.1:8765`

## Installation

### 1. Installation des dépendances

```bash
cd frontend
npm install
```

Cette commande installera :
- Angular 17.3.0
- RxJS 7.8.0
- TypeScript 5.4.2
- Toutes les dépendances nécessaires

### 2. Vérification de l'installation

```bash
npm list @angular/core
```

Vous devriez voir la version d'Angular installée.

## Démarrage

### Mode Développement

```bash
npm start
# ou
ng serve
```

L'application sera accessible à l'adresse : **http://localhost:4200**

Le serveur de développement se recharge automatiquement lorsque vous modifiez les fichiers.

### Mode Production

```bash
npm run build:prod
# ou
ng build --configuration production
```

Les fichiers compilés seront dans le dossier `dist/secure-print-client/`.

Pour servir les fichiers de production localement :

```bash
npx http-server dist/secure-print-client -p 4200
```

## Structure du Projet

```
frontend/
├── src/
│   ├── app/
│   │   ├── components/
│   │   │   ├── connection-status/        # Gestion de la connexion
│   │   │   │   ├── connection-status.component.ts
│   │   │   │   ├── connection-status.component.html
│   │   │   │   └── connection-status.component.css
│   │   │   ├── pdf-upload/               # Upload et impression PDF
│   │   │   │   ├── pdf-upload.component.ts
│   │   │   │   ├── pdf-upload.component.html
│   │   │   │   └── pdf-upload.component.css
│   │   │   └── health-status/            # Monitoring du service
│   │   │       ├── health-status.component.ts
│   │   │       ├── health-status.component.html
│   │   │       └── health-status.component.css
│   │   ├── services/
│   │   │   ├── api.service.ts            # Service HTTP pour API
│   │   │   └── token.service.ts          # Gestion des tokens
│   │   ├── models/
│   │   │   ├── sync-response.model.ts
│   │   │   ├── print-response.model.ts
│   │   │   ├── health-response.model.ts
│   │   │   ├── disconnect-response.model.ts
│   │   │   └── index.ts
│   │   ├── app.component.ts              # Composant principal
│   │   ├── app.component.html
│   │   ├── app.component.css
│   │   └── app.module.ts                 # Module principal
│   ├── environments/
│   │   ├── environment.ts                # Configuration dev
│   │   └── environment.prod.ts           # Configuration prod
│   ├── styles.css                        # Styles globaux
│   ├── index.html                        # Page HTML principale
│   └── main.ts                           # Point d'entrée Angular
├── angular.json                          # Configuration Angular CLI
├── tsconfig.json                         # Configuration TypeScript
├── package.json                          # Dépendances npm
└── README.md                             # Ce fichier
```

## Utilisation

### 1. Démarrer le Backend

Assurez-vous que le Secure Print Service est démarré :

```bash
# Depuis la racine du projet
python src/main.py
# ou
python -m src.main
```

Le service doit être accessible sur `http://127.0.0.1:8765`.

### 2. Démarrer le Frontend

```bash
cd frontend
npm start
```

Ouvrez votre navigateur à `http://localhost:4200`.

### 3. Workflow d'utilisation

1. **Vérifier le statut** : Le composant "Statut du Service" devrait afficher "Service en ligne"
2. **Se connecter** : Cliquer sur "Se Connecter" dans la section "Statut de Connexion"
3. **Uploader un PDF** : Glisser-déposer un fichier PDF ou utiliser le bouton "Choisir un fichier"
4. **Imprimer** : Cliquer sur "Imprimer" pour envoyer le PDF à l'imprimante configurée
5. **Se déconnecter** : Cliquer sur "Se Déconnecter" pour invalider le token

## API Endpoints Utilisés

| Endpoint      | Méthode | Description                    |
|---------------|---------|--------------------------------|
| `/sync`       | POST    | Connexion et obtention du token |
| `/print`      | POST    | Impression d'un fichier PDF    |
| `/disconnect` | POST    | Déconnexion et invalidation token |
| `/health`     | GET     | Vérification statut du service |

## Fonctionnalités Détaillées

### Composant Connection Status

- **Connexion** : Obtenir un token d'authentification
- **Affichage du token** : Token masqué (8 premiers + 4 derniers caractères)
- **Nom de l'imprimante** : Affichage de l'imprimante configurée
- **Déconnexion** : Invalidation du token
- **Gestion d'état** : Badge visuel (connecté/déconnecté)

### Composant PDF Upload

- **Drag & Drop** : Zone de glisser-déposer intuitive
- **Validation** :
  - Extension `.pdf` uniquement
  - Taille maximale : 50 MB
- **Feedback visuel** :
  - Nom du fichier et taille affichés
  - Spinner pendant l'upload
  - Messages de succès/erreur
- **Sécurité** : Bouton désactivé si non connecté

### Composant Health Status

- **Vérification automatique** : Toutes les 5 secondes
- **Affichage** :
  - État du service (en ligne/hors ligne)
  - Version du service
  - Dernière vérification
- **Rafraîchissement manuel** : Bouton pour vérifier immédiatement

## Gestion des Erreurs

L'application gère les erreurs suivantes :

| Code | Erreur | Action suggérée |
|------|--------|-----------------|
| 0    | Service non démarré | Démarrer le service backend |
| 400  | Requête invalide | Vérifier le format du fichier PDF |
| 401  | Token invalide | Se reconnecter |
| 413  | Fichier trop volumineux | Réduire la taille du PDF (< 50 MB) |
| 500  | Erreur serveur | Réessayer |

## Configuration

### Changer l'URL de l'API

Modifier `src/environments/environment.ts` :

```typescript
export const environment = {
  production: false,
  apiUrl: 'http://127.0.0.1:8765'  // Modifier ici
};
```

### Changer l'intervalle de health check

Modifier `src/app/components/health-status/health-status.component.ts` :

```typescript
private readonly CHECK_INTERVAL = 5000; // en millisecondes
```

### Changer la taille max des fichiers

Modifier `src/app/components/pdf-upload/pdf-upload.component.ts` :

```typescript
readonly MAX_FILE_SIZE = 50 * 1024 * 1024; // en bytes
```

## Développement

### Ajouter un nouveau composant

```bash
ng generate component components/mon-composant
```

### Ajouter un nouveau service

```bash
ng generate service services/mon-service
```

### Linter le code

```bash
ng lint
```

## Build et Déploiement

### Build de production

```bash
npm run build:prod
```

Les fichiers seront dans `dist/secure-print-client/`.

### Déploiement

Pour déployer l'application :

1. **Serveur web statique** :
   ```bash
   # Copier les fichiers dist/ vers votre serveur web
   cp -r dist/secure-print-client/* /var/www/html/
   ```

2. **Avec Docker** (exemple) :
   ```dockerfile
   FROM nginx:alpine
   COPY dist/secure-print-client /usr/share/nginx/html
   EXPOSE 80
   ```

3. **Configuration CORS** : Assurez-vous que le backend accepte les requêtes depuis votre domaine.

## Dépannage

### Le service n'est pas accessible

**Problème** : Message "Service non démarré"

**Solutions** :
1. Vérifier que le backend est démarré : `python src/main.py`
2. Vérifier que le backend écoute sur `127.0.0.1:8765`
3. Vérifier les logs du backend

### Erreur CORS

**Problème** : Erreurs CORS dans la console

**Solution** : Le backend autorise déjà `localhost`. Si vous changez l'URL du frontend, ajoutez-la dans la configuration CORS du backend.

### Token invalide

**Problème** : Erreur 401 lors de l'impression

**Solutions** :
1. Se déconnecter et se reconnecter
2. Vérifier que le service backend n'a pas été redémarré
3. Vider le localStorage du navigateur

### Fichier PDF non accepté

**Problème** : Erreur "PDF invalide"

**Solutions** :
1. Vérifier que le fichier a bien l'extension `.pdf`
2. Vérifier que le fichier n'est pas corrompu
3. Vérifier la taille (< 50 MB)

### npm install échoue

**Problème** : Erreurs lors de `npm install`

**Solutions** :
1. Supprimer `node_modules/` et `package-lock.json`
2. Relancer `npm install`
3. Vérifier la version de Node.js : `node --version` (doit être >= 18)

## Tests

Pour tester manuellement l'application :

### Test 1 : Connexion

1. Cliquer sur "Se Connecter"
2. Vérifier que le token s'affiche (masqué)
3. Vérifier que le nom de l'imprimante s'affiche

### Test 2 : Upload PDF

1. Se connecter
2. Glisser-déposer un fichier PDF
3. Vérifier que le nom et la taille s'affichent
4. Cliquer sur "Imprimer"
5. Vérifier le message de succès

### Test 3 : Health Check

1. Vérifier que le statut est "Service en ligne"
2. Vérifier que la version s'affiche
3. Arrêter le backend
4. Vérifier que le statut devient "Service hors ligne"

### Test 4 : Erreurs

1. Tenter d'imprimer sans être connecté → bouton désactivé
2. Uploader un fichier non-PDF → message d'erreur
3. Uploader un fichier > 50 MB → message d'erreur

## Technologies Utilisées

- **Angular 17.3.0** - Framework frontend
- **TypeScript 5.4.2** - Langage de programmation
- **RxJS 7.8.0** - Programmation réactive
- **HttpClient** - Communication HTTP
- **CSS3** - Styles et animations

## Support

Pour toute question ou problème :

1. Vérifier la [documentation du backend](../docs/)
2. Consulter les logs du navigateur (F12 → Console)
3. Consulter les logs du backend

## Licence

Ce projet fait partie du Secure Print Service.
