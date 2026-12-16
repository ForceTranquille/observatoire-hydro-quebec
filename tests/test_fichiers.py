import logging
from datetime import datetime

import pandas as pd

from src.stockage.fichiers import dernier_fichier, formater_date_fichier, lire_json, sauvegarder_csv, sauvegarder_json


MOMENT_FIXE = datetime(2026, 12, 11, 0, 50)
DONNEES = {"source": "Hydro-Québec", "details": [{"demandeTotal": 24015.0}]}


# --- formater_date_fichier ---

def test_formater_date_fichier_au_bon_format():
    assert formater_date_fichier(MOMENT_FIXE) == "20261211_0050"


# --- sauvegarder_json et lire_json ---

def test_nom_du_fichier_contient_prefixe_et_date(tmp_path):
    chemin = sauvegarder_json(DONNEES, tmp_path, "demande", MOMENT_FIXE)

    assert chemin.name == "demande_20261211_0050.json"
    assert chemin.exists()


def test_cree_le_dossier_s_il_n_existe_pas(tmp_path):
    dossier = tmp_path / "data" / "raw"

    sauvegarder_json(DONNEES, dossier, "demande", MOMENT_FIXE)

    assert dossier.is_dir()


def test_les_donnees_relues_sont_identiques(tmp_path):
    chemin = sauvegarder_json(DONNEES, tmp_path, "demande", MOMENT_FIXE)

    assert lire_json(chemin) == DONNEES


def test_les_accents_sont_conserves(tmp_path):
    chemin = sauvegarder_json(DONNEES, tmp_path, "demande", MOMENT_FIXE)

    contenu = chemin.read_text(encoding="utf-8")
    assert "Hydro-Québec" in contenu


def test_journalise_le_nom_du_fichier(tmp_path, caplog):
    caplog.set_level(logging.INFO)

    sauvegarder_json(DONNEES, tmp_path, "demande", MOMENT_FIXE)

    assert "demande_20261211_0050.json" in caplog.text


# --- sauvegarder_csv ---

def test_sauvegarder_csv_nom_et_contenu(tmp_path):
    df = pd.DataFrame({"jour_semaine": ["jeudi", "vendredi"], "demande_mw": [28300, 27638]})

    chemin = sauvegarder_csv(df, tmp_path, "observatoire", MOMENT_FIXE)

    assert chemin.name == "observatoire_20261211_0050.csv"
    assert pd.read_csv(chemin, encoding="utf-8-sig").equals(df)


def test_sauvegarder_csv_conserve_les_accents(tmp_path):
    df = pd.DataFrame({"ville": ["Montréal"]})

    chemin = sauvegarder_csv(df, tmp_path, "test", MOMENT_FIXE)

    assert "Montréal" in chemin.read_text(encoding="utf-8-sig")


# --- dernier_fichier ---

def test_dernier_fichier_retourne_le_plus_recent(tmp_path):
    sauvegarder_json({}, tmp_path, "meteo", datetime(2026, 12, 11, 8, 0))
    sauvegarder_json({}, tmp_path, "meteo", datetime(2026, 12, 14, 10, 0))
    sauvegarder_json({}, tmp_path, "demande", datetime(2026, 12, 15, 9, 0))

    assert dernier_fichier(tmp_path, "meteo").name == "meteo_20261214_1000.json"


def test_dernier_fichier_retourne_none_si_aucun(tmp_path):
    assert dernier_fichier(tmp_path, "meteo") is None


def test_dernier_fichier_accepte_une_autre_extension(tmp_path):
    (tmp_path / "observatoire_20261214_1000.csv").write_text("a")
    (tmp_path / "observatoire_20261214_1500.csv").write_text("b")
    (tmp_path / "observatoire_20261214_1600.json").write_text("c")

    assert dernier_fichier(tmp_path, "observatoire", extension="csv").name == "observatoire_20261214_1500.csv"

