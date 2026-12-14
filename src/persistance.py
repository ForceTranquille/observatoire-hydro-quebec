"""Persistance du tableau consolidé et des centrales dans deux types de bases.

- SQL (relationnel) : SQLite, un schéma fixe avec des types, des clés primaires et des contraintes.
- NoSQL (document) : MongoDB, une collection de documents JSON, un document par heure ou par centrale.

La même donnée est écrite des deux côtés. Chaque exécution met les lignes à jour au lieu de les
dupliquer : la date sert de clé, en SQL comme en NoSQL.
"""

import logging
import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd
from pymongo import MongoClient
from pymongo.errors import PyMongoError

from src.config import FICHIER_SQLITE, MONGODB_BASE, MONGODB_URI


log = logging.getLogger(__name__)

FORMAT_DATE = "%Y-%m-%d %H:%M:%S"

COLONNES_HORAIRES = [
    "date", "demande_mw", "nb_mesures", "anomalie", "temperature_c",
    "taux_utilisation_pct", "heure", "jour_semaine", "type_jour",
]

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS demande_horaire (
    date                 TEXT    PRIMARY KEY,
    demande_mw           INTEGER NOT NULL CHECK (demande_mw > 0),
    nb_mesures           INTEGER NOT NULL CHECK (nb_mesures BETWEEN 1 AND 4),
    anomalie             INTEGER NOT NULL CHECK (anomalie IN (0, 1)),
    temperature_c        REAL,
    taux_utilisation_pct REAL,
    heure                INTEGER NOT NULL CHECK (heure BETWEEN 0 AND 23),
    jour_semaine         TEXT    NOT NULL,
    type_jour            TEXT    NOT NULL CHECK (type_jour IN ('semaine', 'fin de semaine'))
);

CREATE TABLE IF NOT EXISTS centrales (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    nom             TEXT    NOT NULL,
    puissance_mw    REAL    NOT NULL CHECK (puissance_mw > 0),
    type            TEXT,
    mise_en_service TEXT,
    region          TEXT
);
"""


def vers_enregistrements(df):
    """Convertit le tableau horaire en liste de dictionnaires aux types Python simples."""
    enregistrements = []

    for ligne in df[COLONNES_HORAIRES].to_dict("records"):
        temperature = ligne["temperature_c"]
        taux = ligne["taux_utilisation_pct"]
        enregistrements.append({
            "date": pd.Timestamp(ligne["date"]).strftime(FORMAT_DATE),
            "demande_mw": int(ligne["demande_mw"]),
            "nb_mesures": int(ligne["nb_mesures"]),
            "anomalie": bool(ligne["anomalie"]),
            "temperature_c": None if pd.isna(temperature) else float(temperature),
            "taux_utilisation_pct": None if pd.isna(taux) else float(taux),
            "heure": int(ligne["heure"]),
            "jour_semaine": ligne["jour_semaine"],
            "type_jour": ligne["type_jour"],
        })

    return enregistrements


# --- SQL ---

def connecter_sql(chemin=FICHIER_SQLITE):
    """Ouvre la base SQLite et crée les tables si elles n'existent pas encore."""
    chemin = Path(chemin)
    chemin.parent.mkdir(parents=True, exist_ok=True)

    connexion = sqlite3.connect(chemin)
    connexion.executescript(SCHEMA_SQL)
    return connexion


def enregistrer_sql(df, centrales, chemin=FICHIER_SQLITE):
    """Écrit les heures (mises à jour si elles existent déjà) et remplace la liste des centrales."""
    heures = [{**e, "anomalie": int(e["anomalie"])} for e in vers_enregistrements(df)]

    with closing(connecter_sql(chemin)) as connexion:
        with connexion:  # une seule transaction : tout est écrit, ou rien
            connexion.executemany(
                """
                INSERT INTO demande_horaire VALUES (
                    :date, :demande_mw, :nb_mesures, :anomalie, :temperature_c,
                    :taux_utilisation_pct, :heure, :jour_semaine, :type_jour)
                ON CONFLICT (date) DO UPDATE SET
                    demande_mw = excluded.demande_mw,
                    nb_mesures = excluded.nb_mesures,
                    anomalie = excluded.anomalie,
                    temperature_c = excluded.temperature_c,
                    taux_utilisation_pct = excluded.taux_utilisation_pct,
                    heure = excluded.heure,
                    jour_semaine = excluded.jour_semaine,
                    type_jour = excluded.type_jour
                """,
                heures,
            )

            # Les centrales sont un instantané de la page : on remplace la liste entière
            connexion.execute("DELETE FROM centrales")
            connexion.executemany(
                """
                INSERT INTO centrales (nom, puissance_mw, type, mise_en_service, region)
                VALUES (:nom, :puissance_mw, :type, :mise_en_service, :region)
                """,
                [centrale.vers_dict() for centrale in centrales],
            )

    log.info("SQL : %d heures et %d centrales enregistrées dans %s", len(heures), len(centrales), Path(chemin).name)
    return len(heures)


def lire_sql(requete, chemin=FICHIER_SQLITE, parametres=()):
    """Exécute une requête SELECT et retourne le résultat dans un DataFrame."""
    with closing(connecter_sql(chemin)) as connexion:
        return pd.read_sql_query(requete, connexion, params=parametres)


# --- NoSQL ---

def connecter_mongodb(uri=MONGODB_URI, base=MONGODB_BASE):
    """Retourne la base MongoDB, ou None si aucune adresse n'est configurée."""
    if not uri:
        log.info("NoSQL : MONGODB_URI n'est pas défini, écriture dans MongoDB sautée")
        return None

    client = MongoClient(uri, serverSelectionTimeoutMS=5000)
    return client[base]


def enregistrer_nosql(df, centrales, base):
    """Écrit un document par heure (clé : la date) et remplace les documents des centrales."""
    enregistrements = vers_enregistrements(df)

    # upsert : remplace le document de cette heure s'il existe, sinon le crée
    for enregistrement in enregistrements:
        document = {"_id": enregistrement["date"], **enregistrement}
        base["demande_horaire"].replace_one({"_id": document["_id"]}, document, upsert=True)

    base["centrales"].delete_many({})
    if centrales:
        base["centrales"].insert_many([centrale.vers_dict() for centrale in centrales])

    log.info("NoSQL : %d documents horaires et %d centrales enregistrés", len(enregistrements), len(centrales))
    return len(enregistrements)


def persister(df, centrales, chemin_sql=FICHIER_SQLITE, base_nosql=None):
    """Enregistre dans SQLite, puis dans MongoDB si une base est configurée.

    Les erreurs de base de données sont journalisées sans arrêter le pipeline :
    le CSV, déjà écrit, reste le livrable de référence.
    """
    try:
        enregistrer_sql(df, centrales, chemin_sql)
    except sqlite3.Error:
        log.exception("SQL : enregistrement impossible")

    base = base_nosql
    try:
        if base is None:
            base = connecter_mongodb()
        if base is not None:
            enregistrer_nosql(df, centrales, base)
    except PyMongoError as erreur:
        log.error("NoSQL : enregistrement impossible (%s)", erreur)
    finally:
        # Une connexion ouverte ici est fermée ici ; celle reçue en paramètre appartient à l'appelant
        if base_nosql is None and base is not None:
            base.client.close()


if __name__ == "__main__":
    from src.journal import configurer_journal

    configurer_journal()
    print(lire_sql(
        "SELECT jour_semaine, ROUND(AVG(demande_mw)) AS demande_moyenne, MAX(demande_mw) AS pointe "
        "FROM demande_horaire GROUP BY jour_semaine ORDER BY pointe DESC"
    ))
