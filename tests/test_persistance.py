import sqlite3

import mongomock
import pandas as pd
import pytest

from src import persistance
from src.modele import Centrale
from src.persistance import (
    connecter_mongodb,
    enregistrer_nosql,
    enregistrer_sql,
    lire_sql,
    persister,
    vers_enregistrements,
)


CENTRALES = [
    Centrale(nom="Beauharnois", puissance_mw=1903.0, type="Fil de l'eau", region="Montérégie"),
    Centrale(nom="Shawinigan-2", puissance_mw=200.0),
]


def tableau(demande=(23729, 23488), temperature=(-1.0, None)):
    """Deux heures du tableau final, avec les vraies valeurs du 10 décembre 2026."""
    return pd.DataFrame({
        "date": pd.to_datetime(["2026-12-10 00:00", "2026-12-10 01:00"]),
        "demande_mw": list(demande),
        "nb_mesures": [4, 4],
        "anomalie": [False, True],
        "temperature_c": list(temperature),
        "taux_utilisation_pct": [64.5, 63.9],
        "heure": [0, 1],
        "jour_semaine": ["jeudi", "jeudi"],
        "type_jour": ["semaine", "semaine"],
    })


# --- conversion ---

def test_vers_enregistrements_donne_des_types_python_simples():
    premier, second = vers_enregistrements(tableau())

    assert premier["date"] == "2026-12-10 00:00:00"
    assert type(premier["demande_mw"]) is int
    assert second["anomalie"] is True
    assert second["temperature_c"] is None


# --- SQL ---

def test_enregistrer_sql_cree_les_tables_et_ecrit_les_lignes(tmp_path):
    base = tmp_path / "test.db"

    assert enregistrer_sql(tableau(), CENTRALES, base) == 2

    heures = lire_sql("SELECT * FROM demande_horaire ORDER BY date", base)
    assert list(heures["demande_mw"]) == [23729, 23488]
    assert list(heures["anomalie"]) == [0, 1]
    assert len(lire_sql("SELECT * FROM centrales", base)) == 2


def test_enregistrer_sql_deux_fois_met_a_jour_sans_dupliquer(tmp_path):
    base = tmp_path / "test.db"
    enregistrer_sql(tableau(), CENTRALES, base)

    enregistrer_sql(tableau(demande=(24000, 23488)), CENTRALES, base)

    heures = lire_sql("SELECT * FROM demande_horaire ORDER BY date", base)
    assert len(heures) == 2
    assert heures["demande_mw"].iloc[0] == 24000
    assert len(lire_sql("SELECT * FROM centrales", base)) == 2


def test_lire_sql_accepte_des_parametres(tmp_path):
    base = tmp_path / "test.db"
    enregistrer_sql(tableau(), CENTRALES, base)

    resultat = lire_sql("SELECT nom FROM centrales WHERE puissance_mw > ?", base, (1000,))

    assert list(resultat["nom"]) == ["Beauharnois"]


def test_la_contrainte_sql_refuse_une_demande_negative(tmp_path):
    with pytest.raises(sqlite3.IntegrityError):
        enregistrer_sql(tableau(demande=(-5, 23488)), CENTRALES, tmp_path / "test.db")


def test_une_erreur_sql_annule_toute_l_ecriture(tmp_path):
    base = tmp_path / "test.db"

    with pytest.raises(sqlite3.IntegrityError):
        enregistrer_sql(tableau(demande=(23729, -5)), CENTRALES, base)

    assert lire_sql("SELECT COUNT(*) AS n FROM demande_horaire", base)["n"].iloc[0] == 0


# --- NoSQL ---

@pytest.fixture
def base_mongo():
    return mongomock.MongoClient()["test"]


def test_enregistrer_nosql_ecrit_un_document_par_heure(base_mongo):
    assert enregistrer_nosql(tableau(), CENTRALES, base_mongo) == 2

    document = base_mongo["demande_horaire"].find_one({"_id": "2026-12-10 00:00:00"})
    assert document["demande_mw"] == 23729
    assert base_mongo["centrales"].count_documents({}) == 2


def test_enregistrer_nosql_deux_fois_met_a_jour_sans_dupliquer(base_mongo):
    enregistrer_nosql(tableau(), CENTRALES, base_mongo)

    enregistrer_nosql(tableau(demande=(24000, 23488)), CENTRALES, base_mongo)

    assert base_mongo["demande_horaire"].count_documents({}) == 2
    assert base_mongo["demande_horaire"].find_one({"_id": "2026-12-10 00:00:00"})["demande_mw"] == 24000
    assert base_mongo["centrales"].count_documents({}) == 2


def test_sans_adresse_mongodb_l_ecriture_est_sautee(caplog):
    assert connecter_mongodb(uri=None) is None
    assert "MONGODB_URI n'est pas défini" in caplog.text


# --- persister ---

def test_persister_ecrit_dans_les_deux_bases(tmp_path, base_mongo):
    persister(tableau(), CENTRALES, tmp_path / "test.db", base_mongo)

    assert len(lire_sql("SELECT * FROM demande_horaire", tmp_path / "test.db")) == 2
    assert base_mongo["demande_horaire"].count_documents({}) == 2


def test_persister_continue_si_sql_echoue(tmp_path, base_mongo, caplog):
    persister(tableau(demande=(-5, 23488)), CENTRALES, tmp_path / "test.db", base_mongo)

    assert "SQL : enregistrement impossible" in caplog.text
    assert base_mongo["demande_horaire"].count_documents({}) == 2


def test_persister_continue_si_mongodb_echoue(tmp_path, monkeypatch, caplog):
    def panne(*args):
        raise persistance.PyMongoError("serveur injoignable")

    monkeypatch.setattr(persistance, "enregistrer_nosql", panne)

    persister(tableau(), CENTRALES, tmp_path / "test.db", mongomock.MongoClient()["test"])

    assert "NoSQL : enregistrement impossible" in caplog.text
    assert len(lire_sql("SELECT * FROM demande_horaire", tmp_path / "test.db")) == 2
