import logging
import sys
import time

import pandas as pd

from src.sortie.affichage import (
    GestionnaireConsole,
    afficher_bilan,
    afficher_entete,
    afficher_ligne,
    afficher_resume,
    afficher_section,
    compteur,
    console,
    formater_mw,
    formater_nombre,
)
from src.collecte.api_demande import telecharger_demande
from src.collecte.api_meteo import telecharger_meteo
from src.collecte.erreurs import ErreurCollecte
from src.collecte.scraping_centrales import extraire_centrales, telecharger_page
from src.commun.config import DOSSIER_LOGS, DOSSIER_PROCESSED, DOSSIER_RAW, KAFKA_SERVEURS
from src.commun.journal import configurer_journal
from src.commun.modele import Centrale, capacite_totale
from src.flux.producteur import diffuser_demande
from src.sortie.graphiques import generer_graphiques
from src.stockage.bases import enregistrer_dans_les_bases
from src.stockage.fichiers import dernier_fichier, lire_json, sauvegarder_csv, sauvegarder_json
from src.traitement.fusion import ajouter_taux_utilisation, demande_par_heure, fusionner
from src.traitement.qualite import controler_qualite
from src.traitement.transformation import ajouter_colonnes_calendrier, extraire_mesures, meteo_vers_dataframe, vers_dataframe


log = logging.getLogger(__name__)


def collecter(nom, telecharger, prefixe, dossier=DOSSIER_RAW, provenances=None):
    """Télécharge une source et sauvegarde le brut. En cas de panne, se rabat sur le dernier fichier brut.

    Si `provenances` est un dictionnaire, on y note pour la source « en direct » ou le nom du fichier de secours.
    """
    try:
        donnees = telecharger()
        sauvegarder_json(donnees, dossier, prefixe)
        if provenances is not None:
            provenances[nom] = "en direct"
        return donnees
    except ErreurCollecte:
        secours = dernier_fichier(dossier, prefixe)
        if secours is None:
            raise
        log.warning("%s indisponible : utilisation du dernier fichier brut %s", nom, secours.name,
                    extra={"console": False})
        if provenances is not None:
            provenances[nom] = f"secours : {secours.name}"
        return lire_json(secours)


def telecharger_centrales():
    """Scrape les centrales et les sérialise en dictionnaires, le format de la zone brute JSON."""
    return [centrale.vers_dict() for centrale in extraire_centrales(telecharger_page())]


def charger_historique_demande(dossier=DOSSIER_RAW):
    """Combine tous les fichiers bruts de demande en un seul DataFrame."""
    fichiers = sorted(dossier.glob("demande_*.json"))
    return pd.concat(vers_dataframe(extraire_mesures(lire_json(fichier))) for fichier in fichiers)


def extraire(provenances=None):
    """Extraction : collecte les trois sources et sauvegarde le brut. Retourne demande, météo et centrales."""
    demande_brute = collecter("Demande", telecharger_demande, "demande", provenances=provenances)
    meteo_brute = collecter("Météo", telecharger_meteo, "meteo", provenances=provenances)
    brutes = collecter("Centrales", telecharger_centrales, "centrales", provenances=provenances)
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

RAISONS_BASE_SAUTEE = {
    "PostgreSQL": "POSTGRES_PASSWORD n'est pas défini dans .env",
    "MongoDB": "MONGODB_URI n'est pas défini dans .env",
}


def compter_trous_horaires(final):
    """Compte les interruptions de plus d'une heure dans le tableau horaire."""
    return int((final["date"].sort_values().diff() > pd.Timedelta(hours=1)).sum())


def accorder(nombre, singulier, pluriel):
    """Accorde un nom selon le nombre : 0 ou 1 au singulier, à partir de 2 au pluriel."""
    return singulier if nombre < 2 else pluriel


