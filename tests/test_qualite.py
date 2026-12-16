import logging

import pandas as pd
import pytest

from src.traitement.qualite import (
    controler_qualite,
    formater_duree,
    retirer_doublons,
    signaler_trous,
    signaler_variations_brusques,
)


# Les vraies valeurs du 11 décembre 2026, autour de la chute de 10 h 45
def creer_df():
    return pd.DataFrame({
        "date": pd.to_datetime([
            "2026-12-11 10:15", "2026-12-11 10:30", "2026-12-11 10:45", "2026-12-11 11:00",
        ]),
        "demande_mw": [26410, 26243, 21696, 21719],
    })


# La fin de la collecte du 11/12, puis la reprise le 13/12 : un trou d'un jour et demi
def creer_df_avec_trou():
    return pd.DataFrame({
        "date": pd.to_datetime(["2026-12-11 11:15", "2026-12-11 11:30", "2026-12-13 00:00"]),
        "demande_mw": [19918, 19715, 24500],
    })


# --- retirer_doublons ---

def test_retire_les_doublons_en_gardant_la_derniere_valeur():
    df = pd.DataFrame({
        "date": pd.to_datetime(["2026-12-11 10:00", "2026-12-11 10:00", "2026-12-11 10:15"]),
        "demande_mw": [26700, 26719, 26410],
    })

    resultat = retirer_doublons(df)

    assert len(resultat) == 2
    assert resultat.loc[0, "demande_mw"] == 26719


# --- signaler_variations_brusques ---

def test_signale_la_chute_de_10h45():
    resultat = signaler_variations_brusques(creer_df(), seuil_mw=2000)

    assert list(resultat["anomalie"]) == [False, False, True, False]


def test_calcule_la_variation_entre_deux_mesures():
    resultat = signaler_variations_brusques(creer_df(), seuil_mw=2000)

    assert resultat.loc[2, "variation_mw"] == -4547


def test_la_premiere_mesure_n_est_jamais_une_anomalie():
    resultat = signaler_variations_brusques(creer_df(), seuil_mw=0)

    assert not resultat.loc[0, "anomalie"]


def test_ne_supprime_aucune_ligne():
    resultat = signaler_variations_brusques(creer_df(), seuil_mw=2000)

    assert len(resultat) == 4


def test_journalise_un_avertissement_avec_le_signe(caplog):
    signaler_variations_brusques(creer_df(), seuil_mw=2000)

    assert "-4547 MW le 11/12 à 10:45" in caplog.text
    assert any(r.levelname == "WARNING" for r in caplog.records)


def test_pas_de_variation_calculee_par_dessus_un_trou():
    resultat = signaler_variations_brusques(creer_df_avec_trou(), seuil_mw=2000)

    assert pd.isna(resultat.loc[2, "variation_mw"])
    assert not resultat.loc[2, "anomalie"]


# --- signaler_trous ---

@pytest.mark.parametrize("duree, attendu", [
    (pd.Timedelta(minutes=45), "45 min"),
    (pd.Timedelta(hours=2), "2 h"),
    (pd.Timedelta(hours=36, minutes=30), "36 h 30 min"),
])
def test_formater_duree_ecrit_la_duree_en_heures_et_minutes(duree, attendu):
    assert formater_duree(duree) == attendu


def test_signale_le_trou_dans_le_journal(caplog):
    nombre = signaler_trous(creer_df_avec_trou())

    assert nombre == 1
    assert "du 11/12 à 11:30 au 13/12 à 00:00" in caplog.text


def test_aucun_trou_dans_une_serie_continue():
    assert signaler_trous(creer_df()) == 0


# --- controler_qualite ---

def test_trie_avant_de_calculer_les_variations():
    melange = creer_df().iloc[[2, 0, 3, 1]]

    resultat = controler_qualite(melange, seuil_mw=2000)

    assert resultat["date"].is_monotonic_increasing
    assert resultat["anomalie"].sum() == 1


def test_resume_dans_le_journal(caplog):
    caplog.set_level(logging.INFO)

    controler_qualite(creer_df(), seuil_mw=2000)

    assert "4 mesures, 1 anomalies signalées" in caplog.text