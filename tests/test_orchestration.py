import json
from datetime import datetime
from pathlib import Path

import pandas as pd
import pytest
from botocore.exceptions import ClientError

from src.orchestration import etapes
from src.orchestration.etapes import ErreurEtape
from src.modele import Centrale
from src.stockage import sauvegarder_csv, sauvegarder_json


FICHIER_REEL = Path(__file__).parent / "donnees" / "demande_reelle.json"
CENTRALES = [{"nom": "Beauharnois", "puissance_mw": 1903.0, "type": "", "mise_en_service": "", "region": ""}]


@pytest.fixture
def consolide(tmp_path):
    """Un petit CSV consolidé, écrit comme le fait le pipeline (avec BOM)."""
    df = pd.DataFrame({
        "date": pd.to_datetime(["2026-12-14 08:00", "2026-12-14 09:00"]),
        "demande_mw": [26740, 26120],
        "heure": [8, 9],
    })
    return sauvegarder_csv(df, tmp_path, "observatoire", datetime(2026, 12, 14, 18, 15))


class FauxSession:
    def __init__(self, identifiants):
        self.identifiants = identifiants

    def get_credentials(self):
        return self.identifiants


# --- Lecture des zones de fichiers ---

def test_lire_dernier_brut_prend_le_plus_recent(tmp_path):
    sauvegarder_json({"version": 1}, tmp_path, "meteo", datetime(2026, 12, 14, 10, 0))
    sauvegarder_json({"version": 2}, tmp_path, "meteo", datetime(2026, 12, 14, 18, 0))

    assert etapes.lire_dernier_brut("meteo", tmp_path) == {"version": 2}


def test_lire_dernier_brut_echoue_sans_fichier(tmp_path):
    with pytest.raises(ErreurEtape, match="aucun fichier brut meteo"):
        etapes.lire_dernier_brut("meteo", tmp_path)


def test_lire_centrales_deserialise_en_objets(tmp_path):
    sauvegarder_json(CENTRALES, tmp_path, "centrales", datetime(2026, 12, 14, 18, 0))

    assert etapes.lire_centrales(tmp_path) == [Centrale(nom="Beauharnois", puissance_mw=1903.0)]


def test_lire_consolide_redonne_des_dates(consolide):
    df = etapes.lire_consolide(consolide)

    assert pd.api.types.is_datetime64_any_dtype(df["date"])
    assert list(df.columns) == ["date", "demande_mw", "heure"]


# --- extraire et transformer ---

def test_extraire_appelle_l_extraction_du_pipeline(monkeypatch):
    appels = []
    monkeypatch.setattr(etapes.pipeline, "extraire", lambda: appels.append("extraire"))

    etapes.extraire()

    assert appels == ["extraire"]


def test_transformer_retourne_le_chemin_du_csv_en_texte(monkeypatch):
    monkeypatch.setattr(etapes, "lire_dernier_brut", lambda prefixe: {"source": prefixe})
    monkeypatch.setattr(etapes, "lire_centrales", lambda: [])
    recu = {}

    def transformer(meteo_brute, centrales):
        recu["meteo"] = meteo_brute
        return pd.DataFrame(), Path("data/processed/observatoire_20261214_1815.csv")

    monkeypatch.setattr(etapes.pipeline, "transformer", transformer)

    chemin = etapes.transformer()

    assert isinstance(chemin, str)  # un XCom doit rester un type simple
    assert chemin.endswith("observatoire_20261214_1815.csv")
    assert recu["meteo"] == {"source": "meteo"}


# --- diffuser et consommer (Kafka) ---

def test_diffuser_est_saute_sans_kafka(monkeypatch):
    monkeypatch.setattr(etapes, "KAFKA_SERVEURS", "")

    assert etapes.diffuser() is False


def test_diffuser_publie_les_mesures_du_dernier_brut(monkeypatch):
    monkeypatch.setattr(etapes, "KAFKA_SERVEURS", "localhost:9092")
    monkeypatch.setattr(etapes, "lire_dernier_brut", lambda prefixe: json.loads(FICHIER_REEL.read_text("utf-8")))
    monkeypatch.setattr(etapes, "diffuser_demande", lambda mesures: len(mesures))

    assert etapes.diffuser() is True


