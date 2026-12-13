import requests

from src.collecte import robots
from src.collecte.robots import analyser_robots, peut_collecter, url_robots


AGENT = "test-agent"
ROBOTS_EXEMPLE = """
User-agent: *
Disallow: /prive/
Allow: /
"""


class FausseReponse:
    def __init__(self, status_code, text=""):
        self.status_code = status_code
        self.text = text


def remplacer_get(monkeypatch, reponse=None, exception=None):
    def faux_get(url, headers, timeout):
        if exception is not None:
            raise exception
        return reponse

    monkeypatch.setattr(robots.requests, "get", faux_get)


def test_url_robots_a_la_racine_du_site():
    url = "https://fr.wikipedia.org/wiki/Hydro-Qu%C3%A9bec"
    assert url_robots(url) == "https://fr.wikipedia.org/robots.txt"


def test_regles_allow_et_disallow():
    analyseur = analyser_robots(ROBOTS_EXEMPLE)

    assert analyseur.can_fetch(AGENT, "https://site.ca/public/page")
    assert not analyseur.can_fetch(AGENT, "https://site.ca/prive/page")


def test_autorise_si_les_regles_le_permettent(monkeypatch):
    remplacer_get(monkeypatch, FausseReponse(200, ROBOTS_EXEMPLE))
    assert peut_collecter("https://site.ca/public/page", AGENT)


def test_refuse_si_les_regles_l_interdisent(monkeypatch):
    remplacer_get(monkeypatch, FausseReponse(200, ROBOTS_EXEMPLE))
    assert not peut_collecter("https://site.ca/prive/page", AGENT)


def test_autorise_si_pas_de_robots_txt(monkeypatch):
    remplacer_get(monkeypatch, FausseReponse(404))
    assert peut_collecter("https://site.ca/page", AGENT)


def test_refuse_si_acces_interdit_403(monkeypatch):
    remplacer_get(monkeypatch, FausseReponse(403))
    assert not peut_collecter("https://site.ca/page", AGENT)


def test_refuse_si_le_site_est_injoignable(monkeypatch):
    remplacer_get(monkeypatch, exception=requests.exceptions.ConnectionError())
    assert not peut_collecter("https://site.ca/page", AGENT)