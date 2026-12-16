from datetime import datetime
from pathlib import Path

import pandas as pd
import pytest

from src import pipeline
from src.collecte.erreurs import ErreurCollecte
from src.commun.modele import Centrale
from src.pipeline import collecter, main
from src.stockage.fichiers import sauvegarder_json


def panne():
    raise ErreurCollecte("Source indisponible")


# --- collecter ---

def test_collecter_sauvegarde_le_brut_et_retourne_les_donnees(tmp_path):
    donnees = collecter("Test", lambda: {"valeur": 1}, "test", dossier=tmp_path)

    assert donnees == {"valeur": 1}
    assert len(list(tmp_path.glob("test_*.json"))) == 1


def test_collecter_utilise_le_dernier_brut_en_cas_de_panne(tmp_path, caplog):
    sauvegarder_json({"ancien": True}, tmp_path, "test", datetime(2026, 12, 13, 18, 0))

    donnees = collecter("Test", panne, "test", dossier=tmp_path)

    assert donnees == {"ancien": True}
    assert "Test indisponible" in caplog.text


def test_collecter_note_la_provenance_de_chaque_source(tmp_path):
    sauvegarder_json({"ancien": True}, tmp_path, "secours", datetime(2026, 12, 13, 18, 0))
    provenances = {}

    collecter("Directe", lambda: {"valeur": 1}, "directe", dossier=tmp_path, provenances=provenances)
    collecter("Secours", panne, "secours", dossier=tmp_path, provenances=provenances)

    assert provenances == {"Directe": "en direct", "Secours": "secours : secours_20261213_1800.json"}


def test_collecter_relance_l_erreur_sans_fichier_de_secours(tmp_path):
    with pytest.raises(ErreurCollecte, match="indisponible"):
        collecter("Test", panne, "test", dossier=tmp_path)


# --- main ---

def test_main_retourne_1_et_journalise_si_le_pipeline_echoue(monkeypatch, caplog):
    monkeypatch.setattr(pipeline, "configurer_journal", lambda **_: None)
    monkeypatch.setattr(pipeline, "executer", lambda bilan: panne())

    assert main() == 1
    assert "Pipeline arrêté" in caplog.text


def test_main_retourne_0_si_tout_va_bien(monkeypatch):
    monkeypatch.setattr(pipeline, "configurer_journal", lambda **_: None)
    monkeypatch.setattr(pipeline, "executer", lambda bilan: (pd.DataFrame(), Path("observatoire_test.csv"), []))
    monkeypatch.setattr(pipeline, "generer_graphiques", lambda df: [])

    assert main() == 0


def test_main_reussit_meme_si_les_graphiques_echouent(monkeypatch, caplog):
    def graphiques_en_panne(df):
        raise ValueError("matplotlib en panne")

    monkeypatch.setattr(pipeline, "configurer_journal", lambda **_: None)
    monkeypatch.setattr(pipeline, "executer", lambda bilan: (pd.DataFrame(), Path("observatoire_test.csv"), []))
    monkeypatch.setattr(pipeline, "generer_graphiques", graphiques_en_panne)

    assert main() == 0
    assert "Graphiques non générés" in caplog.text


# --- telecharger_centrales ---

def test_telecharger_centrales_serialise_les_objets_en_dictionnaires(monkeypatch):
    monkeypatch.setattr(pipeline, "telecharger_page", lambda: "<html>")
    monkeypatch.setattr(pipeline, "extraire_centrales", lambda html: [Centrale(nom="Beauharnois", puissance_mw=1903.0)])

    assert pipeline.telecharger_centrales() == [
        {"nom": "Beauharnois", "puissance_mw": 1903.0, "type": "", "mise_en_service": "", "region": ""}
    ]


# --- affichage des étapes ---

@pytest.mark.parametrize("nombre, attendu", [(0, "trou"), (1, "trou"), (2, "trous")])
def test_accorder_accorde_a_partir_de_deux(nombre, attendu):
    assert pipeline.accorder(nombre, "trou", "trous") == attendu


def test_compter_trous_horaires_compte_les_ecarts_de_plus_d_une_heure():
    dates = pd.to_datetime(["2026-12-11 10:00", "2026-12-11 11:00", "2026-12-13 00:00", "2026-12-13 01:00"])

    assert pipeline.compter_trous_horaires(pd.DataFrame({"date": dates})) == 1
