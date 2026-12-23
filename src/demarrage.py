"""Démarrage complet du projet en une commande : python mod_main.py demarrer

À chaque nouvelle session du Learner Lab, quatre choses changent ou se perdent :
le jeton AWS, le suffixe des buckets fournis par le lab, l'emplacement des résultats
d'Athena et, bien sûr, l'état des conteneurs. Cette commande refait tout dans l'ordre :

    1. identifiants  : on colle le bloc « AWS CLI » du lab, il est écrit dans ~/.aws/credentials
    2. buckets       : on retrouve les buckets du lab et on met S3_ENTREE et S3_SORTIE à jour dans .env
    3. Athena        : le groupe de travail primary écrit ses résultats dans le bucket de sortie
    4. Docker        : bases, Kafka et Airflow démarrent ; Airflow est recréé pour relire le .env
    5. Airflow       : le DAG est activé puis déclenché

Les identifiants ne sont jamais affichés ni journalisés, et ne quittent pas le profil de l'utilisateur.
"""

import configparser
import logging
import re
import shutil
import subprocess
import time
import webbrowser
from pathlib import Path

import boto3
from botocore.exceptions import BotoCoreError, ClientError

from src.cloud.etl_aws import DOSSIER_ATHENA, piste_pour_erreur_aws
from src.commun.config import AWS_REGION, RACINE, S3_ENTREE, S3_SORTIE


log = logging.getLogger(__name__)

FICHIER_IDENTIFIANTS = Path.home() / ".aws" / "credentials"
FICHIER_ENV = RACINE / ".env"
CLES_IDENTIFIANTS = ("aws_access_key_id", "aws_secret_access_key", "aws_session_token")

# Les buckets que le lab « Performing ETL on a Dataset » crée à chaque session, avec un suffixe aléatoire
MOTIF_ENTREE = re.compile(r"^data-science-bucket--")
MOTIF_SORTIE = re.compile(r"^glue-\d+-bucket--")

CONTENEUR_AIRFLOW = "observatoire-airflow"
DAG = "observatoire_hydro_quebec"
URL_AIRFLOW = f"http://127.0.0.1:8080/dags/{DAG}"
GROUPE_ATHENA = "primary"

# Airflow standalone met une minute environ à préparer sa base et à lire le DAG
ESSAIS_AIRFLOW = 18
PAUSE_ESSAIS_SECONDES = 10


class ErreurDemarrage(Exception):
    """Une étape du démarrage ne peut pas aller plus loin sans une action de l'utilisateur."""


# --- 1. Identifiants du Learner Lab ---

def lire_bloc_colle(lire=input):
    """Lit le bloc collé ligne par ligne, jusqu'à une ligne vide ; retourne "" si rien n'est collé."""
    lignes = []
    while True:
        try:
            ligne = lire()
        except EOFError:  # Ctrl+Z (Windows) ou Ctrl+D : fin de la saisie
            break
        if not ligne.strip():
            break
        lignes.append(ligne.strip())
    return "\n".join(lignes)


def analyser_identifiants(bloc):
    """Retourne les trois valeurs du bloc AWS CLI, ou lève ErreurDemarrage s'il en manque une."""
    analyseur = configparser.ConfigParser(interpolation=None)  # un % dans un jeton ne doit rien casser
    texte = bloc if bloc.lstrip().startswith("[") else "[default]\n" + bloc
    try:
        analyseur.read_string(texte)
    except configparser.Error as erreur:
        raise ErreurDemarrage(f"le bloc collé n'a pas le format attendu ({erreur.__class__.__name__})") from erreur

    section = analyseur["default"] if analyseur.has_section("default") else {}
    manquantes = [cle for cle in CLES_IDENTIFIANTS if not section.get(cle)]
    if manquantes:
        raise ErreurDemarrage("il manque " + ", ".join(manquantes) + " : recopier tout le bloc AWS CLI du lab")
    return {cle: section[cle] for cle in CLES_IDENTIFIANTS}


def ecrire_identifiants(identifiants, chemin=FICHIER_IDENTIFIANTS):
    """Remplace le profil default par les nouveaux identifiants ; l'ancien fichier est gardé en .bak."""
    chemin.parent.mkdir(parents=True, exist_ok=True)
    if chemin.exists():
        shutil.copyfile(chemin, chemin.with_name(chemin.name + ".bak"))

    lignes = ["[default]"] + [f"{cle}={valeur}" for cle, valeur in identifiants.items()]
    chemin.write_text("\n".join(lignes) + "\n", encoding="utf-8")
    log.info("AWS : identifiants du lab enregistrés dans %s", chemin)


