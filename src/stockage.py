import json
from datetime import datetime
from pathlib import Path


def horodatage(moment=None):
    """Retourne la date et l'heure au format AAAAMMJJ_HHMM, pratique dans un nom de fichier."""
    moment = moment or datetime.now()
    return moment.strftime("%Y%m%d_%H%M")


def sauvegarder_json(donnees, dossier, prefixe, moment=None):
    """Écrit les données dans un fichier JSON horodaté et retourne son chemin."""
    dossier = Path(dossier)
    dossier.mkdir(parents=True, exist_ok=True)

    chemin = dossier / f"{prefixe}_{horodatage(moment)}.json"

    with open(chemin, "w", encoding="utf-8") as fichier:
        json.dump(donnees, fichier, ensure_ascii=False, indent=2)

    return chemin


def lire_json(chemin):
    """Relit un fichier JSON sauvegardé et retourne son contenu."""
    with open(chemin, encoding="utf-8") as fichier:
        return json.load(fichier)


if __name__ == "__main__":
    from src.collecte.api_demande import telecharger_demande
    from src.config import DOSSIER_RAW

    donnees = telecharger_demande()
    chemin = sauvegarder_json(donnees, DOSSIER_RAW, "demande")
    print("Fichier brut enregistré :", chemin)