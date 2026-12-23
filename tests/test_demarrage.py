import subprocess

import boto3
import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from src import demarrage
from src.demarrage import (
    ErreurDemarrage,
    airflow,
    analyser_identifiants,
    configurer_athena,
    declencher_dag,
    demander_identifiants,
    demarrer_services,
    ecrire_identifiants,
    lire_bloc_colle,
    mettre_a_jour_env,
    trouver_buckets,
)


# Valeurs inventées, au format de celles du Learner Lab
BLOC_LAB = """[default]
aws_access_key_id=ASIAFAUSSECLE0000000
aws_secret_access_key=fauxSecret/abc+def
aws_session_token=FauxJeton//base64=="""


def saisies(*lignes):
    """Imite input() : rend les lignes une à une."""
    reste = iter(lignes)
    return lambda: next(reste)


class FauxExecuteur:
    """Imite subprocess.run : note les commandes et rend les codes de sortie prévus, dans l'ordre."""

    def __init__(self, codes=None):
        self.codes = list(codes or [])
        self.commandes = []

    def __call__(self, commande, **options):
        self.commandes.append(commande)
        code = self.codes.pop(0) if self.codes else 0
        return subprocess.CompletedProcess(commande, code)


# --- Identifiants ---

def test_le_bloc_colle_s_arrete_a_la_ligne_vide():
    assert lire_bloc_colle(saisies("[default]", "  a=1  ", "", "ignorée")) == "[default]\na=1"


def test_la_fin_de_saisie_termine_le_bloc():
    def lire():
        raise EOFError
    assert lire_bloc_colle(lire) == ""


def test_entree_tout_de_suite_ne_rend_rien():
    assert lire_bloc_colle(saisies("")) == ""


def test_le_bloc_du_lab_donne_les_trois_valeurs():
    identifiants = analyser_identifiants(BLOC_LAB)
    assert identifiants["aws_session_token"] == "FauxJeton//base64=="
    assert set(identifiants) == set(demarrage.CLES_IDENTIFIANTS)


def test_le_bloc_sans_en_tete_est_accepte():
    sans_en_tete = BLOC_LAB.split("\n", 1)[1]
    assert analyser_identifiants(sans_en_tete)["aws_access_key_id"] == "ASIAFAUSSECLE0000000"


def test_un_bloc_incomplet_est_refuse_sans_montrer_les_valeurs():
    with pytest.raises(ErreurDemarrage, match="aws_session_token") as erreur:
        analyser_identifiants("aws_access_key_id=ASIA\naws_secret_access_key=secret-a-cacher")
    assert "secret-a-cacher" not in str(erreur.value)


def test_un_bloc_colle_deux_fois_est_refuse():
    with pytest.raises(ErreurDemarrage, match="format"):
        analyser_identifiants(BLOC_LAB + "\n" + BLOC_LAB.split("\n", 1)[1])


def test_les_identifiants_remplacent_l_ancien_fichier_garde_en_bak(tmp_path):
    chemin = tmp_path / ".aws" / "credentials"
    chemin.parent.mkdir()
    chemin.write_text("[default]\naws_access_key_id=ANCIENNE\n", encoding="utf-8")

    ecrire_identifiants(analyser_identifiants(BLOC_LAB), chemin)

    assert "ASIAFAUSSECLE0000000" in chemin.read_text(encoding="utf-8")
    assert "ANCIENNE" in (tmp_path / ".aws" / "credentials.bak").read_text(encoding="utf-8")


def test_sans_bloc_colle_le_fichier_ne_change_pas(tmp_path, capsys):
    chemin = tmp_path / "credentials"
    assert demander_identifiants(saisies(""), chemin) is False
    assert not chemin.exists()


def test_le_bloc_colle_est_enregistre(tmp_path, capsys):
    chemin = tmp_path / "credentials"
    assert demander_identifiants(saisies(*BLOC_LAB.splitlines(), ""), chemin) is True
    assert "aws_session_token=FauxJeton//base64==" in chemin.read_text(encoding="utf-8")


# --- Buckets ---

@pytest.fixture
def s3():
    with mock_aws():
        yield boto3.client("s3", region_name="us-east-1")


def test_les_buckets_de_la_nouvelle_session_sont_trouves(s3):
    for nom in ("data-science-bucket--ee6647c0", "glue-1950-bucket--ee6647c0", "autre-bucket"):
        s3.create_bucket(Bucket=nom)

    entree, sortie = trouver_buckets(s3, "data-science-bucket--2ac21580", "glue-1950-bucket--2ac21580")

    assert (entree, sortie) == ("data-science-bucket--ee6647c0", "glue-1950-bucket--ee6647c0")


def test_les_buckets_du_env_gardent_la_priorite_s_ils_existent(s3):
    for nom in ("mon-entree", "ma-sortie", "data-science-bucket--x", "glue-1-bucket--x"):
        s3.create_bucket(Bucket=nom)

    assert trouver_buckets(s3, "mon-entree", "ma-sortie") == ("mon-entree", "ma-sortie")


def test_sans_bucket_du_lab_le_demarrage_s_arrete(s3):
    s3.create_bucket(Bucket="data-science-bucket--x")
    with pytest.raises(ErreurDemarrage, match="de sortie"):
        trouver_buckets(s3, "absent", "absent")


