import logging

import pandas as pd

from src.traitement.fusion import ajouter_taux_utilisation, demande_par_heure, fusionner


# Les vraies valeurs du 11 décembre 2026 : une heure complète, puis une heure incomplète
def creer_demande():
    return pd.DataFrame({
        "date": pd.to_datetime([
            "2026-12-11 10:00", "2026-12-11 10:15", "2026-12-11 10:30", "2026-12-11 10:45",
            "2026-12-11 11:00", "2026-12-11 11:15",
        ]),
        "demande_mw": [26719, 26410, 26243, 21696, 21719, 19918],
        "anomalie": [False, False, False, True, False, False],
    })


def creer_meteo():
    return pd.DataFrame({
        "date": pd.to_datetime(["2026-12-11 09:00", "2026-12-11 10:00"]),
        "temperature_c": [-1.5, -0.6],
    })


# --- demande_par_heure ---

def test_moyenne_des_quatre_mesures_de_l_heure():
    resultat = demande_par_heure(creer_demande())

    assert resultat.loc[0, "date"] == pd.Timestamp("2026-12-11 10:00")
    assert resultat.loc[0, "demande_mw"] == 25267


def test_compte_les_mesures_de_chaque_heure():
    resultat = demande_par_heure(creer_demande())

    assert list(resultat["nb_mesures"]) == [4, 2]


def test_une_anomalie_marque_toute_l_heure():
    resultat = demande_par_heure(creer_demande())

    assert list(resultat["anomalie"]) == [True, False]


# --- fusionner ---

def test_garde_seulement_les_heures_communes():
    resultat = fusionner(demande_par_heure(creer_demande()), creer_meteo())

    assert len(resultat) == 1
    assert resultat.loc[0, "temperature_c"] == -0.6


def test_journalise_le_resultat_de_la_fusion(caplog):
    caplog.set_level(logging.INFO)

    fusionner(demande_par_heure(creer_demande()), creer_meteo())

    assert "2 heures de demande, 2 heures de météo, 1 heures en commun" in caplog.text


# --- ajouter_taux_utilisation ---

def test_calcule_le_taux_d_utilisation_en_pourcentage():
    df = pd.DataFrame({"demande_mw": [28000]})

    resultat = ajouter_taux_utilisation(df, capacite_mw=35000)

    assert resultat.loc[0, "taux_utilisation_pct"] == 80.0