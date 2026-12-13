import logging
import re

import requests
from bs4 import BeautifulSoup

from src.collecte.erreurs import ErreurCollecte
from src.collecte.robots import peut_collecter
from src.config import TIMEOUT_SECONDES, URL_CENTRALES, USER_AGENT


log = logging.getLogger(__name__)

COLONNE_NOM = "Centrale hydroélectrique"
COLONNE_PUISSANCE = "Puissance (MW)"

# Titre de la colonne sur Wikipédia → nom de la clé dans nos données
COLONNES_UTILES = {
    "Centrale hydroélectrique": "nom",
    "Type": "type",
    "Puissance (MW)": "puissance_mw",
    "Mise en service": "mise_en_service",
    "Région": "region",
}


def _erreur(message):
    """Écrit l'erreur dans le journal et retourne l'exception correspondante."""
    log.error(message)
    return ErreurCollecte(message)


def telecharger_page(url=URL_CENTRALES, agent=USER_AGENT, timeout=TIMEOUT_SECONDES):
    """Vérifie le robots.txt, puis télécharge le HTML de la page."""
    if not peut_collecter(url, agent):
        raise _erreur(f"Collecte interdite par le robots.txt pour {url}")

    log.info("Téléchargement de la page : %s", url)

    try:
        reponse = requests.get(url, headers={"User-Agent": agent}, timeout=timeout)
    except requests.exceptions.RequestException as erreur:
        raise _erreur(f"Impossible de joindre {url} : {erreur}") from erreur

    if reponse.status_code != 200:
        raise _erreur(f"Réponse HTTP {reponse.status_code} pour {url}")

    return reponse.text


def nettoyer_nombre(texte):
    """Transforme '1 903', '204,5' ou '5 616[2]' en nombre décimal. Retourne None si c'est impossible."""
    texte = re.sub(r"\[.*?\]", "", texte)
    texte = texte.replace("\xa0", "").replace("\u202f", "").replace(" ", "").replace(",", ".")

    try:
        return float(texte)
    except ValueError:
        return None


def trouver_tableau_centrales(soupe):
    """Parcourt les tableaux de la page et retourne celui des centrales."""
    for tableau in soupe.find_all("table", class_="wikitable"):
        titres = [th.get_text(" ", strip=True) for th in tableau.find("tr").find_all("th")]

        if any(COLONNE_NOM in titre for titre in titres) and COLONNE_PUISSANCE in titres:
            return tableau

    raise _erreur("Aucun tableau de centrales avec une colonne 'Puissance (MW)' dans la page")


def extraire_centrales(html):
    """Extrait du HTML la liste des centrales, avec leur puissance en nombre."""
    soupe = BeautifulSoup(html, "html.parser")

    # Les notes de bas de page [2], [note 1]… gêneraient la lecture des textes
    for note in soupe.find_all("sup", class_="reference"):
        note.decompose()

    tableau = trouver_tableau_centrales(soupe)
    lignes = tableau.find_all("tr")

    titres = [th.get_text(" ", strip=True) for th in lignes[0].find_all("th")]
    positions = {titres.index(titre): cle for titre, cle in COLONNES_UTILES.items() if titre in titres}

    centrales = []
    ignorees = 0

    for ligne in lignes[1:]:
        cellules = ligne.find_all("td")

        if len(cellules) != len(titres):
            ignorees += 1
            continue

        centrale = {cle: cellules[i].get_text(" ", strip=True) for i, cle in positions.items()}
        centrale["puissance_mw"] = nettoyer_nombre(centrale["puissance_mw"])

        if centrale["puissance_mw"] is None:
            ignorees += 1
            continue

        centrales.append(centrale)

    log.info("%d centrales extraites, %d lignes ignorées", len(centrales), ignorees)
    return centrales


if __name__ == "__main__":
    from src.journal import configurer_journal

    configurer_journal()
    centrales = extraire_centrales(telecharger_page())

    total = sum(c["puissance_mw"] for c in centrales)
    print(f"{len(centrales)} centrales, puissance totale : {total:,.0f} MW".replace(",", " "))

    print("Les 5 plus puissantes :")
    for c in sorted(centrales, key=lambda c: c["puissance_mw"], reverse=True)[:5]:
        print(f"  {c['nom']:<30} {c['puissance_mw']:>8,.0f} MW".replace(",", " "))