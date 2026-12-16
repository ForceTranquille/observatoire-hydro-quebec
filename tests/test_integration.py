import pytest

from src.collecte.api_demande import telecharger_demande
from src.traitement.transformation import extraire_mesures, vers_dataframe


pytestmark = pytest.mark.integration


def test_hydro_quebec_repond_avec_la_structure_attendue():
    donnees = telecharger_demande()

    assert len(donnees["details"]) > 0
    assert donnees["nbDateAvecData"] > 0


def test_la_vraie_source_se_transforme_sans_erreur():
    donnees = telecharger_demande()
    df = vers_dataframe(extraire_mesures(donnees))

    assert len(df) == donnees["nbDateAvecData"]
    assert df["demande_mw"].between(10_000, 45_000).all()




def test_open_meteo_repond_avec_deux_listes_de_meme_longueur():
    from src.collecte.api_meteo import telecharger_meteo

    horaire = telecharger_meteo()["hourly"]

    assert len(horaire["time"]) == len(horaire["temperature_2m"]) > 0