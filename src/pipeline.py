import logging
import sys

import pandas as pd

from src.affichage import afficher_resume
from src.collecte.api_demande import telecharger_demande
from src.collecte.api_meteo import telecharger_meteo
from src.collecte.erreurs import ErreurCollecte
from src.collecte.scraping_centrales import extraire_centrales, telecharger_page
from src.config import DOSSIER_PROCESSED, DOSSIER_RAW
from src.flux.producteur import diffuser_demande
from src.fusion import ajouter_taux_utilisation, demande_par_heure, fusionner
from src.graphiques import generer_graphiques
from src.journal import configurer_journal
from src.modele import Centrale, capacite_totale
from src.persistance import persister
from src.qualite import controler_qualite
from src.stockage import dernier_fichier, lire_json, sauvegarder_csv, sauvegarder_json
from src.transformation import enrichir, extraire_mesures, meteo_vers_dataframe, vers_dataframe


log = logging.getLogger(__name__)


def collecter(nom, telecharger, prefixe, dossier=DOSSIER_RAW):
    """Télécharge une source et sauvegarde le brut. En cas de panne, se rabat sur le dernier fichier brut."""
    try:
        donnees = telecharger()
        sauvegarder_json(donnees, dossier, prefixe)
        return donnees
    except ErreurCollecte:
        secours = dernier_fichier(dossier, prefixe)
        if secours is None:
            raise
        log.warning("%s indisponible : utilisation du dernier fichier brut %s", nom, secours.name)
        return lire_json(secours)


def telecharger_centrales():
    """Scrape les centrales et les sérialise en dictionnaires, le format de la zone brute JSON."""
    return [centrale.vers_dict() for centrale in extraire_centrales(telecharger_page())]


def charger_historique_demande(dossier=DOSSIER_RAW):
    """Combine tous les fichiers bruts de demande en un seul DataFrame."""
    fichiers = sorted(dossier.glob("demande_*.json"))
    return pd.concat(vers_dataframe(extraire_mesures(lire_json(f))) for f in fichiers)


def executer():
    """Enchaîne toutes les étapes et retourne le tableau final et le chemin du CSV."""
    log.info("===== Début du pipeline =====")

    # 1. Collecte des trois sources, avec sauvegarde du brut
    demande_brute = collecter("Demande", telecharger_demande, "demande")
    meteo_brute = collecter("Météo", telecharger_meteo, "meteo")
    brutes = collecter("Centrales", telecharger_centrales, "centrales")
    centrales = [Centrale.depuis_dict(d) for d in brutes]

    # 2. Collecte en flux : chaque mesure de demande est aussi publiée dans Kafka
    diffuser_demande(vers_dataframe(extraire_mesures(demande_brute)))

    # 3. Qualité et transformation
    demande = controler_qualite(charger_historique_demande())
    meteo = meteo_vers_dataframe(meteo_brute)
    capacite = capacite_totale(centrales)

    # 4. Fusion, enrichissement et sauvegarde
    final = enrichir(ajouter_taux_utilisation(fusionner(demande_par_heure(demande), meteo), capacite))
    chemin = sauvegarder_csv(final, DOSSIER_PROCESSED, "observatoire")

    # 5. Persistance dans une base SQL (PostgreSQL) et une base NoSQL (MongoDB)
    persister(final, centrales)

    log.info("===== Pipeline terminé : %d heures dans %s =====", len(final), chemin.name)
    return final, chemin


def main():
    """Point d'entrée : retourne 0 si tout s'est bien passé, 1 sinon."""
    configurer_journal()

    try:
        final, chemin = executer()
    except ErreurCollecte as erreur:
        log.critical("Pipeline arrêté : %s", erreur)
        return 1

    # Les graphiques sont un bonus : s'ils échouent, le CSV est déjà sauvegardé et la collecte reste réussie
    try:
        generer_graphiques(final)
    except Exception:
        log.exception("Graphiques non générés")

    afficher_resume(final, chemin.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())