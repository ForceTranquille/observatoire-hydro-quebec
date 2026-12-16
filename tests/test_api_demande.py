import logging

import pytest
import requests

from src.collecte import api_demande
from src.collecte.api_demande import telecharger_demande
from src.collecte.erreurs import ErreurCollecte


# Un petit échantillon qui imite la vraie structure d'Hydro-Québec
JSON_EXEMPLE = {
    "nbDateAvecData": 1,
    "details": [
        {"date": "2026-12-10T00:00:00", "valeurs": {"demandeTotal": 24015.0}},
        {"date": "2026-12-10T00:15:00", "valeurs": {}},
    ],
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


def remplacer_get(monkeypatch, reponse=None, exception=None):
    """Remplace requests.get par une fausse fonction pendant un test."""

    def faux_get(url, timeout):
        if exception is not None:
            raise exception
        return reponse

    monkeypatch.setattr(api_demande.requests, "get", faux_get)


def test_retourne_le_dictionnaire_quand_tout_va_bien(monkeypatch):
    remplacer_get(monkeypatch, reponse=FausseReponse(200, JSON_EXEMPLE))

    donnees = telecharger_demande()

    assert donnees == JSON_EXEMPLE
    assert len(donnees["details"]) == 2


def test_erreur_si_code_http_different_de_200(monkeypatch):
    remplacer_get(monkeypatch, reponse=FausseReponse(404))

    with pytest.raises(ErreurCollecte, match="404"):
        telecharger_demande()


def test_erreur_si_contenu_n_est_pas_du_json(monkeypatch):
    remplacer_get(monkeypatch, reponse=FausseReponse(200, json_invalide=True))

    with pytest.raises(ErreurCollecte, match="JSON valide"):
        telecharger_demande()


def test_erreur_si_cle_details_absente(monkeypatch):
    remplacer_get(monkeypatch, reponse=FausseReponse(200, {"autre": 1}))

    with pytest.raises(ErreurCollecte, match="details"):
        telecharger_demande()


def test_erreur_si_delai_depasse(monkeypatch):
    remplacer_get(monkeypatch, exception=requests.exceptions.Timeout())

    with pytest.raises(ErreurCollecte, match="Délai dépassé"):
        telecharger_demande()


def test_erreur_si_serveur_injoignable(monkeypatch):
    remplacer_get(monkeypatch, exception=requests.exceptions.ConnectionError("hors ligne"))

    with pytest.raises(ErreurCollecte, match="Impossible de joindre"):
        telecharger_demande()



def test_journalise_le_nombre_de_creneaux(monkeypatch, caplog):
    caplog.set_level(logging.INFO)
    remplacer_get(monkeypatch, reponse=FausseReponse(200, JSON_EXEMPLE))

    telecharger_demande()

    assert "2 créneaux" in caplog.text


def test_journalise_les_erreurs(monkeypatch, caplog):
    remplacer_get(monkeypatch, reponse=FausseReponse(404))

    with pytest.raises(ErreurCollecte):
        telecharger_demande()

    assert any(r.levelname == "ERROR" and "404" in r.message for r in caplog.records)