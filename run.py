#!/usr/bin/env python
"""
Script de lancement simple pour Secure Print Service.

Ce script permet de lancer l'application depuis la racine du projet
sans avoir à se soucier du PYTHONPATH.

Usage:
    python run.py
"""

import sys
import os

# Ajouter le répertoire racine au PYTHONPATH
project_root = os.path.dirname(os.path.abspath(__file__))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# Lancer l'application
if __name__ == "__main__":
    from src.main import main
    main()

