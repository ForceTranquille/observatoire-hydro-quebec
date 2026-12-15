import logging
import uuid
from datetime import datetime

import mongomock
import pandas as pd
import psycopg
import pytest

from src import persistance
from src.config import POSTGRES
from src.modele import Centrale
from src.persistance import (
    connecter_mongodb,
    enregistrer_nosql,
    enregistrer_sql,
    lire_sql,
    enregistrer_dans_les_bases,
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


@pytest.fixture
def postgres():
    """Un schéma PostgreSQL temporaire, supprimé après le test.

    Le serveur est celui du fichier .env (docker compose up -d). S'il ne répond pas,
    les tests PostgreSQL sont sautés au lieu d'échouer.
    """
    if not POSTGRES["password"]:
        pytest.skip("POSTGRES_PASSWORD n'est pas défini")
    try:
        administration = psycopg.connect(**POSTGRES, connect_timeout=3, autocommit=True)
    except psycopg.OperationalError:
        pytest.skip("PostgreSQL ne répond pas : lancer docker compose up -d")

    schema = f"test_{uuid.uuid4().hex[:8]}"
    administration.execute(f"CREATE SCHEMA {schema}")
    yield {**POSTGRES, "options": f"-c search_path={schema}"}

    administration.execute(f"DROP SCHEMA {schema} CASCADE")
    administration.close()


@pytest.fixture
def base_mongo():
    return mongomock.MongoClient()["test"]


# --- conversion ---

def test_vers_enregistrements_donne_des_types_python_simples():
    premier, second = vers_enregistrements(tableau())

    assert premier["date"] == datetime(2026, 12, 10, 0, 0)
    assert type(premier["demande_mw"]) is int
    assert second["anomalie"] is True
    assert second["temperature_c"] is None


# --- SQL : PostgreSQL ---

def test_enregistrer_sql_cree_les_tables_et_ecrit_les_lignes(postgres):
    assert enregistrer_sql(tableau(), CENTRALES, postgres) == 2

    heures = lire_sql("SELECT * FROM demande_horaire ORDER BY date", parametres=postgres)
    assert list(heures["demande_mw"]) == [23729, 23488]
    assert list(heures["anomalie"]) == [False, True]
    assert len(lire_sql("SELECT * FROM centrales", parametres=postgres)) == 2


def test_enregistrer_sql_deux_fois_met_a_jour_sans_dupliquer(postgres):
    enregistrer_sql(tableau(), CENTRALES, postgres)

    enregistrer_sql(tableau(demande=(24000, 23488)), CENTRALES, postgres)

    heures = lire_sql("SELECT * FROM demande_horaire ORDER BY date", parametres=postgres)
    assert len(heures) == 2
    assert heures["demande_mw"].iloc[0] == 24000
    assert len(lire_sql("SELECT * FROM centrales", parametres=postgres)) == 2


def test_lire_sql_accepte_des_parametres(postgres):
    enregistrer_sql(tableau(), CENTRALES, postgres)

    resultat = lire_sql("SELECT nom FROM centrales WHERE puissance_mw > %s", (1000,), postgres)

    assert list(resultat["nom"]) == ["Beauharnois"]


def test_la_contrainte_sql_refuse_une_demande_negative(postgres):
    with pytest.raises(psycopg.errors.CheckViolation):
        enregistrer_sql(tableau(demande=(-5, 23488)), CENTRALES, postgres)


def test_une_erreur_sql_annule_toute_l_ecriture(postgres):
    with pytest.raises(psycopg.errors.CheckViolation):
        enregistrer_sql(tableau(demande=(23729, -5)), CENTRALES, postgres)

    assert lire_sql("SELECT COUNT(*) AS n FROM demande_horaire", parametres=postgres)["n"].iloc[0] == 0


# --- NoSQL : MongoDB ---

def test_enregistrer_nosql_ecrit_un_document_par_heure(base_mongo):
    assert enregistrer_nosql(tableau(), CENTRALES, base_mongo) == 2

    document = base_mongo["demande_horaire"].find_one({"_id": "2026-12-10T00:00:00"})
    assert document["demande_mw"] == 23729
    assert base_mongo["centrales"].count_documents({}) == 2


def test_enregistrer_nosql_deux_fois_met_a_jour_sans_dupliquer(base_mongo):
    enregistrer_nosql(tableau(), CENTRALES, base_mongo)

    enregistrer_nosql(tableau(demande=(24000, 23488)), CENTRALES, base_mongo)

    assert base_mongo["demande_horaire"].count_documents({}) == 2
    assert base_mongo["demande_horaire"].find_one({"_id": "2026-12-10T00:00:00"})["demande_mw"] == 24000
    assert base_mongo["centrales"].count_documents({}) == 2


def test_sans_adresse_mongodb_l_ecriture_est_sautee(caplog):
    caplog.set_level(logging.INFO)

    assert connecter_mongodb(uri=None) is None
    assert "MONGODB_URI n'est pas défini" in caplog.text


# --- enregistrer_dans_les_bases ---

def test_enregistrer_dans_les_bases_saute_postgresql_sans_mot_de_passe(base_mongo, caplog, monkeypatch):
    caplog.set_level(logging.INFO)
    monkeypatch.setattr(persistance, "enregistrer_sql", lambda *args: pytest.fail("PostgreSQL appelé"))

    etat = enregistrer_dans_les_bases(tableau(), CENTRALES, {**POSTGRES, "password": None}, base_mongo)

    assert etat == {"PostgreSQL": "sautée", "MongoDB": "ok"}
    assert "POSTGRES_PASSWORD n'est pas défini" in caplog.text
    assert base_mongo["demande_horaire"].count_documents({}) == 2


def test_enregistrer_dans_les_bases_continue_si_postgresql_echoue(base_mongo, caplog, monkeypatch):
    def panne(*args):
        raise psycopg.OperationalError("serveur injoignable")

    monkeypatch.setattr(persistance, "enregistrer_sql", panne)

    etat = enregistrer_dans_les_bases(tableau(), CENTRALES, {**POSTGRES, "password": "x"}, base_mongo)

    assert etat == {"PostgreSQL": "erreur", "MongoDB": "ok"}
    assert "SQL : enregistrement impossible" in caplog.text
    assert base_mongo["demande_horaire"].count_documents({}) == 2


def test_enregistrer_dans_les_bases_continue_si_mongodb_echoue(caplog, monkeypatch):
    ecritures_sql = []

    def panne(*args):
        raise persistance.PyMongoError("serveur injoignable")

    monkeypatch.setattr(persistance, "enregistrer_sql", lambda *args: ecritures_sql.append(args))
    monkeypatch.setattr(persistance, "enregistrer_nosql", panne)

    etat = enregistrer_dans_les_bases(tableau(), CENTRALES, {**POSTGRES, "password": "x"}, mongomock.MongoClient()["test"])

    assert etat == {"PostgreSQL": "ok", "MongoDB": "erreur"}
    assert "NoSQL : enregistrement impossible" in caplog.text
    assert len(ecritures_sql) == 1


def test_enregistrer_dans_les_bases_ecrit_dans_les_deux_bases(postgres, base_mongo):
    enregistrer_dans_les_bases(tableau(), CENTRALES, postgres, base_mongo)

    assert len(lire_sql("SELECT * FROM demande_horaire", parametres=postgres)) == 2
    assert base_mongo["demande_horaire"].count_documents({}) == 2
