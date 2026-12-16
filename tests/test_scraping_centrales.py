import logging

import pytest
from bs4 import BeautifulSoup

from src.collecte import scraping_centrales
from src.collecte.erreurs import ErreurCollecte
from src.commun.modele import Centrale
from src.collecte.scraping_centrales import (
    extraire_centrales,
    nettoyer_nombre,
    telecharger_page,
    trouver_tableau_centrales,
)


# Un extrait qui reproduit les pièges observés sur la vraie page
HTML_EXEMPLE = """
<html><body>
<table class="wikitable">
  <tr><th>Autre</th><th>Tableau</th></tr>
  <tr><td>a</td><td>b</td></tr>
</table>
<table class="wikitable sortable">
  <tr>
    <th>Centrale hydroélectrique<sup class="reference">[2]</sup></th>
    <th>Type</th><th>Puissance (MW)</th><th>Groupes</th><th>Mise en service</th><th>Région</th>
  </tr>
  <tr><td><a href="#">Beauharnois</a></td><td>Fil de l'eau</td><td>1\u00a0903</td>
      <td>36</td><td>1932-1961</td><td>Montérégie</td></tr>
  <tr><td><a href="#">Jean-Lesage</a> (Manic-2)</td><td>Réservoir</td><td>1\u00a0229</td>
      <td>8</td><td>1965-1967</td><td>Côte-Nord</td></tr>
  <tr><td><a href="#">Shawinigan-2</a><sup class="reference">[note 1]</sup></td><td>Fil de l'eau</td>
      <td>204,5</td><td>8</td><td>1911</td><td>Mauricie</td></tr>
  <tr><td>Ligne incomplète</td></tr>
</table>
</body></html>
"""


class FausseReponse:
    def __init__(self, status_code=200, text=""):
        self.status_code = status_code
        self.text = text


# --- nettoyer_nombre ---

@pytest.mark.parametrize("texte, attendu", [
    ("1\u00a0903", 1903.0),
    ("204,5", 204.5),
    ("5 616[2]", 5616.0),
    ("270", 270.0),
    ("", None),
    ("n.d.", None),
])
def test_nettoyer_nombre(texte, attendu):
    assert nettoyer_nombre(texte) == attendu


# --- trouver_tableau_centrales ---

def test_trouve_le_tableau_des_centrales_et_pas_le_premier():
    soupe = BeautifulSoup(HTML_EXEMPLE, "html.parser")

    tableau = trouver_tableau_centrales(soupe)

    assert "Beauharnois" in tableau.get_text()


def test_erreur_si_aucun_tableau_de_centrales():
    soupe = BeautifulSoup("<table class='wikitable'><tr><th>Autre</th></tr></table>", "html.parser")

    with pytest.raises(ErreurCollecte, match="Puissance"):
        trouver_tableau_centrales(soupe)


# --- extraire_centrales ---

def test_extrait_les_centrales_et_ignore_la_ligne_incomplete():
    centrales = extraire_centrales(HTML_EXEMPLE)

    assert len(centrales) == 3


def test_valeurs_de_la_premiere_centrale():
    premiere = extraire_centrales(HTML_EXEMPLE)[0]

    assert premiere == Centrale(
        nom="Beauharnois",
        type="Fil de l'eau",
        puissance_mw=1903.0,
        mise_en_service="1932-1961",
        region="Montérégie",
    )


def test_noms_sans_notes_et_avec_leur_complement():
    noms = [c.nom for c in extraire_centrales(HTML_EXEMPLE)]

    assert noms == ["Beauharnois", "Jean-Lesage (Manic-2)", "Shawinigan-2"]


def test_journalise_les_lignes_ignorees(caplog):
    caplog.set_level(logging.INFO)

    extraire_centrales(HTML_EXEMPLE)

    assert "3 centrales extraites, 1 lignes ignorées" in caplog.text


# --- telecharger_page ---

def test_refuse_de_telecharger_si_robots_txt_l_interdit(monkeypatch):
    monkeypatch.setattr(scraping_centrales, "peut_collecter", lambda url, agent: False)

    with pytest.raises(ErreurCollecte, match="robots.txt"):
        telecharger_page()


def test_retourne_le_html_si_autorise(monkeypatch):
    monkeypatch.setattr(scraping_centrales, "peut_collecter", lambda url, agent: True)
    monkeypatch.setattr(scraping_centrales, "pause_aleatoire", lambda: 0)
    monkeypatch.setattr(
        scraping_centrales.requests, "get",
        lambda url, headers, timeout: FausseReponse(200, "<html>ok</html>"),
    )

    assert telecharger_page() == "<html>ok</html>"

# --- pause_aleatoire ---

def test_pause_aleatoire_choisit_une_des_durees_prevues(monkeypatch):
    attentes = []
    monkeypatch.setattr(scraping_centrales.time, "sleep", attentes.append)

    duree = scraping_centrales.pause_aleatoire()

    assert duree in (13, 15, 18)
    assert attentes == [duree]


def test_la_pause_a_lieu_entre_robots_txt_et_la_page(monkeypatch):
    ordre = []
    monkeypatch.setattr(scraping_centrales, "peut_collecter", lambda url, agent: ordre.append("robots") or True)
    monkeypatch.setattr(scraping_centrales, "pause_aleatoire", lambda: ordre.append("pause"))
    monkeypatch.setattr(
        scraping_centrales.requests, "get",
        lambda url, headers, timeout: ordre.append("page") or FausseReponse(200, "<html>ok</html>"),
    )

    telecharger_page()

    assert ordre == ["robots", "pause", "page"]


def test_aucune_pause_si_robots_txt_refuse(monkeypatch):
    monkeypatch.setattr(scraping_centrales, "peut_collecter", lambda url, agent: False)
    monkeypatch.setattr(scraping_centrales, "pause_aleatoire", lambda: pytest.fail("pause inutile"))

    with pytest.raises(ErreurCollecte):
        telecharger_page()
