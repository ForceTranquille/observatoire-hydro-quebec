"""ETL sur AWS, comme vu en classe : S3 en entrée, crawler Glue, requête Athena, S3 en sortie.

Lancement : python mod_main.py aws
Il faut une session AWS Academy Learner Lab active : boto3 lit les identifiants temporaires
dans le profil de l'utilisateur (~/.aws/credentials), jamais dans le dépôt.

    data/processed/observatoire_*.csv
        │  1. dépôt
        ▼
    s3://<bucket d'entrée>/input/demande_horaire/observatoire.csv
        │  2. le crawler Glue lit le CSV et crée la table demande_horaire
        ▼
    catalogue Glue : base observatoire_hydro_quebec
        │  3. requête SQL Athena
        ▼
    s3://<bucket de sortie>/output/resultats/profil_horaire.csv

Les dossiers input/ et output/ rendent le rôle de chaque fichier visible, même quand le lab
impose ses propres noms de bucket.
"""

import logging
import time

import boto3
import pandas as pd
from botocore.exceptions import BotoCoreError, ClientError

from src.commun.config import (
    AWS_REGION,
    DOSSIER_PROCESSED,
    GLUE_BASE,
    GLUE_CRAWLER,
    GLUE_ROLE,
    S3_ENTREE,
    S3_SORTIE,
)
from src.stockage.fichiers import dernier_fichier


log = logging.getLogger(__name__)

DOSSIER_ENTREE = "input"
DOSSIER_SORTIE = "output"
DOSSIER_S3 = "demande_horaire"  # le crawler nomme la table d'après ce dossier
CLE_DONNEES = f"{DOSSIER_ENTREE}/{DOSSIER_S3}/observatoire.csv"
DOSSIER_ATHENA = f"{DOSSIER_SORTIE}/athena"
CLE_RESULTAT = f"{DOSSIER_SORTIE}/resultats/profil_horaire.csv"

REQUETE_PROFIL = """
    SELECT heure,
           ROUND(AVG(demande_mw)) AS demande_moyenne,
           MAX(demande_mw)        AS pointe
    FROM demande_horaire
    GROUP BY heure
    ORDER BY heure
"""

INTERVALLE_SECONDES = 10
DELAI_CRAWLER_SECONDES = 600
DELAI_REQUETE_SECONDES = 180


class ErreurAWS(Exception):
    """Une étape de l'ETL AWS n'a pas abouti : crawler en échec, requête refusée, délai dépassé."""


# --- 1. S3 en entrée ---

def creer_bucket(s3, nom, region=AWS_REGION):
    """Utilise le bucket s'il existe déjà (créé dans la console, par exemple), sinon le crée."""
    try:
        s3.head_bucket(Bucket=nom)
        log.info("S3 : bucket %s déjà présent", nom)
        return
    except ClientError as erreur:
        if erreur.response["Error"]["Code"] not in ("404", "NoSuchBucket", "NotFound"):
            raise

    if region == "us-east-1":
        s3.create_bucket(Bucket=nom)
    else:
        s3.create_bucket(Bucket=nom, CreateBucketConfiguration={"LocationConstraint": region})
    log.info("S3 : bucket %s créé", nom)


def piste_pour_erreur_aws(erreur):
    """Traduit les erreurs AWS les plus fréquentes du Learner Lab en une piste concrète."""
    code = erreur.response["Error"]["Code"] if isinstance(erreur, ClientError) else ""
    message = erreur.response["Error"].get("Message", "") if isinstance(erreur, ClientError) else ""
    if "iam:PassRole" in message:
        return "le crawler doit utiliser le rôle IAM prévu par le lab : mettre son nom dans GLUE_ROLE, dans .env"
    # Un jeton expiré sur head_bucket arrive comme un simple 400 : une requête HEAD n'a pas de corps
    if code in ("ExpiredToken", "InvalidClientTokenId", "400"):
        return "la session Learner Lab est expirée : relancer Start Lab et recopier le bloc AWS CLI dans ~/.aws/credentials"
    if code in ("AccessDenied", "AccessDeniedException"):
        return "le rôle du Learner Lab n'autorise pas cette action : créer les buckets dans la console S3, ou demander au professeur"
    if code in ("BucketAlreadyExists", "403"):
        return "ce nom de bucket appartient à un autre compte : changer S3_ENTREE et S3_SORTIE dans .env"
    return "vérifier la session Learner Lab et les noms de bucket"


def deposer_csv(s3, chemin_csv, bucket=S3_ENTREE):
    """Dépose le tableau consolidé dans S3 et retourne sa clé.

    Le CSV local commence par un BOM (pour Excel). Athena le lirait comme un caractère du nom
    de la première colonne : le fichier est donc réécrit en UTF-8 simple avant l'envoi.
    Le même objet est remplacé à chaque dépôt, car le CSV contient déjà tout l'historique.
    """
    contenu = pd.read_csv(chemin_csv, encoding="utf-8-sig").to_csv(index=False).encode("utf-8")
    s3.put_object(Bucket=bucket, Key=CLE_DONNEES, Body=contenu, ContentType="text/csv")
    log.info("S3 : %s déposé dans s3://%s/%s", chemin_csv.name, bucket, CLE_DONNEES)
    return CLE_DONNEES


# --- 2. Catalogue Glue ---

