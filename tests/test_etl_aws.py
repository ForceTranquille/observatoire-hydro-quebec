import boto3
import pandas as pd
import pytest
from botocore.exceptions import ClientError, NoCredentialsError
from moto import mock_aws

from src.cloud import etl_aws
from src.cloud.etl_aws import (
    CLE_DONNEES,
    CLE_RESULTAT,
    ErreurAWS,
    creer_bucket,
    deposer_csv,
    executer_etl_aws,
    interroger_athena,
    lancer_crawler,
    preparer_crawler,
)


# Les mêmes noms que le module : ceux du .env sur un poste configuré, les valeurs par défaut en CI
ENTREE, SORTIE = etl_aws.S3_ENTREE, etl_aws.S3_SORTIE


@pytest.fixture
def s3():
    """Un faux S3 en mémoire (moto) : aucune requête ne part vers AWS."""
    with mock_aws():
        yield boto3.client("s3", region_name="us-east-1")


@pytest.fixture
def glue():
    with mock_aws():
        yield boto3.client("glue", region_name="us-east-1")


@pytest.fixture
def csv_consolide(tmp_path):
    """Un petit CSV consolidé, avec le BOM qu'écrit sauvegarder_csv pour Excel."""
    chemin = tmp_path / "observatoire_20261214_1534.csv"
    pd.DataFrame({
        "date": ["2026-12-10 00:00:00", "2026-12-10 01:00:00"],
        "demande_mw": [23729, 23488],
        "heure": [0, 1],
    }).to_csv(chemin, index=False, encoding="utf-8-sig")
    return chemin


class FauxGlue:
    """Imite un crawler qui passe par plusieurs états avant d'être prêt."""

    class exceptions:
        AlreadyExistsException = type("AlreadyExistsException", (Exception,), {})

    def __init__(self, etats, dernier_statut="SUCCEEDED"):
        self.etats = list(etats)
        self.dernier_statut = dernier_statut
        self.lancements = 0

    def start_crawler(self, Name):
        self.lancements += 1

    def get_crawler(self, Name):
        etat = self.etats.pop(0) if len(self.etats) > 1 else self.etats[0]
        return {"Crawler": {"State": etat, "LastCrawl": {"Status": self.dernier_statut, "ErrorMessage": "accès refusé"}}}

    def create_database(self, DatabaseInput):
        pass

    def create_crawler(self, **kwargs):
        pass


class FauxAthena:
    """Imite Athena : une requête qui passe par QUEUED, RUNNING puis un état final."""

    def __init__(self, etats, lignes=None):
        self.etats = list(etats)
        self.lignes = lignes or []
        self.requete = None

    def start_query_execution(self, QueryString, QueryExecutionContext, ResultConfiguration):
        self.requete = QueryString
        self.sortie = ResultConfiguration["OutputLocation"]
        return {"QueryExecutionId": "abc-123"}

    def get_query_execution(self, QueryExecutionId):
        etat = self.etats.pop(0) if len(self.etats) > 1 else self.etats[0]
        return {"QueryExecution": {"Status": {"State": etat, "StateChangeReason": "table introuvable"}}}

    def get_query_results(self, QueryExecutionId):
        return {"ResultSet": {"Rows": [{"Data": [{"VarCharValue": v} for v in ligne]} for ligne in self.lignes]}}


def sans_attente(secondes):
    pass


# --- S3 ---

def test_creer_bucket_deux_fois_ne_plante_pas(s3):
    creer_bucket(s3, ENTREE)
    creer_bucket(s3, ENTREE)

    assert [b["Name"] for b in s3.list_buckets()["Buckets"]] == [ENTREE]


def test_deposer_csv_retire_le_bom_pour_athena(s3, csv_consolide):
    creer_bucket(s3, ENTREE)

    cle = deposer_csv(s3, csv_consolide, ENTREE)

    contenu = s3.get_object(Bucket=ENTREE, Key=cle)["Body"].read()
    assert cle == "input/demande_horaire/observatoire.csv"
    assert contenu.startswith(b"date,demande_mw,heure")


def test_deposer_csv_remplace_le_depot_precedent(s3, csv_consolide):
    creer_bucket(s3, ENTREE)

    deposer_csv(s3, csv_consolide, ENTREE)
    deposer_csv(s3, csv_consolide, ENTREE)

    assert s3.list_objects_v2(Bucket=ENTREE)["KeyCount"] == 1


def test_creer_bucket_utilise_un_bucket_cree_dans_la_console(s3, monkeypatch):
    s3.create_bucket(Bucket=ENTREE)

    def creation_interdite(**kwargs):
        raise AssertionError("create_bucket ne doit pas être appelé")

    monkeypatch.setattr(s3, "create_bucket", creation_interdite)

    creer_bucket(s3, ENTREE)


def erreur_aws(code, message="test"):
    return ClientError({"Error": {"Code": code, "Message": message}}, "CreateBucket")


