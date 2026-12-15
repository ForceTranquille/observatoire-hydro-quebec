import logging

import pytest
import requests

from src.collecte import api_meteo
from src.collecte.erreurs import ErreurCollecte
from src.collecte.api_meteo import telecharger_meteo


JSON_EXEMPLE = {
    "timezone": "America/Toronto",
    "hourly": {
        "time": ["2026-12-10T00:00", "2026-12-10T01:00", "2026-12-10T02:00"],
        "temperature_2m": [-1.0, -1.0, -1.2],
    },
}


class FausseReponse:
    """Imite l'objet Response de requests, juste assez pour nos tests."""

    def __init__(self, status_code=200, contenu=None, json_invalide=False):
        self.status_code = status_code
        self._contenu = contenu
        self._json_invalide = json_invalide

    def json(self):
        if self._json_invalide:
            raise ValueError("Ce n'est pas du JSON")
        return self._contenu


def remplacer_get(monkeypatch, reponse=None, exception=None, appels=None):
    """Remplace requests.get. Si 'appels' est une liste, on y note les paramètres reçus."""

    def faux_get(url, params, timeout):
        if appels is not None:
            appels.append(params)
        if exception is not None:
            raise exception
        return reponse

    monkeypatch.setattr(api_meteo.requests, "get", faux_get)


def test_retourne_le_dictionnaire_quand_tout_va_bien(monkeypatch):
    remplacer_get(monkeypatch, reponse=FausseReponse(200, JSON_EXEMPLE))

    donnees = telecharger_meteo()

    assert donnees == JSON_EXEMPLE


def test_envoie_les_bons_parametres(monkeypatch):
    appels = []
    remplacer_get(monkeypatch, reponse=FausseReponse(200, JSON_EXEMPLE), appels=appels)

    telecharger_meteo()

    assert appels[0]["timezone"] == "America/Toronto"
    assert appels[0]["hourly"] == "temperature_2m"


def test_erreur_si_parametre_invalide_400(monkeypatch):
    remplacer_get(monkeypatch, reponse=FausseReponse(400))

    with pytest.raises(ErreurCollecte, match="400"):
        telecharger_meteo()


def test_erreur_si_contenu_n_est_pas_du_json(monkeypatch):
    remplacer_get(monkeypatch, reponse=FausseReponse(200, json_invalide=True))

    with pytest.raises(ErreurCollecte, match="JSON valide"):
        telecharger_meteo()


def test_erreur_si_listes_horaires_absentes(monkeypatch):
    remplacer_get(monkeypatch, reponse=FausseReponse(200, {"timezone": "America/Toronto"}))

    with pytest.raises(ErreurCollecte, match="absentes"):
        telecharger_meteo()


def test_erreur_si_listes_de_longueurs_differentes(monkeypatch):
    incoherent = {"hourly": {"time": ["2026-12-10T00:00", "2026-12-10T01:00"], "temperature_2m": [-1.0]}}
    remplacer_get(monkeypatch, reponse=FausseReponse(200, incoherent))

    with pytest.raises(ErreurCollecte, match="même longueur"):
        telecharger_meteo()


def test_erreur_si_delai_depasse(monkeypatch):
    remplacer_get(monkeypatch, exception=requests.exceptions.Timeout())

    with pytest.raises(ErreurCollecte, match="Délai dépassé"):
        telecharger_meteo()


def test_journalise_le_nombre_d_heures(monkeypatch, caplog):
    caplog.set_level(logging.INFO)
    remplacer_get(monkeypatch, reponse=FausseReponse(200, JSON_EXEMPLE))

    telecharger_meteo()

    assert "3 heures" in caplog.text