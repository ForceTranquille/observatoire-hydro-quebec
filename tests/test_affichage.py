import pandas as pd

from src.affichage import afficher_resume, formater_mw, longueur_barre
from src.transformation import ajouter_colonnes_calendrier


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
    assert len(longueur_barre(200, 100, 200)) == 40


def test_longueur_barre_quand_toutes_les_valeurs_sont_egales():
    assert len(longueur_barre(100, 100, 100)) == 40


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