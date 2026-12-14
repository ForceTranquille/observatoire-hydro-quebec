import logging

from src.config import DOSSIER_LOGS


FORMAT = "%(asctime)s | %(levelname)-7s | %(name)-24s | %(message)s"
FORMAT_DATE = "%Y-%m-%d %H:%M:%S"

# Bibliothèques trop bavardes au niveau INFO : on ne garde que leurs avertissements et erreurs
BIBLIOTHEQUES_DISCRETES = ("kafka",)


def configurer_journal(niveau=logging.INFO, dossier=DOSSIER_LOGS, nom_fichier="pipeline.log"):
    """Envoie les logs à la fois dans la console et dans un fichier. À appeler une seule fois."""
    dossier.mkdir(parents=True, exist_ok=True)
    formateur = logging.Formatter(FORMAT, FORMAT_DATE)

    fichier = logging.FileHandler(dossier / nom_fichier, encoding="utf-8")
    fichier.setFormatter(formateur)

    console = logging.StreamHandler()
    console.setFormatter(formateur)

    racine = logging.getLogger()
    for ancien in list(racine.handlers):
        racine.removeHandler(ancien)
        ancien.close()

    racine.setLevel(niveau)
    racine.addHandler(fichier)
    racine.addHandler(console)

    for bibliotheque in BIBLIOTHEQUES_DISCRETES:
        logging.getLogger(bibliotheque).setLevel(logging.WARNING)
