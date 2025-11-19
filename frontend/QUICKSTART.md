# Quick Start Guide - Frontend

## Installation rapide

```bash
# 1. Installer les dépendances
cd frontend
npm install

# 2. Démarrer l'application
npm start
```

L'application sera disponible sur **http://localhost:4200**

## Prérequis

Avant de démarrer le frontend, assurez-vous que :

1. **Node.js est installé** (version 18+)
   ```bash
   node --version
   ```

2. **Le backend est démarré** sur `http://127.0.0.1:8765`
   ```bash
   # Depuis la racine du projet
   python src/main.py
   ```

## Premier test

1. Ouvrir http://localhost:4200
2. Vérifier que "Statut du Service" affiche "Service en ligne"
3. Cliquer sur "Se Connecter"
4. Glisser-déposer un fichier PDF
5. Cliquer sur "Imprimer"

## Commandes utiles

```bash
# Démarrer en mode dev
npm start

# Build production
npm run build:prod

# Lister les packages installés
npm list --depth=0
```

## Problèmes courants

### Service non démarré
- Vérifier que le backend est lancé : `python src/main.py`

### npm install échoue
- Supprimer `node_modules/` et relancer `npm install`

### Port 4200 déjà utilisé
- Lancer sur un autre port : `ng serve --port 4300`

## Documentation complète

Voir [README.md](./README.md) pour la documentation détaillée.
