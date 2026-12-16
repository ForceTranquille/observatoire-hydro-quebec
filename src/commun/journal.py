import logging

from src.commun.config import DOSSIER_LOGS


FORMAT = "%(asctime)s | %(levelname)-7s | %(name)-24s | %(message)s"
FORMAT_DATE = "%Y-%m-%d %H:%M:%S"
FORMAT_CONSOLE_COURT = "        ! %(message)s"  # console du pipeline : avertissements et erreurs seulement

# Bibliothèques trop bavardes au niveau INFO : on ne garde que leurs avertissements et erreurs
BIBLIOTHEQUES_DISCRETES = ("kafka",)


def configurer_journal(niveau=logging.INFO, dossier=DOSSIER_LOGS, nom_fichier="pipeline.log", console=logging.INFO,
                       sortie=None):
    """Envoie les logs dans un fichier et dans la console. À appeler une seule fois.

    Le fichier reçoit tout à partir de `niveau`. La console peut être plus discrète : avec
    console=logging.WARNING, elle n'affiche que les avertissements et les erreurs, en une ligne courte.
    `sortie` remplace le gestionnaire de la console : le pipeline y branche son affichage rich.
    """
    dossier.mkdir(parents=True, exist_ok=True)
    formateur = logging.Formatter(FORMAT, FORMAT_DATE)

    fichier = logging.FileHandler(dossier / nom_fichier, encoding="utf-8")
    fichier.setFormatter(formateur)

    if sortie is None:
        sortie = logging.StreamHandler()
        sortie.setLevel(console)
        sortie.setFormatter(formateur if console <= logging.INFO else logging.Formatter(FORMAT_CONSOLE_COURT))

    racine = logging.getLogger()
    for ancien in list(racine.handlers):
        racine.removeHandler(ancien)
        ancien.close()

    racine.setLevel(niveau)
    racine.addHandler(fichier)
    racine.addHandler(sortie)

    for bibliotheque in BIBLIOTHEQUES_DISCRETES:
        logging.getLogger(bibliotheque).setLevel(logging.WARNING)