def test_diffuser_echoue_si_kafka_n_a_pas_tout_recu(monkeypatch):
    monkeypatch.setattr(etapes, "KAFKA_SERVEURS", "localhost:9092")
    monkeypatch.setattr(etapes, "lire_dernier_brut", lambda prefixe: json.loads(FICHIER_REEL.read_text("utf-8")))
    monkeypatch.setattr(etapes, "diffuser_demande", lambda mesures: 0)

    with pytest.raises(ErreurEtape, match="0 mesures publiées"):
        etapes.diffuser()


def test_consommer_est_saute_sans_kafka(monkeypatch):
    monkeypatch.setattr(etapes, "KAFKA_SERVEURS", "")

    assert etapes.consommer() is False


@pytest.mark.parametrize("code, attendu", [(0, True), (1, None)])
def test_consommer_suit_le_code_de_sortie_du_consommateur(monkeypatch, code, attendu):
    monkeypatch.setattr(etapes, "KAFKA_SERVEURS", "localhost:9092")
    monkeypatch.setattr(etapes.consommateur, "main", lambda: code)

    if attendu is None:
        with pytest.raises(ErreurEtape, match="consommation impossible"):
            etapes.consommer()
    else:
        assert etapes.consommer() is attendu


# --- charger et dessiner ---

def test_charger_relit_le_csv_et_les_centrales(monkeypatch, consolide):
    monkeypatch.setattr(etapes, "lire_centrales", lambda: [Centrale(nom="Beauharnois", puissance_mw=1903.0)])
    recu = {}

    def persister(df, centrales):
        recu["df"], recu["centrales"] = df, centrales

    monkeypatch.setattr(etapes, "persister", persister)

    etapes.charger(str(consolide))

    assert len(recu["df"]) == 2
    assert pd.api.types.is_datetime64_any_dtype(recu["df"]["date"])
    assert recu["centrales"][0].nom == "Beauharnois"


def test_dessiner_retourne_les_chemins_en_texte(monkeypatch, consolide):
    monkeypatch.setattr(etapes, "generer_graphiques", lambda df: [Path("docs/captures/profil-horaire.png")])

    assert etapes.dessiner(str(consolide)) == [str(Path("docs/captures/profil-horaire.png"))]


# --- publier_aws ---

def test_publier_aws_est_saute_sans_identifiants(monkeypatch, consolide):
    monkeypatch.setattr(etapes.boto3, "Session", lambda: FauxSession(None))

    assert etapes.publier_aws(str(consolide)) is False


def test_publier_aws_lance_l_etl(monkeypatch, consolide):
    monkeypatch.setattr(etapes.boto3, "Session", lambda: FauxSession("identifiants"))
    monkeypatch.setattr(etapes.boto3, "client", lambda service, region_name: service)
    recu = {}

    def executer(chemin, s3, glue, athena):
        recu.update(chemin=chemin, clients=(s3, glue, athena))

    monkeypatch.setattr(etapes.etl_aws, "executer", executer)

    assert etapes.publier_aws(str(consolide)) is True
    assert recu["chemin"] == consolide
    assert recu["clients"] == ("s3", "glue", "athena")


def test_publier_aws_donne_une_piste_en_cas_d_erreur(monkeypatch, consolide):
    monkeypatch.setattr(etapes.boto3, "Session", lambda: FauxSession("identifiants"))
    monkeypatch.setattr(etapes.boto3, "client", lambda service, region_name: service)

    def jeton_expire(*args):
        raise ClientError({"Error": {"Code": "ExpiredToken", "Message": "expired"}}, "PutObject")

    monkeypatch.setattr(etapes.etl_aws, "executer", jeton_expire)

    with pytest.raises(ErreurEtape, match="piste"):
        etapes.publier_aws(str(consolide))


# --- Le DAG (seulement si Airflow est installé, comme dans le conteneur Airflow) ---

def test_le_dag_enchaine_les_taches_dans_le_bon_ordre():
    pytest.importorskip("airflow")
    from src.orchestration.dag_observatoire import dag_observatoire as dag

    suivantes = {tache.task_id: sorted(tache.downstream_task_ids) for tache in dag.tasks}

    assert suivantes == {
        "extraire": ["diffuser", "transformer"],
        "diffuser": ["consommer"],
        "consommer": [],
        "transformer": ["charger", "dessiner", "publier_aws"],
        "charger": [],
        "dessiner": [],
        "publier_aws": [],
    }
    assert dag.get_task("publier_aws").retries == 0
    assert dag.get_task("extraire").retries == 2
    assert dag.catchup is False and dag.max_active_runs == 1