def demander_identifiants(lire=input, chemin=FICHIER_IDENTIFIANTS):
    """Demande le bloc AWS CLI ; sans bloc collé, on garde les identifiants actuels."""
    print("Learner Lab : Start Lab, puis AWS Details > AWS CLI > Show.")
    print("Colle le bloc [default] ici, puis appuie sur Entrée sur une ligne vide.")
    print("(Entrée tout de suite : garder les identifiants actuels.)")
    bloc = lire_bloc_colle(lire)
    if not bloc:
        log.info("AWS : identifiants actuels conservés")
        return False
    ecrire_identifiants(analyser_identifiants(bloc), chemin)
    return True


# --- 2. Buckets du lab ---

def trouver_buckets(s3, entree_actuelle=S3_ENTREE, sortie_actuelle=S3_SORTIE):
    """Retourne (bucket d'entrée, bucket de sortie) parmi les buckets du compte.

    Les buckets déjà inscrits dans .env gardent la priorité s'ils existent encore ;
    sinon on prend ceux que le lab a créés pour la session.
    """
    try:
        noms = [bucket["Name"] for bucket in s3.list_buckets().get("Buckets", [])]
    except ClientError as erreur:
        # Certains labs interdisent de lister les buckets (ListAllMyBuckets) : on vérifie alors ceux du .env
        if erreur.response["Error"]["Code"] not in ("AccessDenied", "AccessDeniedException"):
            raise
        log.warning("S3 : le lab interdit de lister les buckets, vérification des noms inscrits dans .env")
        return verifier_buckets_env(s3, entree_actuelle, sortie_actuelle)

    def choisir(actuel, motif, role):
        if actuel in noms:
            return actuel
        candidats = sorted(nom for nom in noms if motif.match(nom))
        if not candidats:
            raise ErreurDemarrage(f"aucun bucket {role} trouvé dans le compte ({motif.pattern}...) : "
                                  "le lab est-il bien démarré ?")
        if len(candidats) > 1:
            log.warning("S3 : plusieurs buckets %s possibles, %s retenu", role, candidats[0])
        return candidats[0]

    return choisir(entree_actuelle, MOTIF_ENTREE, "d'entrée"), choisir(sortie_actuelle, MOTIF_SORTIE, "de sortie")


def mettre_a_jour_env(valeurs, chemin=FICHIER_ENV):
    """Remplace (ou ajoute) les variables données dans .env, sans toucher aux autres lignes.

    Retourne True si le fichier a changé.
    """
    lignes = chemin.read_text(encoding="utf-8").splitlines() if chemin.exists() else []
    restantes = dict(valeurs)
    nouvelles = []
    for ligne in lignes:
        cle = ligne.split("=", 1)[0].strip()
        if "=" in ligne and not ligne.lstrip().startswith("#") and cle in restantes:
            nouvelles.append(f"{cle}={restantes.pop(cle)}")
        else:
            nouvelles.append(ligne)
    nouvelles += [f"{cle}={valeur}" for cle, valeur in restantes.items()]

    if nouvelles == lignes:
        return False
    chemin.write_text("\n".join(nouvelles) + "\n", encoding="utf-8")
    log.info(".env : %s", ", ".join(f"{cle}={valeur}" for cle, valeur in valeurs.items()))
    return True


# --- 3. Athena ---

def configurer_athena(athena, bucket_sortie):
    """Dirige les résultats du groupe primary vers le bucket de sortie ; False si le lab le refuse.

    Sans ce réglage, l'éditeur de requêtes de la console garde l'ancien bucket et répond
    « Unable to verify/create output bucket ». Le pipeline, lui, n'en dépend pas.
    """
    emplacement = f"s3://{bucket_sortie}/{DOSSIER_ATHENA}/"
    try:
        athena.update_work_group(
            WorkGroup=GROUPE_ATHENA,
            ConfigurationUpdates={"ResultConfigurationUpdates": {"OutputLocation": emplacement}},
        )
    except (ClientError, BotoCoreError) as erreur:
        log.warning("Athena : réglage refusé (%s) ; dans la console : Settings > Manage > %s", erreur, emplacement)
        return False
    log.info("Athena : résultats de la console dans %s", emplacement)
    return True


# --- 4 et 5. Docker et Airflow ---

def lancer(commande, executer=subprocess.run, **options):
    """Lance une commande dans le dossier du projet ; retourne son code de sortie."""
    log.info("$ %s", " ".join(commande))
    return executer(commande, cwd=RACINE, **options).returncode


def verifier_docker(executer=subprocess.run):
    """Lève ErreurDemarrage si Docker Desktop ne répond pas."""
    if shutil.which("docker") is None:
        raise ErreurDemarrage("la commande docker est introuvable : installer Docker Desktop")
    if lancer(["docker", "info"], executer, capture_output=True) != 0:
        raise ErreurDemarrage("Docker ne répond pas : démarrer Docker Desktop, attendre qu'il soit prêt, puis relancer")


