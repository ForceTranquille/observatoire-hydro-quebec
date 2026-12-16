import logging
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import requests

from src.commun.config import TIMEOUT_SECONDES, USER_AGENT


log = logging.getLogger(__name__)


def url_robots(url):
    """Construit l'adresse du robots.txt du site qui héberge l'URL."""
    parties = urlparse(url)
    return f"{parties.scheme}://{parties.netloc}/robots.txt"


def analyser_robots(texte):
    """Transforme le contenu d'un robots.txt en analyseur prêt à interroger."""
    analyseur = RobotFileParser()
    analyseur.parse(texte.splitlines())
    return analyseur


def peut_collecter(url, agent=USER_AGENT):
    """Retourne True seulement si le robots.txt du site autorise la collecte de l'URL."""
    adresse = url_robots(url)

    try:
        reponse = requests.get(adresse, headers={"User-Agent": agent}, timeout=TIMEOUT_SECONDES)
    except requests.exceptions.RequestException:
        log.warning("robots.txt injoignable (%s) : collecte refusée par prudence", adresse)
        return False

    if reponse.status_code == 404:
        log.info("Aucun robots.txt sur %s : aucune restriction déclarée", adresse)
        return True

    if reponse.status_code != 200:
        log.warning("robots.txt répond %d (%s) : collecte refusée par prudence", reponse.status_code, adresse)
        return False

    autorise = analyser_robots(reponse.text).can_fetch(agent, url)
    log.info("robots.txt de %s : collecte %s", urlparse(url).netloc, "autorisée" if autorise else "interdite")
    return autorise


if __name__ == "__main__":
    from src.commun.config import URL_CENTRALES
    from src.commun.journal import configurer_journal

    configurer_journal()
    peut_collecter(URL_CENTRALES)