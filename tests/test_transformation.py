import logging

import pandas as pd

from src.transformation import enrichir, extraire_mesures, vers_dataframe


DONNEES = {
    "nbDateAvecData": 2,
    "details": [
        {"date": "2026-12-10T00:15:00", "valeurs": {"demandeTotal": 23727.0}},
        {"date": "2026-12-10T00:00:00", "valeurs": {"demandeTotal": 24015.0}},
        {"date": "2026-12-10T00:30:00", "valeurs": {}},
        {"date": "2026-12-10T00:45:00"},
    ],
}


# --- extraire_mesures ---

def test_ignore_les_creneaux_sans_valeur():
    mesures = extraire_mesures(DONNEES)

    assert len(mesures) == DONNEES["nbDateAvecData"]


def test_renomme_la_demande_en_demande_mw():
    mesures = extraire_mesures(DONNEES)

    assert mesures[0] == {"date": "2026-12-10T00:15:00", "demande_mw": 23727.0}


def test_journalise_les_creneaux_ecartes(caplog):
    caplog.set_level(logging.INFO)

    extraire_mesures(DONNEES)

    assert "2 mesures retenues, 2 créneaux sans valeur écartés" in caplog.text


# --- vers_dataframe ---

def test_colonnes_et_types():
    df = vers_dataframe(extraire_mesures(DONNEES))

    assert list(df.columns) == ["date", "demande_mw"]
    assert pd.api.types.is_datetime64_any_dtype(df["date"])
    assert df["demande_mw"].dtype == "int64"


def test_lignes_triees_par_date():
    df = vers_dataframe(extraire_mesures(DONNEES))

    assert df["date"].is_monotonic_increasing
    assert df.loc[0, "demande_mw"] == 24015


def test_liste_vide_donne_un_dataframe_vide():
    df = vers_dataframe([])

    assert df.empty
    assert list(df.columns) == ["date", "demande_mw"]


# --- enrichir ---

def test_ajoute_heure_jour_et_type_de_jour():
    df = pd.DataFrame({
        "date": pd.to_datetime(["2026-12-10 07:15:00", "2026-12-12 18:00:00"]),
        "demande_mw": [28300, 27638],
    })

    resultat = enrichir(df)

    assert list(resultat["heure"]) == [7, 18]
    assert list(resultat["jour_semaine"]) == ["jeudi", "samedi"]
    assert list(resultat["type_jour"]) == ["semaine", "fin de semaine"]


def test_ne_modifie_pas_le_dataframe_original():
    df = vers_dataframe(extraire_mesures(DONNEES))

    enrichir(df)

    assert list(df.columns) == ["date", "demande_mw"]