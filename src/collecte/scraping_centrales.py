import logging
import random
import re
import time

import requests
from bs4 import BeautifulSoup

from src.collecte.erreurs import journaliser_erreur
from src.collecte.robots import peut_collecter
from src.commun.config import TIMEOUT_SECONDES, URL_CENTRALES, USER_AGENT
from src.commun.modele import Centrale


log = logging.getLogger(__name__)

# Pauses vues en classe : une valeur longue tirée au hasard entre deux requêtes vers le même site
PAUSES_SECONDES = (13, 15, 18)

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


def pause_aleatoire(pauses=PAUSES_SECONDES):
    """Attend 13, 15 ou 18 secondes, au hasard, et retourne la durée choisie."""
    duree = random.choice(pauses)
    log.info("Pause de %d s avant la requête suivante vers le même site", duree)
    time.sleep(duree)
    return duree


def telecharger_page(url=URL_CENTRALES, agent=USER_AGENT, timeout=TIMEOUT_SECONDES):
    """Vérifie le robots.txt, puis télécharge le HTML de la page."""
    if not peut_collecter(url, agent):
        raise journaliser_erreur(log, f"Collecte interdite par le robots.txt pour {url}")

    # Deux requêtes de suite vers Wikipédia (robots.txt, puis la page) : on espace la seconde
    pause_aleatoire()
    log.info("Téléchargement de la page : %s", url)

    try:
        reponse = requests.get(url, headers={"User-Agent": agent}, timeout=timeout)
    except requests.exceptions.RequestException as erreur:
        raise journaliser_erreur(log, f"Impossible de joindre {url} : {erreur}") from erreur

    if reponse.status_code != 200:
        raise journaliser_erreur(log, f"Réponse HTTP {reponse.status_code} pour {url}")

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

    raise journaliser_erreur(log, "Aucun tableau de centrales avec une colonne 'Puissance (MW)' dans la page")


def extraire_centrales(html):
    """Extrait du HTML la liste des centrales, chacune sous forme d'objet Centrale."""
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

        centrales.append(Centrale(**centrale))

    log.info("%d centrales extraites, %d lignes ignorées", len(centrales), ignorees)
    return centrales


if __name__ == "__main__":
    from src.sortie.affichage import formater_mw
    from src.commun.journal import configurer_journal
    from src.commun.modele import capacite_totale

    configurer_journal()
    centrales = extraire_centrales(telecharger_page())

    print(f"{len(centrales)} centrales, puissance totale : {formater_mw(capacite_totale(centrales))}")

    print("Les 5 plus puissantes :")
    for centrale in sorted(centrales, key=lambda centrale: centrale.puissance_mw, reverse=True)[:5]:
        print(f"  {centrale.nom:<30} {formater_mw(centrale.puissance_mw):>10}")