def demarrer_services(recreer_airflow, executer=subprocess.run):
    """Démarre tous les services ; recrée Airflow pour qu'il relise un .env modifié."""
    if lancer(["docker", "compose", "--profile", "airflow", "up", "-d", "--wait"], executer) != 0:
        raise ErreurDemarrage("docker compose n'a pas pu démarrer les services : voir les messages ci-dessus")
    if recreer_airflow:
        commande = ["docker", "compose", "--profile", "airflow", "up", "-d", "--wait",
                    "--force-recreate", "--no-deps", "airflow"]
        if lancer(commande, executer) != 0:
            raise ErreurDemarrage("Airflow n'a pas pu être recréé : voir les messages ci-dessus")


def airflow(arguments, executer=subprocess.run, essais=ESSAIS_AIRFLOW, pause=PAUSE_ESSAIS_SECONDES,
            attendre=time.sleep):
    """Lance une commande airflow dans le conteneur, en réessayant le temps qu'Airflow soit prêt."""
    commande = ["docker", "exec", CONTENEUR_AIRFLOW, "airflow"] + arguments
    for essai in range(1, essais + 1):
        if lancer(commande, executer, capture_output=True) == 0:
            return
        if essai < essais:
            log.info("Airflow pas encore prêt, nouvel essai dans %s s (%s/%s)", pause, essai, essais)
            attendre(pause)
    raise ErreurDemarrage(f"Airflow ne répond pas à « airflow {' '.join(arguments)} » : "
                          f"voir docker logs {CONTENEUR_AIRFLOW}")


def declencher_dag(executer=subprocess.run, **options):
    """Active le DAG (il peut être en pause) puis lance une exécution."""
    airflow(["dags", "unpause", DAG], executer, **options)
    airflow(["dags", "trigger", DAG], executer, **options)
    log.info("Airflow : DAG %s déclenché", DAG)


def verifier_buckets_env(s3, entree, sortie):
    """Vérifie que les buckets inscrits dans .env existent encore ; sinon, dit quoi corriger."""
    for nom in (entree, sortie):
        try:
            s3.head_bucket(Bucket=nom)
        except ClientError as erreur:
            code = str(erreur.response.get("Error", {}).get("Code", ""))
            if code in ("404", "NoSuchBucket", "NotFound"):
                raise ErreurDemarrage(
                    f"le bucket {nom} n'existe plus (session du lab terminée ?). Copie les noms affichés dans la "
                    "console S3 (data-science-bucket--… et glue-…-bucket--…) dans S3_ENTREE et S3_SORTIE "
                    "du fichier .env, puis relance"
                ) from erreur
            if code in ("ExpiredToken", "ExpiredTokenException", "InvalidToken", "InvalidAccessKeyId",
                        "SignatureDoesNotMatch", "400"):
                raise ErreurDemarrage(
                    "les identifiants AWS ont expiré. Dans le Learner Lab : Start Lab, AWS Details > AWS CLI > Show, "
                    "puis relance demarrer et colle le nouveau bloc [default]"
                ) from erreur
            if code in ("403", "AccessDenied", "Forbidden"):
                # Le lab peut aussi refuser HeadBucket : on garde le nom du .env sans pouvoir le vérifier
                log.warning("S3 : impossible de vérifier %s (accès refusé), nom du .env gardé", nom)
                continue
            raise ErreurDemarrage(f"vérification du bucket {nom} impossible ({code})") from erreur
    log.info("S3 : buckets du .env conservés (%s, %s)", entree, sortie)
    return entree, sortie


# --- Enchaînement ---

def main(lire=input):
    """Enchaîne les cinq étapes ; retourne 0 si tout est lancé, 1 sinon."""
    try:
        demander_identifiants(lire)

        s3 = boto3.client("s3", region_name=AWS_REGION)
        try:
            entree, sortie = trouver_buckets(s3)
        except (ClientError, BotoCoreError) as erreur:
            raise ErreurDemarrage(f"AWS refuse la connexion ({erreur}) ; piste : "
                                  f"{piste_pour_erreur_aws(erreur)}") from erreur
        env_modifie = mettre_a_jour_env({"S3_ENTREE": entree, "S3_SORTIE": sortie})

        configurer_athena(boto3.client("athena", region_name=AWS_REGION), sortie)

        verifier_docker()
        demarrer_services(recreer_airflow=env_modifie)
        declencher_dag()
    except ErreurDemarrage as erreur:
        log.error("Démarrage interrompu : %s", erreur)
        return 1

    print(f"\nTout est lancé. Suivre l'exécution : {URL_AIRFLOW}")
    webbrowser.open(URL_AIRFLOW)
    return 0
