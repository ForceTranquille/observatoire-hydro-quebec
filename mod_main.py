"""Point d'entrée du projet : python mod_main.py

Lance le pipeline complet : collecte des trois sources, contrôle de qualité,
consolidation, chargement en CSV et graphiques.
"""

import sys

from src.pipeline import main


if __name__ == "__main__":
    sys.exit(main())
