import logging
import sys
import time

import pandas as pd

from src.affichage import afficher_detail, afficher_entete, afficher_resume, afficher_section, titre
from src.collecte.api_demande import telecharger_demande
from src.collecte.api_meteo import telecharger_meteo
from src.collecte.erreurs import ErreurCollecte
from src.collecte.scraping_centrales import extraire_centrales, telecharger_page
from src.config import DOSSIER_LOGS, DOSSIER_PROCESSED, DOSSIER_RAW, KAFKA_SERVEURS
from src.flux.producteur import diffuser_demande
from src.fusion import ajouter_taux_utilisation, demande_par_heure, fusionner
from src.graphiques import generer_graphiques
from src.journal import configurer_journal
from src.modele import Centrale, capacite_totale
from src.persistance import enregistrer_dans_les_bases
from src.qualite import controler_qualite
from src.stockage import dernier_fichier, lire_json, sauvegarder_csv, sauvegarder_json
from src.transformation import ajouter_colonnes_calendrier, extraire_mesures, meteo_vers_dataframe, vers_dataframe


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
    return pd.concat(vers_dataframe(extraire_mesures(lire_json(fichier))) for fichier in fichiers)


def extraire():
    """Extraction : collecte les trois sources et sauvegarde le brut. Retourne demande, météo et centrales."""
    demande_brute = collecter("Demande", telecharger_demande, "demande")
    meteo_brute = collecter("Météo", telecharger_meteo, "meteo")
    brutes = collecter("Centrales", telecharger_centrales, "centrales")
    return demande_brute, meteo_brute, [Centrale.depuis_dict(brute) for brute in brutes]


def transformer(meteo_brute, centrales):
    """Transformation : qualité, consolidation et enrichissement. Retourne le tableau final et le chemin du CSV."""
    demande = controler_qualite(charger_historique_demande())
    meteo = meteo_vers_dataframe(meteo_brute)
    capacite = capacite_totale(centrales)

    horaire = ajouter_taux_utilisation(fusionner(demande_par_heure(demande), meteo), capacite)
    final = ajouter_colonnes_calendrier(horaire)
    return final, sauvegarder_csv(final, DOSSIER_PROCESSED, "observatoire")


ETAPES = 6  # collecte, flux, qualité et consolidation, fichier, bases, graphiques


def compter_trous_horaires(final):
    """Compte les interruptions de plus d'une heure dans le tableau horaire."""
    return int((final["date"].sort_values().diff() > pd.Timedelta(hours=1)).sum())


def accorder(nombre, singulier, pluriel):
    """Accorde un nom selon le nombre : 0 ou 1 au singulier, à partir de 2 au pluriel."""
    return singulier if nombre < 2 else pluriel


def nom_dernier_brut(prefixe, dossier=DOSSIER_RAW):
    """Nom du fichier brut le plus récent d'une source, pour l'affichage."""
    chemin = dernier_fichier(dossier, prefixe)
    return chemin.name if chemin else "aucun fichier"


def executer():
    """Enchaîne toutes les étapes, les affiche une à une et retourne le tableau final et le chemin du CSV."""
    log.info("===== Début du pipeline =====")

    # 1. Collecte des trois sources, avec sauvegarde du brut
    afficher_section(1, ETAPES, "Collecte des sources")
    demande_brute, meteo_brute, centrales = extraire()
    afficher_detail("Demande", f"{len(demande_brute['details'])} créneaux de 15 min · {nom_dernier_brut('demande')}")
    afficher_detail("Météo", f"{len(meteo_brute['hourly']['time'])} heures · {nom_dernier_brut('meteo')}")
    afficher_detail("Centrales", f"{len(centrales)} centrales · {nom_dernier_brut('centrales')}")

    # 2. Collecte en flux : chaque mesure de demande est aussi publiée dans Kafka
    afficher_section(2, ETAPES, "Collecte en flux (Kafka)")
    mesures = vers_dataframe(extraire_mesures(demande_brute))
    publiees = diffuser_demande(mesures)
    if KAFKA_SERVEURS:
        afficher_detail("Publiées", f"{publiees} mesures sur {len(mesures)}, sujet hydro-quebec.demande")
    else:
        afficher_detail("Sautée", "KAFKA_SERVEURS n'est pas défini")

    # 3. Qualité, consolidation et sauvegarde du CSV
    afficher_section(3, ETAPES, "Qualité et consolidation")
    final, chemin = transformer(meteo_brute, centrales)
    nb_bruts = len(list(DOSSIER_RAW.glob("demande_*.json")))
    mot = accorder(nb_bruts, "fichier brut", "fichiers bruts")
    afficher_detail("Historique", f"{nb_bruts} {mot} de demande combinés")
    debut, fin = final["date"].min(), final["date"].max()
    afficher_detail("Tableau", f"{len(final)} heures, du {debut:%d/%m %H:%M} au {fin:%d/%m %H:%M}")
    signalees, trous = int(final["anomalie"].sum()), compter_trous_horaires(final)
    afficher_detail("Contrôle", f"{signalees} {accorder(signalees, 'heure signalée', 'heures signalées')} · "
                                f"{trous} {accorder(trous, 'trou', 'trous')} de collecte")

    afficher_section(4, ETAPES, "Fichier consolidé")
    afficher_detail("CSV", f"data/processed/{chemin.name} ({len(final)} lignes)")

    # 4. Persistance dans une base SQL (PostgreSQL) et une base NoSQL (MongoDB)
    afficher_section(5, ETAPES, "Bases de données")
    etat = enregistrer_dans_les_bases(final, centrales)
    for base, valeur in etat.items():
        texte = f"{len(final)} heures et {len(centrales)} centrales enregistrées" if valeur == "ok" else valeur
        afficher_detail(base, texte)

    log.info("===== Pipeline terminé : %d heures dans %s =====", len(final), chemin.name)
    return final, chemin


def main():
    """Point d'entrée : retourne 0 si tout s'est bien passé, 1 sinon.

    La console montre chaque étape avec ses détails et ses avertissements, puis le résumé ;
    le journal complet, ligne par ligne, va dans logs/pipeline.log.
    """
    debut = time.perf_counter()
    configurer_journal(console=logging.WARNING)
    afficher_entete()
    titre("Exécution")

    try:
        final, chemin = executer()
    except ErreurCollecte as erreur:
        log.critical("Pipeline arrêté : %s", erreur)
        return 1

    # Les graphiques sont un bonus : s'ils échouent, le CSV est déjà sauvegardé et la collecte reste réussie
    afficher_section(6, ETAPES, "Graphiques")
    try:
        images = generer_graphiques(final)
        afficher_detail("Images", ", ".join(image.stem for image in images))
        afficher_detail("Formats", "PNG fixe et GIF animé, dans docs/captures")
    except Exception:
        log.exception("Graphiques non générés")

    print()
    afficher_detail("Durée", f"{time.perf_counter() - debut:.0f} s")
    afficher_detail("Journal", f"{DOSSIER_LOGS.name}/pipeline.log")
    afficher_resume(final, chemin.name, entete=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
