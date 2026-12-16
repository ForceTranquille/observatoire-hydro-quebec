import json
import logging
from datetime import datetime
from pathlib import Path


log = logging.getLogger(__name__)


def formater_date_fichier(moment=None):
    """Retourne la date et l'heure au format AAAAMMJJ_HHMM, pratique dans un nom de fichier."""
    moment = moment or datetime.now()
    return moment.strftime("%Y%m%d_%H%M")


def sauvegarder_json(donnees, dossier, prefixe, moment=None):
    """Écrit les données dans un fichier JSON daté et retourne son chemin."""
    dossier = Path(dossier)
    dossier.mkdir(parents=True, exist_ok=True)

    chemin = dossier / f"{prefixe}_{formater_date_fichier(moment)}.json"

    with open(chemin, "w", encoding="utf-8") as fichier:
        json.dump(donnees, fichier, ensure_ascii=False, indent=2)

    log.info("Fichier enregistré : %s", chemin.name)
    return chemin


def lire_json(chemin):
    """Relit un fichier JSON sauvegardé et retourne son contenu."""
    log.info("Lecture du fichier : %s", Path(chemin).name)
    with open(chemin, encoding="utf-8") as fichier:
        return json.load(fichier)


def sauvegarder_csv(df, dossier, prefixe, moment=None):
    """Écrit un DataFrame dans un fichier CSV daté et retourne son chemin."""
    dossier = Path(dossier)
    dossier.mkdir(parents=True, exist_ok=True)

    chemin = dossier / f"{prefixe}_{formater_date_fichier(moment)}.csv"
    df.to_csv(chemin, index=False, encoding="utf-8-sig")

    log.info("Fichier enregistré : %s (%d lignes)", chemin.name, len(df))
    return chemin


def dernier_fichier(dossier, prefixe, extension="json"):
    """Retourne le fichier le plus récent du préfixe donné, ou None s'il n'y en a aucun."""
    fichiers = sorted(Path(dossier).glob(f"{prefixe}_*.{extension}"))
    return fichiers[-1] if fichiers else None


if __name__ == "__main__":
    from src.collecte.api_demande import telecharger_demande
    from src.commun.config import DOSSIER_RAW
    from src.commun.journal import configurer_journal

    configurer_journal()
    donnees = telecharger_demande()
    sauvegarder_json(donnees, DOSSIER_RAW, "demande")