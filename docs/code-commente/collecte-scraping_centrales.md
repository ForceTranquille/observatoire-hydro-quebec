# `src/collecte/scraping_centrales.py`

[← Tous les fichiers](README.md) · 1. Entrée et collecte · 132 lignes · [ouvrir le fichier](https://github.com/ForceTranquille/observatoire-hydro-quebec/blob/main/src/collecte/scraping_centrales.py)

Le fichier est présenté dans l'ordre, une unité à la fois : imports, constantes, puis chaque fonction. Sous chaque bloc de code, l'explication de chaque ligne, repérée par son numéro dans le fichier.

### Imports · lignes 1 à 12

```python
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
```

- **1** · Le module de journalisation.
- **2** · random, pour tirer une pause au hasard.
- **3** · re, les expressions régulières, pour nettoyer les nombres.
- **4** · time, pour faire la pause (time.sleep).
- **6** · requests, pour télécharger la page.
- **7** · BeautifulSoup lit le HTML et permet d'y chercher des balises.
- **9** · Importe journaliser\_erreur, partagée par les trois modules de collecte : elle écrit l'erreur dans le journal et retourne l'ErreurCollecte à lever.
- **10** · La vérification du robots.txt.
- **11** · Le délai, l'adresse de la page et l'identité du robot.
- **12** · La classe Centrale, le modèle objet du projet.

### Constantes et réglages · lignes 15 à 30

```python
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
```

- **15** · Le journal de ce module.
- **17** · Commentaire : la consigne vue en classe.
- **18** · Les durées de pause possibles, en secondes. Un tuple, car la liste ne change jamais.
- **20** · Le titre de la colonne qui contient le nom des centrales sur Wikipédia.
- **21** · Le titre de la colonne de la puissance.
- **23** · Commentaire : ce dictionnaire fait la correspondance entre la page et nos données.
- **24** · Début du dictionnaire.
- **25** · La colonne « Centrale hydroélectrique » devient la clé « nom ».
- **26** · « Type » devient « type ».
- **27** · « Puissance (MW) » devient « puissance\_mw ».
- **28** · « Mise en service » devient « mise\_en\_service ».
- **29** · « Région » devient « region ».
- **30** · Fin du dictionnaire.

### Fonction `pause_aleatoire` · lignes 33 à 38

```python
def pause_aleatoire(pauses=PAUSES_SECONDES):
    """Attend 13, 15 ou 18 secondes, au hasard, et retourne la durée choisie."""
    duree = random.choice(pauses)
    log.info("Pause de %d s avant la requête suivante vers le même site", duree)
    time.sleep(duree)
    return duree
```

- **33** · Fonction de pause. Le paramètre permet aux tests de passer des pauses de 0 seconde.
- **34** · Docstring.
- **35** · Tire une durée au hasard parmi 13, 15 et 18.
- **36** · Note la durée choisie.
- **37** · Attend.
- **38** · Retourne la durée, pour que les tests puissent la vérifier.

### Fonction `telecharger_page` · lignes 41 à 58

```python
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
```

- **41** · Télécharge la page des centrales.
- **42** · Docstring : l'ordre compte, le robots.txt d'abord.
- **43** · Si le robots.txt interdit la page…
- **44** · …on lève une erreur et rien n'est téléchargé.
- **46** · Commentaire : pourquoi la pause est ici.
- **47** · Pause de 13, 15 ou 18 secondes entre le robots.txt et la page.
- **48** · Note l'adresse téléchargée.
- **50** · Bloc try.
- **51** · Télécharge la page, en s'identifiant.
- **52** · Erreur réseau…
- **53** · …transformée en ErreurCollecte.
- **55** · Code HTTP différent de 200…
- **56** · …erreur.
- **58** · Retourne le HTML de la page, sous forme de texte.

### Fonction `nettoyer_nombre` · lignes 61 à 69

```python
def nettoyer_nombre(texte):
    """Transforme '1 903', '204,5' ou '5 616[2]' en nombre décimal. Retourne None si c'est impossible."""
    texte = re.sub(r"\[.*?\]", "", texte)
    texte = texte.replace("\xa0", "").replace("\u202f", "").replace(" ", "").replace(",", ".")

    try:
        return float(texte)
    except ValueError:
        return None
```

- **61** · Fonction qui transforme le texte d'une cellule en nombre.
- **62** · Docstring, avec des exemples réels de Wikipédia.
- **63** · Retire les notes entre crochets, comme [2]. L'expression \[.\*?\] veut dire : un crochet ouvrant, le moins de caractères possible, un crochet fermant.
- **64** · Retire les espaces (y compris les espaces insécables \xa0 et \u202f de Wikipédia) et remplace la virgule décimale par un point, pour que Python comprenne le nombre.
- **66** · Bloc try.
- **67** · Convertit le texte en nombre décimal.
- **68** · Si ce n'est pas un nombre (« — » ou texte vide)…
- **69** · …on retourne None au lieu de planter.

### Fonction `trouver_tableau_centrales` · lignes 72 à 80

```python
def trouver_tableau_centrales(soupe):
    """Parcourt les tableaux de la page et retourne celui des centrales."""
    for tableau in soupe.find_all("table", class_="wikitable"):
        titres = [th.get_text(" ", strip=True) for th in tableau.find("tr").find_all("th")]

        if any(COLONNE_NOM in titre for titre in titres) and COLONNE_PUISSANCE in titres:
            return tableau

    raise journaliser_erreur(log, "Aucun tableau de centrales avec une colonne 'Puissance (MW)' dans la page")
```

- **72** · Fonction qui trouve le bon tableau dans la page.
- **73** · Docstring.
- **74** · Parcourt tous les tableaux de classe « wikitable », le style des tableaux de Wikipédia.
- **75** · Lit les titres de la première ligne du tableau. get\_text(" ", strip=True) donne le texte propre de chaque cellule <th>.
- **77** · Le bon tableau a une colonne qui contient « Centrale hydroélectrique » et une colonne « Puissance (MW) ». On le repère par ses titres, pas par sa position.
- **78** · Retourne ce tableau.
- **80** · Aucun tableau ne convient : erreur claire. La page a sans doute changé.

### Fonction `extraire_centrales` · lignes 83 à 117

```python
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
```

- **83** · La fonction qui extrait les centrales du HTML.
- **84** · Docstring.
- **85** · Lit le HTML avec l'analyseur standard de Python.
- **87** · Commentaire : les notes de bas de page.
- **88** · Trouve toutes les balises <sup class="reference">, qui contiennent les [1], [2]…
- **89** · Les supprime du document.
- **91** · Trouve le tableau des centrales.
- **92** · Récupère toutes ses lignes <tr>.
- **94** · Lit les titres de la première ligne.
- **95** · Construit un dictionnaire position → clé. Par exemple, si « Puissance (MW) » est la 3e colonne, on obtient {2: "puissance\_mw"}. Les colonnes absentes sont ignorées.
- **97** · La liste des centrales trouvées, vide au départ.
- **98** · Le compteur de lignes ignorées.
- **100** · Parcourt les lignes, sauf la première (les titres).
- **101** · Récupère les cellules <td> de la ligne.
- **103** · Une ligne qui n'a pas le bon nombre de cellules (une ligne de total, une cellule fusionnée) n'est pas une centrale…
- **104** · …on la compte…
- **105** · …et on passe à la suivante.
- **107** · Construit un dictionnaire avec le texte de chaque colonne utile.
- **108** · Convertit la puissance en nombre.
- **110** · Puissance illisible :
- **111** · on compte la ligne…
- **112** · …et on passe à la suivante.
- **114** · Crée un objet Centrale à partir du dictionnaire. \*\*centrale transmet chaque clé comme argument nommé.
- **116** · Note le nombre de centrales extraites et de lignes ignorées.
- **117** · Retourne la liste des objets Centrale.

### Lancement direct du fichier · lignes 120 à 132

```python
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
```

- **120** · Test manuel du module.
- **121** · mw formate un nombre en mégawatts (« 1 903 MW »).
- **122** · Importe la préparation du journal.
- **123** · Importe la fonction qui additionne la puissance des centrales.
- **125** · Prépare le journal.
- **126** · Télécharge et extrait les centrales.
- **128** · Affiche le nombre de centrales et la puissance totale.
- **130** · Titre du classement.
- **131** · Trie les centrales de la plus puissante à la moins puissante et garde les 5 premières.
- **132** · Affiche le nom aligné à gauche sur 30 caractères, et la puissance alignée à droite sur 10.
