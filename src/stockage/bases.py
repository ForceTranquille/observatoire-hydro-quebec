"""Persistance du tableau consolidé et des centrales dans deux types de bases.

- SQL (relationnel) : PostgreSQL, un schéma fixe avec des types, des clés primaires et des contraintes.
- NoSQL (document) : MongoDB, une collection de documents JSON, un document par heure ou par centrale.

Les deux serveurs tournent dans Docker (docker-compose.yml). La même donnée est écrite des deux
côtés, et chaque exécution met les lignes à jour au lieu de les dupliquer : la date sert de clé.
"""

import logging

import pandas as pd
import psycopg
from pymongo import MongoClient
from pymongo.errors import PyMongoError

from src.commun.config import MONGODB_BASE, MONGODB_URI, POSTGRES


log = logging.getLogger(__name__)

DELAI_CONNEXION_SECONDES = 5

COLONNES_HORAIRES = [
    "date", "demande_mw", "nb_mesures", "anomalie", "temperature_c",
    "taux_utilisation_pct", "heure", "jour_semaine", "type_jour",
]

SCHEMA_SQL = [
    """
    CREATE TABLE IF NOT EXISTS demande_horaire (
        date                 TIMESTAMP        PRIMARY KEY,
        demande_mw           INTEGER          NOT NULL CHECK (demande_mw > 0),
        nb_mesures           SMALLINT         NOT NULL CHECK (nb_mesures BETWEEN 1 AND 4),
        anomalie             BOOLEAN          NOT NULL,
        temperature_c        DOUBLE PRECISION,
        taux_utilisation_pct DOUBLE PRECISION,
        heure                SMALLINT         NOT NULL CHECK (heure BETWEEN 0 AND 23),
        jour_semaine         TEXT             NOT NULL,
        type_jour            TEXT             NOT NULL CHECK (type_jour IN ('semaine', 'fin de semaine'))
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS centrales (
        id              INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        nom             TEXT             NOT NULL,
        puissance_mw    DOUBLE PRECISION NOT NULL CHECK (puissance_mw > 0),
        type            TEXT,
        mise_en_service TEXT,
        region          TEXT
    )
    """,
]

INSERTION_HEURE = """
    INSERT INTO demande_horaire VALUES (
        %(date)s, %(demande_mw)s, %(nb_mesures)s, %(anomalie)s, %(temperature_c)s,
        %(taux_utilisation_pct)s, %(heure)s, %(jour_semaine)s, %(type_jour)s)
    ON CONFLICT (date) DO UPDATE SET
        demande_mw = EXCLUDED.demande_mw,
        nb_mesures = EXCLUDED.nb_mesures,
        anomalie = EXCLUDED.anomalie,
        temperature_c = EXCLUDED.temperature_c,
        taux_utilisation_pct = EXCLUDED.taux_utilisation_pct,
        heure = EXCLUDED.heure,
        jour_semaine = EXCLUDED.jour_semaine,
        type_jour = EXCLUDED.type_jour
"""

INSERTION_CENTRALE = """
    INSERT INTO centrales (nom, puissance_mw, type, mise_en_service, region)
    VALUES (%(nom)s, %(puissance_mw)s, %(type)s, %(mise_en_service)s, %(region)s)
"""


