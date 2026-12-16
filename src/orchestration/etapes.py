"""Les étapes du DAG Airflow, en Python simple : ce module n'importe pas Airflow.

Airflow lance chaque tâche dans son propre processus, parfois sur une autre machine. Les étapes
ne partagent donc rien en mémoire : elles se passent les données par les fichiers, comme les
zones d'un lac de données (data/raw pour le brut, data/processed pour le CSV consolidé).
Entre deux tâches, Airflow ne transmet que le chemin du CSV (un XCom), jamais le tableau.

Convention : une étape lève une exception quand elle échoue (la tâche passe au rouge et Airflow
réessaie) et retourne False quand elle n'a rien à faire (la tâche est marquée « sautée »).
"""

import logging
from pathlib import Path

import boto3
import pandas as pd
from botocore.exceptions import BotoCoreError, ClientError

from src import pipeline
from src.cloud import etl_aws
from src.commun.config import AWS_REGION, DOSSIER_RAW, KAFKA_SERVEURS
from src.commun.modele import Centrale
from src.flux import consommateur
from src.flux.producteur import diffuser_demande
from src.sortie.graphiques import generer_graphiques
from src.stockage.bases import enregistrer_dans_les_bases
from src.stockage.fichiers import dernier_fichier, lire_json
from src.traitement.transformation import extraire_mesures, vers_dataframe


log = logging.getLogger(__name__)


class ErreurEtape(Exception):
    """Une étape du DAG n'a pas pu aller au bout."""


# --- Lecture des zones de fichiers ---

def lire_dernier_brut(prefixe, dossier=DOSSIER_RAW):
    """Relit le fichier brut le plus récent d'une source."""
    chemin = dernier_fichier(dossier, prefixe)
    if chemin is None:
        raise ErreurEtape(f"aucun fichier brut {prefixe}_*.json dans {dossier}")
    return lire_json(chemin)


def lire_centrales(dossier=DOSSIER_RAW):
    """Désérialise les centrales du dernier fichier brut en objets Centrale."""
    return [Centrale.depuis_dict(donnees) for donnees in lire_dernier_brut("centrales", dossier)]


def lire_consolide(chemin_csv):
    """Relit le CSV consolidé avec la colonne date au bon type."""
    return pd.read_csv(chemin_csv, parse_dates=["date"], encoding="utf-8-sig")


# --- Les tâches ---

def extraire():
    """Collecte les trois sources et sauvegarde le brut daté dans data/raw.

    Une source en panne se rabat sur son dernier brut ; sans brut de secours, ErreurCollecte remonte.
    """
    pipeline.extraire()


def diffuser():
    """Publie dans Kafka les mesures du dernier brut de demande ; False si Kafka n'est pas configuré."""
    if not KAFKA_SERVEURS:
        log.info("Kafka : KAFKA_SERVEURS n'est pas défini, diffusion sautée")
        return False

    mesures = vers_dataframe(extraire_mesures(lire_dernier_brut("demande")))
    publiees = diffuser_demande(mesures)
    if publiees < len(mesures):
        raise ErreurEtape(f"Kafka : {publiees} mesures publiées sur {len(mesures)}, voir le journal")
    return True


def consommer():
    """Range dans MongoDB les messages Kafka pas encore lus ; False si Kafka n'est pas configuré."""
    if not KAFKA_SERVEURS:
        log.info("Kafka : KAFKA_SERVEURS n'est pas défini, consommation sautée")
        return False

    if consommateur.main() != 0:
        raise ErreurEtape("Kafka : consommation impossible, voir le journal")
    return True


def transformer():
    """Qualité, consolidation et enrichissement ; retourne le chemin du CSV, en texte pour le XCom."""
    _, chemin = pipeline.transformer(lire_dernier_brut("meteo"), lire_centrales())
    return str(chemin)


def charger(chemin_csv):
    """Enregistre le tableau consolidé et les centrales dans PostgreSQL et MongoDB.

    Comme dans le pipeline, une base en panne est journalisée en ERROR sans faire échouer la tâche :
    le CSV, déjà écrit, reste le livrable de référence.
    """
    enregistrer_dans_les_bases(lire_consolide(chemin_csv), lire_centrales())


def dessiner(chemin_csv):
    """Redessine les graphiques de la documentation ; retourne leurs chemins."""
    return [str(chemin) for chemin in generer_graphiques(lire_consolide(chemin_csv))]


def identifiants_aws_disponibles():
    """True si boto3 trouve des identifiants AWS ; une source d'identifiants en panne compte comme aucune."""
    try:
        return boto3.Session().get_credentials() is not None
    except BotoCoreError:
        return False


def publier_aws(chemin_csv):
    """ETL sur AWS (S3, Glue, Athena) ; False sans identifiants, c'est-à-dire sans session Learner Lab."""
    if not identifiants_aws_disponibles():
        log.info("AWS : aucun identifiant trouvé, ETL sur AWS sauté")
        return False

    try:
        etl_aws.executer_etl_aws(
            Path(chemin_csv),
            boto3.client("s3", region_name=AWS_REGION),
            boto3.client("glue", region_name=AWS_REGION),
            boto3.client("athena", region_name=AWS_REGION),
        )
    except (ClientError, BotoCoreError, etl_aws.ErreurAWS) as erreur:
        raise ErreurEtape(f"AWS : {erreur} ; piste : {etl_aws.piste_pour_erreur_aws(erreur)}") from erreur
    return True