class S3SansListe:
    """S3 d'un lab qui interdit ListAllMyBuckets mais laisse vérifier un bucket précis."""

    def __init__(self, existants, erreur_head=None):
        self.existants = existants
        self.erreur_head = erreur_head

    def list_buckets(self):
        raise ClientError({"Error": {"Code": "AccessDenied", "Message": "explicit deny"}}, "ListBuckets")

    def head_bucket(self, Bucket):
        if self.erreur_head:
            raise ClientError({"Error": {"Code": self.erreur_head, "Message": "refus"}}, "HeadBucket")
        if Bucket not in self.existants:
            raise ClientError({"Error": {"Code": "404", "Message": "Not Found"}}, "HeadBucket")


def test_si_le_lab_interdit_de_lister_les_buckets_ceux_du_env_sont_gardes():
    s3 = S3SansListe({"data-science-bucket--e2529c00", "glue-1950-bucket--e2529c00"})

    assert trouver_buckets(s3, "data-science-bucket--e2529c00", "glue-1950-bucket--e2529c00") == (
        "data-science-bucket--e2529c00",
        "glue-1950-bucket--e2529c00",
    )


def test_si_le_lab_interdit_de_lister_un_bucket_perime_arrete_le_demarrage_avec_la_marche_a_suivre():
    s3 = S3SansListe({"glue-1950-bucket--e2529c00"})

    with pytest.raises(ErreurDemarrage, match="S3_ENTREE et S3_SORTIE"):
        trouver_buckets(s3, "data-science-bucket--99867b40", "glue-1950-bucket--e2529c00")


def test_si_le_lab_refuse_aussi_head_bucket_les_noms_du_env_sont_gardes():
    s3 = S3SansListe(set(), erreur_head="403")

    assert trouver_buckets(s3, "data-science-bucket--e2529c00", "glue-1950-bucket--e2529c00") == (
        "data-science-bucket--e2529c00",
        "glue-1950-bucket--e2529c00",
    )


def test_des_identifiants_expires_demandent_un_nouveau_bloc_default():
    s3 = S3SansListe(set(), erreur_head="ExpiredToken")

    with pytest.raises(ErreurDemarrage, match="expiré"):
        trouver_buckets(s3, "data-science-bucket--e2529c00", "glue-1950-bucket--e2529c00")


# --- .env ---

def test_le_env_ne_change_que_les_variables_donnees(tmp_path):
    env = tmp_path / ".env"
    env.write_text("# commentaire S3_ENTREE=x\nPOSTGRES_USER=moi\nS3_ENTREE=ancien\n", encoding="utf-8")

    assert mettre_a_jour_env({"S3_ENTREE": "nouveau", "S3_SORTIE": "sortie"}, env) is True

    assert env.read_text(encoding="utf-8").splitlines() == [
        "# commentaire S3_ENTREE=x", "POSTGRES_USER=moi", "S3_ENTREE=nouveau", "S3_SORTIE=sortie",
    ]


def test_le_env_deja_a_jour_n_est_pas_reecrit(tmp_path):
    env = tmp_path / ".env"
    env.write_text("S3_ENTREE=a\nS3_SORTIE=b\n", encoding="utf-8")
    assert mettre_a_jour_env({"S3_ENTREE": "a", "S3_SORTIE": "b"}, env) is False


# --- Athena ---

class FauxAthena:
    def __init__(self, erreur=None):
        self.erreur = erreur
        self.appels = []

    def update_work_group(self, **arguments):
        if self.erreur:
            raise self.erreur
        self.appels.append(arguments)


def test_athena_ecrit_ses_resultats_dans_le_bucket_de_sortie():
    athena = FauxAthena()
    assert configurer_athena(athena, "glue-1950-bucket--ee6647c0") is True
    emplacement = athena.appels[0]["ConfigurationUpdates"]["ResultConfigurationUpdates"]["OutputLocation"]
    assert emplacement == "s3://glue-1950-bucket--ee6647c0/output/athena/"


def test_athena_refuse_n_arrete_pas_le_demarrage():
    refus = ClientError({"Error": {"Code": "AccessDeniedException", "Message": "non"}}, "UpdateWorkGroup")
    assert configurer_athena(FauxAthena(refus), "sortie") is False


# --- Docker et Airflow ---

def test_airflow_n_est_recree_que_si_le_env_a_change():
    executeur = FauxExecuteur()
    demarrer_services(recreer_airflow=False, executer=executeur)
    assert len(executeur.commandes) == 1

    executeur = FauxExecuteur()
    demarrer_services(recreer_airflow=True, executer=executeur)
    assert executeur.commandes[1][-3:] == ["--force-recreate", "--no-deps", "airflow"]


def test_un_echec_de_docker_compose_arrete_le_demarrage():
    with pytest.raises(ErreurDemarrage, match="docker compose"):
        demarrer_services(recreer_airflow=False, executer=FauxExecuteur([1]))


def test_airflow_est_reessaye_le_temps_qu_il_soit_pret():
    executeur, pauses = FauxExecuteur([1, 1, 0]), []
    airflow(["dags", "unpause", "x"], executeur, essais=5, pause=10, attendre=pauses.append)
    assert len(executeur.commandes) == 3
    assert pauses == [10, 10]


def test_airflow_qui_ne_repond_jamais_arrete_le_demarrage():
    with pytest.raises(ErreurDemarrage, match="docker logs"):
        airflow(["dags", "trigger", "x"], FauxExecuteur([1, 1]), essais=2, pause=0, attendre=lambda _: None)


def test_le_dag_est_active_puis_declenche():
    executeur = FauxExecuteur()
    declencher_dag(executeur, essais=1, attendre=lambda _: None)
    assert [commande[-3:] for commande in executeur.commandes] == [
        ["dags", "unpause", demarrage.DAG], ["dags", "trigger", demarrage.DAG],
    ]