def vers_enregistrements(df):
    """Convertit le tableau horaire en liste de dictionnaires aux types Python simples."""
    enregistrements = []

    for ligne in df[COLONNES_HORAIRES].to_dict("records"):
        temperature = ligne["temperature_c"]
        taux = ligne["taux_utilisation_pct"]
        enregistrements.append({
            "date": pd.Timestamp(ligne["date"]).to_pydatetime(),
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


# --- SQL : PostgreSQL ---

def connecter_sql(parametres=POSTGRES):
    """Ouvre une connexion à PostgreSQL et crée les tables si elles n'existent pas encore."""
    connexion = psycopg.connect(**parametres, connect_timeout=DELAI_CONNEXION_SECONDES)

    with connexion.transaction():
        for instruction in SCHEMA_SQL:
            connexion.execute(instruction)

    return connexion


def enregistrer_sql(df, centrales, parametres=POSTGRES):
    """Écrit les heures (mises à jour si elles existent déjà) et remplace la liste des centrales.

    Tout passe dans une seule transaction : si une ligne viole une contrainte, rien n'est écrit.
    """
    heures = vers_enregistrements(df)

    with connecter_sql(parametres) as connexion:
        with connexion.transaction(), connexion.cursor() as curseur:
            curseur.executemany(INSERTION_HEURE, heures)

            # Les centrales sont un instantané de la page : on remplace la liste entière
            curseur.execute("DELETE FROM centrales")
            curseur.executemany(INSERTION_CENTRALE, [centrale.vers_dict() for centrale in centrales])

    log.info("SQL : %d heures et %d centrales enregistrées dans PostgreSQL", len(heures), len(centrales))
    return len(heures)


def lire_sql(requete, parametres_requete=None, parametres=POSTGRES):
    """Exécute une requête SELECT et retourne le résultat dans un DataFrame."""
    with connecter_sql(parametres) as connexion, connexion.cursor() as curseur:
        curseur.execute(requete, parametres_requete)
        colonnes = [colonne.name for colonne in curseur.description]
        return pd.DataFrame(curseur.fetchall(), columns=colonnes)


# --- NoSQL : MongoDB ---

def connecter_mongodb(uri=MONGODB_URI, base=MONGODB_BASE):
    """Retourne la base MongoDB, ou None si aucune adresse n'est configurée."""
    if not uri:
        log.info("NoSQL : MONGODB_URI n'est pas défini, écriture dans MongoDB sautée")
        return None

    client = MongoClient(uri, serverSelectionTimeoutMS=DELAI_CONNEXION_SECONDES * 1000)
    return client[base]


def enregistrer_nosql(df, centrales, base):
    """Écrit un document par heure (clé : la date) et remplace les documents des centrales."""
    enregistrements = vers_enregistrements(df)

    # upsert : remplace le document de cette heure s'il existe, sinon le crée
    for enregistrement in enregistrements:
        document = {"_id": enregistrement["date"].isoformat(), **enregistrement}
        base["demande_horaire"].replace_one({"_id": document["_id"]}, document, upsert=True)

    base["centrales"].delete_many({})
    if centrales:
        base["centrales"].insert_many([centrale.vers_dict() for centrale in centrales])

    log.info("NoSQL : %d documents horaires et %d centrales enregistrés", len(enregistrements), len(centrales))
    return len(enregistrements)


# --- Les deux bases ---

def enregistrer_dans_les_bases(df, centrales, parametres_sql=POSTGRES, base_nosql=None):
    """Enregistre dans PostgreSQL et dans MongoDB, et retourne l'état de chaque base.

    Une base non configurée est sautée ; une base en panne est journalisée en ERROR
    sans arrêter le pipeline ni empêcher l'autre : le CSV, déjà écrit, reste le livrable de référence.
    État retourné pour chaque base : "ok", "sautée" ou "erreur".
    """
    etat = {"PostgreSQL": "sautée", "MongoDB": "sautée"}

    if not parametres_sql.get("password"):
        log.info("SQL : POSTGRES_PASSWORD n'est pas défini, écriture dans PostgreSQL sautée")
    else:
        try:
            enregistrer_sql(df, centrales, parametres_sql)
            etat["PostgreSQL"] = "ok"
        except psycopg.Error as erreur:
            log.error("SQL : enregistrement impossible (%s)", erreur)
            etat["PostgreSQL"] = "erreur"

    base = base_nosql
    try:
        if base is None:
            base = connecter_mongodb()
        if base is not None:
            enregistrer_nosql(df, centrales, base)
            etat["MongoDB"] = "ok"
    except PyMongoError as erreur:
        log.error("NoSQL : enregistrement impossible (%s)", erreur)
        etat["MongoDB"] = "erreur"
    finally:
        # Une connexion ouverte ici est fermée ici ; celle reçue en paramètre appartient à l'appelant
        if base_nosql is None and base is not None:
            base.client.close()

    return etat


if __name__ == "__main__":
    from src.commun.journal import configurer_journal

    configurer_journal()
    print(lire_sql(
        "SELECT jour_semaine, ROUND(AVG(demande_mw)) AS demande_moyenne, MAX(demande_mw) AS pointe "
        "FROM demande_horaire GROUP BY jour_semaine ORDER BY pointe DESC"
    ))