def preparer_crawler(glue, bucket=S3_ENTREE, base=GLUE_BASE, nom=GLUE_CRAWLER, role=GLUE_ROLE):
    """Crée la base du catalogue et le crawler, s'ils n'existent pas déjà."""
    try:
        glue.create_database(DatabaseInput={"Name": base})
        log.info("Glue : base %s créée", base)
    except glue.exceptions.AlreadyExistsException:
        pass

    try:
        glue.create_crawler(
            Name=nom,
            Role=role,
            DatabaseName=base,
            Targets={"S3Targets": [{"Path": f"s3://{bucket}/{DOSSIER_ENTREE}/{DOSSIER_S3}/"}]},
        )
        log.info("Glue : crawler %s créé", nom)
    except glue.exceptions.AlreadyExistsException:
        pass


def lancer_crawler(glue, nom=GLUE_CRAWLER, attendre=time.sleep, delai_max=DELAI_CRAWLER_SECONDES):
    """Lance le crawler et attend qu'il ait fini de lire S3 et de mettre la table à jour."""
    glue.start_crawler(Name=nom)
    log.info("Glue : crawler %s lancé, attente de la fin (une à deux minutes)", nom)

    attendu = 0
    while glue.get_crawler(Name=nom)["Crawler"]["State"] != "READY":
        if attendu >= delai_max:
            raise ErreurAWS(f"le crawler {nom} n'a pas fini après {delai_max} s")
        attendre(INTERVALLE_SECONDES)
        attendu += INTERVALLE_SECONDES

    dernier = glue.get_crawler(Name=nom)["Crawler"].get("LastCrawl", {})
    if dernier.get("Status") == "FAILED":
        raise ErreurAWS(f"le crawler {nom} a échoué : {dernier.get('ErrorMessage', 'raison inconnue')}")
    log.info("Glue : table %s à jour dans la base %s", DOSSIER_S3, GLUE_BASE)


# --- 3. Requête Athena et S3 en sortie ---

def interroger_athena(athena, requete, base=GLUE_BASE, bucket_sortie=S3_SORTIE,
                      attendre=time.sleep, delai_max=DELAI_REQUETE_SECONDES):
    """Exécute une requête Athena et retourne son identifiant et son résultat dans un DataFrame."""
    identifiant = athena.start_query_execution(
        QueryString=requete,
        QueryExecutionContext={"Database": base},
        ResultConfiguration={"OutputLocation": f"s3://{bucket_sortie}/{DOSSIER_ATHENA}/"},
    )["QueryExecutionId"]

    attendu = 0
    while True:
        statut = athena.get_query_execution(QueryExecutionId=identifiant)["QueryExecution"]["Status"]
        if statut["State"] == "SUCCEEDED":
            break
        if statut["State"] in ("FAILED", "CANCELLED"):
            raise ErreurAWS(f"requête Athena {statut['State']} : {statut.get('StateChangeReason', '')}")
        if attendu >= delai_max:
            raise ErreurAWS(f"la requête Athena n'a pas fini après {delai_max} s")
        attendre(1)
        attendu += 1

    lignes = athena.get_query_results(QueryExecutionId=identifiant)["ResultSet"]["Rows"]
    valeurs = [[cellule.get("VarCharValue") for cellule in ligne["Data"]] for ligne in lignes]
    resultat = pd.DataFrame(valeurs[1:], columns=valeurs[0]) if valeurs else pd.DataFrame()

    log.info("Athena : %d lignes de résultat", len(resultat))
    return identifiant, resultat


def publier_resultat(s3, identifiant, bucket_sortie=S3_SORTIE):
    """Copie le CSV écrit par Athena sous un nom stable, facile à retrouver."""
    s3.copy_object(
        Bucket=bucket_sortie,
        Key=CLE_RESULTAT,
        CopySource={"Bucket": bucket_sortie, "Key": f"{DOSSIER_ATHENA}/{identifiant}.csv"},
    )
    log.info("S3 : résultat publié dans s3://%s/%s", bucket_sortie, CLE_RESULTAT)
    return CLE_RESULTAT


# --- Les trois étapes ---

def executer_etl_aws(chemin_csv, s3, glue, athena, attendre=time.sleep):
    """Enchaîne S3 en entrée, Glue, Athena et S3 en sortie ; retourne le résultat de la requête."""
    for bucket in (S3_ENTREE, S3_SORTIE):
        creer_bucket(s3, bucket)

    deposer_csv(s3, chemin_csv)
    preparer_crawler(glue)
    lancer_crawler(glue, attendre=attendre)

    identifiant, resultat = interroger_athena(athena, REQUETE_PROFIL, attendre=attendre)
    publier_resultat(s3, identifiant)
    return resultat


def main():
    """Lance l'ETL AWS sur le dernier CSV consolidé ; retourne 0 si tout va bien, 1 sinon."""
    chemin_csv = dernier_fichier(DOSSIER_PROCESSED, "observatoire", extension="csv")
    if chemin_csv is None:
        log.error("AWS : aucun CSV dans data/processed, lancer d'abord python mod_main.py")
        return 1

    try:
        resultat = executer_etl_aws(
            chemin_csv,
            boto3.client("s3", region_name=AWS_REGION),
            boto3.client("glue", region_name=AWS_REGION),
            boto3.client("athena", region_name=AWS_REGION),
        )
    except (ClientError, BotoCoreError, ErreurAWS) as erreur:
        log.error("AWS : ETL interrompu (%s)", erreur)
        log.error("AWS : piste : %s", piste_pour_erreur_aws(erreur))
        return 1

    print(resultat.to_string(index=False))
    return 0
