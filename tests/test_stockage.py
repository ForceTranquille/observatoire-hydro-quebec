import logging
from datetime import datetime

from src.stockage import formater_date_fichier, lire_json, sauvegarder_json


MOMENT_FIXE = datetime(2026, 12, 11, 0, 50)
DONNEES = {"source": "Hydro-Québec", "details": [{"demandeTotal": 24015.0}]}


def test_formater_date_fichier_au_bon_format():
    assert formater_date_fichier(MOMENT_FIXE) == "20261211_0050"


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