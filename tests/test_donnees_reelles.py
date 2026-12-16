from pathlib import Path

import pandas as pd
import pytest

from src.stockage.fichiers import lire_json
from src.traitement.transformation import ajouter_colonnes_calendrier, extraire_mesures, vers_dataframe


FICHIER_REEL = Path(__file__).parent / "donnees" / "demande_reelle.json"


@pytest.fixture(scope="module")
def donnees_reelles():
    """Un vrai fichier d'Hydro-Québec, copié une fois dans le projet."""
    return lire_json(FICHIER_REEL)


def test_le_fichier_reel_a_la_structure_attendue(donnees_reelles):
    assert "details" in donnees_reelles
    assert "nbDateAvecData" in donnees_reelles
    assert len(donnees_reelles["details"]) > 0


def test_nombre_de_mesures_conforme_a_hydro_quebec(donnees_reelles):
    mesures = extraire_mesures(donnees_reelles)

    assert len(mesures) == donnees_reelles["nbDateAvecData"]


def test_aucune_valeur_manquante_apres_transformation(donnees_reelles):
    df = vers_dataframe(extraire_mesures(donnees_reelles))

    assert not df.isna().any().any()


def test_mesures_espacees_de_15_minutes(donnees_reelles):
    df = vers_dataframe(extraire_mesures(donnees_reelles))

    ecarts = df["date"].diff().dropna()
    assert (ecarts == pd.Timedelta(minutes=15)).all()


def test_demande_dans_une_plage_realiste(donnees_reelles):
    df = vers_dataframe(extraire_mesures(donnees_reelles))

    assert df["demande_mw"].between(10_000, 45_000).all()


def test_chaque_ligne_enrichie_a_un_jour_et_une_heure(donnees_reelles):
    df = ajouter_colonnes_calendrier(vers_dataframe(extraire_mesures(donnees_reelles)))

    assert df["heure"].between(0, 23).all()
    assert df["jour_semaine"].notna().all()