def executer(bilan=None):
    """Enchaîne et affiche toutes les étapes. Retourne le tableau final, le chemin du CSV et les centrales.

    Si `bilan` est un dictionnaire, on y range les compteurs de la ligne de fin (sources, Kafka, bases).
    """
    bilan = {} if bilan is None else bilan
    log.info("===== Début du pipeline =====")

    # 1. Collecte des trois sources, avec sauvegarde du brut
    afficher_section(1, ETAPES, "Collecte des sources (API et scraping)")
    provenances = {}
    demande_brute, meteo_brute, centrales = extraire(provenances)
    capacite = sum(centrale.puissance_mw for centrale in centrales)
    lignes = {
        "Demande": ("Hydro-Québec (API)", f"{len(demande_brute['details'])} créneaux de 15 min"),
        "Météo": ("Open-Meteo, Montréal (API)", f"{len(meteo_brute['hourly']['time'])} heures de température"),
        "Centrales": ("Wikipédia (scraping)", f"{len(centrales)} centrales | {formater_mw(capacite)}"),
    }
    for nom, (libelle, texte) in lignes.items():
        provenance = provenances.get(nom, "en direct")
        afficher_ligne("OK" if provenance == "en direct" else "WARN", libelle, f"{texte} | {provenance}")
    bilan["sources"] = sum(provenance == "en direct" for provenance in provenances.values())

    # 2. Collecte en flux : chaque mesure de demande est aussi publiée dans Kafka
    afficher_section(2, ETAPES, "Kafka : producteur vers le sujet hydro-quebec.demande")
    mesures = vers_dataframe(extraire_mesures(demande_brute))
    publiees = diffuser_demande(mesures)
    bilan["kafka"] = publiees
    if not KAFKA_SERVEURS:
        afficher_ligne("WARN", "Producteur", "sauté : KAFKA_SERVEURS n'est pas défini")
    elif publiees:
        afficher_ligne("OK", "Producteur", f"{formater_nombre(publiees)} mesures publiées sur {len(mesures)}")

    # 3. Qualité et consolidation
    afficher_section(3, ETAPES, "Contrôle de qualité et consolidation")
    final, chemin = transformer(meteo_brute, centrales)
    nb_bruts = len(list(DOSSIER_RAW.glob("demande_*.json")))
    fichiers = accorder(nb_bruts, "fichier brut", "fichiers bruts")
    afficher_ligne("OK", "Historique", f"{nb_bruts} {fichiers} de demande combinés")
    debut, fin = final["date"].min(), final["date"].max()
    afficher_ligne("OK", "Tableau horaire", f"{len(final)} heures | du {debut:%d/%m %H:%M} au {fin:%d/%m %H:%M}")
    signalees, trous = int(final["anomalie"].sum()), compter_trous_horaires(final)
    afficher_ligne("WARN" if signalees or trous else "OK", "Contrôle de qualité",
                   f"{signalees} {accorder(signalees, 'heure signalée', 'heures signalées')} | "
                   f"{trous} {accorder(trous, 'trou', 'trous')} de collecte | aucune mesure supprimée")

    # 4. Le fichier consolidé
    afficher_section(4, ETAPES, "Fichier consolidé")
    afficher_ligne("OK", "CSV", f"data/processed/{chemin.name} | {len(final)} lignes")

    # 5. Persistance dans une base SQL (PostgreSQL) et une base NoSQL (MongoDB)
    afficher_section(5, ETAPES, "Bases de données : PostgreSQL (SQL) et MongoDB (NoSQL)")
    with console.status("Enregistrement dans les bases..."):
        etat = enregistrer_dans_les_bases(final, centrales)
    for base, valeur in etat.items():
        if valeur == "ok":
            afficher_ligne("OK", base, f"{len(final)} heures et {len(centrales)} centrales enregistrées")
        elif valeur == "sautée":
            afficher_ligne("WARN", base, f"sautée : {RAISONS_BASE_SAUTEE[base]}")
        else:
            afficher_ligne("ERR", base, "enregistrement impossible, voir le journal")
    bilan["bases"] = sum(valeur == "ok" for valeur in etat.values())

    log.info("===== Pipeline terminé : %d heures dans %s =====", len(final), chemin.name)
    return final, chemin, centrales


def main():
    """Point d'entrée : retourne 0 si tout s'est bien passé, 1 sinon.

    La console montre chaque étape avec ses lignes OK, WARN ou ERR, le bilan, puis les tableaux de résultats ;
    le journal complet, ligne par ligne, va dans logs/pipeline.log.
    """
    debut = time.perf_counter()
    configurer_journal(sortie=GestionnaireConsole())
    afficher_entete()

    bilan = {}
    try:
        final, chemin, centrales = executer(bilan)
    except ErreurCollecte as erreur:
        log.critical("Pipeline arrêté : %s", erreur)
        return 1

    # Les graphiques sont un bonus : s'ils échouent, le CSV est déjà sauvegardé et la collecte reste réussie
    afficher_section(6, ETAPES, "Graphiques (PNG fixe et GIF animé)")
    try:
        for image in generer_graphiques(final):
            afficher_ligne("OK", image.stem, f"docs/captures/{image.name} et .gif")
    except Exception:
        log.exception("Graphiques non générés")

    afficher_bilan(time.perf_counter() - debut, [
        f"Sources en direct : {bilan.get('sources', 0)} sur 3",
        f"Kafka : {bilan['kafka']} mesures" if bilan.get("kafka") else "Kafka : sauté",
        f"Bases : {bilan.get('bases', 0)} sur 2",
        f"Avertissements : {compteur['WARN']}",
        f"Erreurs : {compteur['ERR']}",
    ])
    console.print(f"Journal complet : {DOSSIER_LOGS.name}/pipeline.log")
    afficher_resume(final, chemin.name, centrales=centrales, entete=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
