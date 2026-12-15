# `src/collecte/scraping_centrales.py`

[← Tous les fichiers](README.md) · 1. Entrée et collecte · 138 lignes · [ouvrir le fichier](https://github.com/ForceTranquille/observatoire-hydro-quebec/blob/main/src/collecte/scraping_centrales.py)

Le fichier est présenté dans l'ordre, une unité à la fois : imports, constantes, puis chaque fonction. Sous chaque bloc de code, l'explication de chaque ligne, repérée par son numéro dans le fichier.

### Imports · lignes 1 à 12

```python
import logging
import random
import re
import time

import requests
from bs4 import BeautifulSoup

from src.collecte.erreurs import ErreurCollecte
from src.collecte.robots import peut_collecter
from src.config import TIMEOUT_SECONDES, URL_CENTRALES, USER_AGENT
from src.modele import Centrale
```

- **1** · Le module de journalisation.
- **2** · random, pour tirer une pause au hasard.
- **3** · re, les expressions régulières, pour nettoyer les nombres.
- **4** · time, pour faire la pause (time.sleep).
- **6** · requests, pour télécharger la page.
- **7** · BeautifulSoup lit le HTML et permet d'y chercher des balises.
- **9** · L'exception du projet.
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

### Fonction `_erreur` · lignes 33 à 36

```python
def _erreur(message):
    """Écrit l'erreur dans le journal et retourne l'exception correspondante."""
    log.error(message)
    return ErreurCollecte(message)
```

- **33** · La même fonction utilitaire que dans les modules d'API.
- **34** · Docstring.
- **35** · Écrit l'erreur dans le journal…
- **36** · …et retourne l'exception.

### Fonction `pause_aleatoire` · lignes 39 à 44

```python
def pause_aleatoire(pauses=PAUSES_SECONDES):
    """Attend 13, 15 ou 18 secondes, au hasard, et retourne la durée choisie."""
    duree = random.choice(pauses)
    log.info("Pause de %d s avant la requête suivante vers le même site", duree)
    time.sleep(duree)
    return duree
```

- **39** · Fonction de pause. Le paramètre permet aux tests de passer des pauses de 0 seconde.
- **40** · Docstring.
- **41** · Tire une durée au hasard parmi 13, 15 et 18.
- **42** · Note la durée choisie.
- **43** · Attend.
- **44** · Retourne la durée, pour que les tests puissent la vérifier.

### Fonction `telecharger_page` · lignes 47 à 64

```python
def telecharger_page(url=URL_CENTRALES, agent=USER_AGENT, timeout=TIMEOUT_SECONDES):
    """Vérifie le robots.txt, puis télécharge le HTML de la page."""
    if not peut_collecter(url, agent):
        raise _erreur(f"Collecte interdite par le robots.txt pour {url}")

    # Deux requêtes de suite vers Wikipédia (robots.txt, puis la page) : on espace la seconde
    pause_aleatoire()
    log.info("Téléchargement de la page : %s", url)

    try:
        reponse = requests.get(url, headers={"User-Agent": agent}, timeout=timeout)
    except requests.exceptions.RequestException as erreur:
        raise _erreur(f"Impossible de joindre {url} : {erreur}") from erreur

    if reponse.status_code != 200:
        raise _erreur(f"Réponse HTTP {reponse.status_code} pour {url}")

    return reponse.text
```

- **47** · Télécharge la page des centrales.
- **48** · Docstring : l'ordre compte, le robots.txt d'abord.
- **49** · Si le robots.txt interdit la page…
- **50** · …on lève une erreur et rien n'est téléchargé.
- **52** · Commentaire : pourquoi la pause est ici.
- **53** · Pause de 13, 15 ou 18 secondes entre le robots.txt et la page.
- **54** · Note l'adresse téléchargée.
- **56** · Bloc try.
- **57** · Télécharge la page, en s'identifiant.
- **58** · Erreur réseau…
- **59** · …transformée en ErreurCollecte.
- **61** · Code HTTP différent de 200…
- **62** · …erreur.
- **64** · Retourne le HTML de la page, sous forme de texte.

### Fonction `nettoyer_nombre` · lignes 67 à 75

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

- **67** · Fonction qui transforme le texte d'une cellule en nombre.
- **68** · Docstring, avec des exemples réels de Wikipédia.
- **69** · Retire les notes entre crochets, comme [2]. L'expression \[.\*?\] veut dire : un crochet ouvrant, le moins de caractères possible, un crochet fermant.
- **70** · Retire les espaces (y compris les espaces insécables \xa0 et \u202f de Wikipédia) et remplace la virgule décimale par un point, pour que Python comprenne le nombre.
- **72** · Bloc try.
- **73** · Convertit le texte en nombre décimal.
- **74** · Si ce n'est pas un nombre (« — » ou texte vide)…
- **75** · …on retourne None au lieu de planter.

### Fonction `trouver_tableau_centrales` · lignes 78 à 86

```python
def trouver_tableau_centrales(soupe):
    """Parcourt les tableaux de la page et retourne celui des centrales."""
    for tableau in soupe.find_all("table", class_="wikitable"):
        titres = [th.get_text(" ", strip=True) for th in tableau.find("tr").find_all("th")]

        if any(COLONNE_NOM in titre for titre in titres) and COLONNE_PUISSANCE in titres:
            return tableau

    raise _erreur("Aucun tableau de centrales avec une colonne 'Puissance (MW)' dans la page")
```

- **78** · Fonction qui trouve le bon tableau dans la page.
- **79** · Docstring.
- **80** · Parcourt tous les tableaux de classe « wikitable », le style des tableaux de Wikipédia.
- **81** · Lit les titres de la première ligne du tableau. get\_text(" ", strip=True) donne le texte propre de chaque cellule <th>.
- **83** · Le bon tableau a une colonne qui contient « Centrale hydroélectrique » et une colonne « Puissance (MW) ». On le repère par ses titres, pas par sa position.
- **84** · Retourne ce tableau.
- **86** · Aucun tableau ne convient : erreur claire. La page a sans doute changé.

### Fonction `extraire_centrales` · lignes 89 à 123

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

- **89** · La fonction qui extrait les centrales du HTML.
- **90** · Docstring.
- **91** · Lit le HTML avec l'analyseur standard de Python.
- **93** · Commentaire : les notes de bas de page.
- **94** · Trouve toutes les balises <sup class="reference">, qui contiennent les [1], [2]…
- **95** · Les supprime du document.
- **97** · Trouve le tableau des centrales.
- **98** · Récupère toutes ses lignes <tr>.
- **100** · Lit les titres de la première ligne.
- **101** · Construit un dictionnaire position → clé. Par exemple, si « Puissance (MW) » est la 3e colonne, on obtient {2: "puissance\_mw"}. Les colonnes absentes sont ignorées.
- **103** · La liste des centrales trouvées, vide au départ.
- **104** · Le compteur de lignes ignorées.
- **106** · Parcourt les lignes, sauf la première (les titres).
- **107** · Récupère les cellules <td> de la ligne.
- **109** · Une ligne qui n'a pas le bon nombre de cellules (une ligne de total, une cellule fusionnée) n'est pas une centrale…
- **110** · …on la compte…
- **111** · …et on passe à la suivante.
- **113** · Construit un dictionnaire avec le texte de chaque colonne utile.
- **114** · Convertit la puissance en nombre.
- **116** · Puissance illisible :
- **117** · on compte la ligne…
- **118** · …et on passe à la suivante.
- **120** · Crée un objet Centrale à partir du dictionnaire. \*\*centrale transmet chaque clé comme argument nommé.
- **122** · Note le nombre de centrales extraites et de lignes ignorées.
- **123** · Retourne la liste des objets Centrale.

### Lancement direct du fichier · lignes 126 à 138

```python
if __name__ == "__main__":
    from src.affichage import mw
    from src.journal import configurer_journal
    from src.modele import capacite_totale

    configurer_journal()
    centrales = extraire_centrales(telecharger_page())

    print(f"{len(centrales)} centrales, puissance totale : {mw(capacite_totale(centrales))}")

    print("Les 5 plus puissantes :")
    for c in sorted(centrales, key=lambda c: c.puissance_mw, reverse=True)[:5]:
        print(f"  {c.nom:<30} {mw(c.puissance_mw):>10}")
```

- **126** · Test manuel du module.
- **127** · mw formate un nombre en mégawatts (« 1 903 MW »).
- **128** · Importe la préparation du journal.
- **129** · Importe la fonction qui additionne la puissance des centrales.
- **131** · Prépare le journal.
- **132** · Télécharge et extrait les centrales.
- **134** · Affiche le nombre de centrales et la puissance totale.
- **136** · Titre du classement.
- **137** · Trie les centrales de la plus puissante à la moins puissante et garde les 5 premières.
- **138** · Affiche le nom aligné à gauche sur 30 caractères, et la puissance alignée à droite sur 10.
