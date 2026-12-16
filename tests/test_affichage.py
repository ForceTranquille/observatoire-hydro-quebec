import pandas as pd

import logging

from src.sortie.affichage import (
    GestionnaireConsole,
    afficher_ligne,
    afficher_resume,
    compteur,
    formater_mw,
    formater_nombre,
    longueur_barre,
)
from src.commun.modele import Centrale
from src.traitement.transformation import ajouter_colonnes_calendrier


def creer_df():
    dates = pd.to_datetime([
        "2026-12-10 03:00", "2026-12-10 07:00", "2026-12-10 13:00", "2026-12-10 18:00",
    ])
    return ajouter_colonnes_calendrier(pd.DataFrame({"date": dates, "demande_mw": [23000, 28000, 24000, 27000]}))


def test_mw_separe_les_milliers_par_une_espace():
    assert formater_mw(28247) == "28 247 MW"


def test_mw_arrondit_au_lieu_de_tronquer():
    assert formater_mw(28247.9) == "28 248 MW"


def test_longueur_barre_la_plus_courte_et_la_plus_longue():
    assert len(longueur_barre(100, 100, 200)) == 1
    assert len(longueur_barre(200, 100, 200)) == 30


def test_longueur_barre_quand_toutes_les_valeurs_sont_egales():
    assert len(longueur_barre(100, 100, 100)) == 30


def test_detecte_les_pointes_du_matin_et_du_soir(capsys):
    afficher_resume(creer_df())

    sortie = capsys.readouterr().out
    assert "Pointe du matin : 7 h" in sortie
    assert "Pointe du soir  : 18 h" in sortie


def test_signale_un_ecart_avec_le_nombre_attendu(capsys):
    afficher_resume(creer_df(), attendu=10)

    assert "écart" in capsys.readouterr().out


def test_dataframe_vide_ne_plante_pas(capsys):
    vide = pd.DataFrame({"date": pd.to_datetime([]), "demande_mw": []})

    afficher_resume(vide)

    assert "Aucune mesure" in capsys.readouterr().out


def test_formater_nombre_separe_les_milliers():
    assert formater_nombre(350361) == "350 361"


def test_afficher_ligne_aligne_le_statut_le_libelle_et_le_detail(capsys):
    afficher_ligne("OK", "Hydro-Québec (API)", "96 créneaux")

    ligne = capsys.readouterr().out.rstrip("\n")
    assert ligne.startswith("  OK   Hydro-Québec (API)")
    assert ligne.endswith("| 96 créneaux")


def test_le_gestionnaire_affiche_et_compte_les_avertissements_et_les_erreurs(capsys):
    compteur.clear()
    gestionnaire = GestionnaireConsole()
    journal = logging.getLogger("src.test_affichage")
    journal.addHandler(gestionnaire)
    try:
        journal.warning("Météo indisponible")
        journal.error("MongoDB injoignable")
        journal.warning("Déjà affiché par le pipeline", extra={"console": False})
    finally:
        journal.removeHandler(gestionnaire)

    sortie = capsys.readouterr().out
    assert "WARN test_affichage" in sortie and "Météo indisponible" in sortie
    assert "ERR  test_affichage" in sortie and "MongoDB injoignable" in sortie
    assert "Déjà affiché" not in sortie
    assert (compteur["WARN"], compteur["ERR"]) == (1, 1)


def test_le_resume_montre_les_grandes_centrales_et_leur_total(capsys):
    centrales = [Centrale(nom="Robert-Bourassa", puissance_mw=5616.0), Centrale(nom="Beauharnois", puissance_mw=1903.0)]

    afficher_resume(creer_df(), centrales=centrales, entete=False)

    sortie = capsys.readouterr().out
    assert "Robert-Bourassa" in sortie
    assert "Total, 2 centrales" in sortie
    assert "7 519 MW" in sortie