@pytest.mark.parametrize("code, piste", [
    ("ExpiredToken", "session Learner Lab est expirée"),
    ("400", "session Learner Lab est expirée"),  # jeton expiré vu par head_bucket
    ("AccessDenied", "créer les buckets dans la console S3"),
    ("BucketAlreadyExists", "changer S3_ENTREE"),
])
def test_piste_pour_erreur_aws_donne_une_piste_selon_l_erreur(code, piste):
    assert piste in etl_aws.piste_pour_erreur_aws(erreur_aws(code))


def test_piste_pour_erreur_aws_reconnait_un_role_glue_refuse():
    erreur = erreur_aws("AccessDeniedException", "is not authorized to perform: iam:PassRole on resource: role/LabRole")

    assert "GLUE_ROLE" in etl_aws.piste_pour_erreur_aws(erreur)


# --- Glue ---

def test_preparer_robot_cree_la_base_et_le_crawler(glue):
    preparer_crawler(glue, ENTREE, "observatoire_test", "robot-test", "LabRole")
    preparer_crawler(glue, ENTREE, "observatoire_test", "robot-test", "LabRole")

    robot = glue.get_crawler(Name="robot-test")["Crawler"]
    assert robot["DatabaseName"] == "observatoire_test"
    assert robot["Targets"]["S3Targets"][0]["Path"] == f"s3://{ENTREE}/input/demande_horaire/"


def test_lancer_robot_attend_qu_il_soit_pret():
    faux = FauxGlue(["RUNNING", "RUNNING", "STOPPING", "READY"])

    lancer_crawler(faux, "robot-test", attendre=sans_attente)

    assert faux.lancements == 1


def test_lancer_robot_signale_un_echec():
    with pytest.raises(ErreurAWS, match="accès refusé"):
        lancer_crawler(FauxGlue(["READY"], dernier_statut="FAILED"), "robot-test", attendre=sans_attente)


def test_lancer_robot_abandonne_apres_le_delai():
    with pytest.raises(ErreurAWS, match="n'a pas fini"):
        lancer_crawler(FauxGlue(["RUNNING"]), "robot-test", attendre=sans_attente, delai_max=30)


# --- Athena ---

def test_interroger_athena_retourne_un_dataframe():
    faux = FauxAthena(
        ["QUEUED", "RUNNING", "SUCCEEDED"],
        [["heure", "demande_moyenne"], ["0", "23127.0"], ["8", "26740.0"]],
    )

    identifiant, resultat = interroger_athena(faux, "SELECT 1", "base", SORTIE, attendre=sans_attente)

    assert identifiant == "abc-123"
    assert list(resultat.columns) == ["heure", "demande_moyenne"]
    assert resultat["demande_moyenne"].tolist() == ["23127.0", "26740.0"]
    assert faux.sortie == f"s3://{SORTIE}/output/athena/"


def test_interroger_athena_signale_une_requete_en_echec():
    with pytest.raises(ErreurAWS, match="table introuvable"):
        interroger_athena(FauxAthena(["RUNNING", "FAILED"]), "SELECT 1", "base", SORTIE, attendre=sans_attente)


# --- de bout en bout ---

def test_executer_etl_aws_enchaine_les_trois_etapes(s3, csv_consolide, monkeypatch):
    monkeypatch.setattr(etl_aws, "preparer_crawler", lambda glue: None)
    athena = FauxAthena(["SUCCEEDED"], [["heure", "demande_moyenne"], ["8", "26740.0"]])

    # Athena écrit son résultat dans le bucket de sortie : on l'imite pour que la copie fonctionne
    def interroger(athena, requete, attendre):
        s3.put_object(Bucket=SORTIE, Key="output/athena/abc-123.csv", Body=b"heure,demande_moyenne\n8,26740.0\n")
        return "abc-123", pd.DataFrame({"heure": ["8"], "demande_moyenne": ["26740.0"]})

    monkeypatch.setattr(etl_aws, "interroger_athena", interroger)

    resultat = executer_etl_aws(csv_consolide, s3, FauxGlue(["READY"]), athena, attendre=sans_attente)

    assert resultat["demande_moyenne"].tolist() == ["26740.0"]
    assert s3.list_objects_v2(Bucket=ENTREE)["Contents"][0]["Key"] == CLE_DONNEES
    assert s3.get_object(Bucket=SORTIE, Key=CLE_RESULTAT)["Body"].read().startswith(b"heure")
    assert CLE_RESULTAT == "output/resultats/profil_horaire.csv"


def test_main_sans_csv_retourne_1(tmp_path, monkeypatch, caplog):
    monkeypatch.setattr(etl_aws, "DOSSIER_PROCESSED", tmp_path)

    assert etl_aws.main() == 1
    assert "aucun CSV" in caplog.text


def test_main_sans_identifiants_aws_retourne_1(csv_consolide, monkeypatch, caplog):
    def sans_identifiants(*args, **kwargs):
        raise NoCredentialsError()

    monkeypatch.setattr(etl_aws, "DOSSIER_PROCESSED", csv_consolide.parent)
    monkeypatch.setattr(etl_aws, "executer_etl_aws", sans_identifiants)

    assert etl_aws.main() == 1
    assert "vérifier la session Learner Lab" in caplog.text
