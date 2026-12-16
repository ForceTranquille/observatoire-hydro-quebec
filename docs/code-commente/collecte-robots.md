# `src/collecte/robots.py`

[← Tous les fichiers](README.md) · 1. Entrée et collecte · 54 lignes · [ouvrir le fichier](https://github.com/ForceTranquille/observatoire-hydro-quebec/blob/main/src/collecte/robots.py)

Le fichier est présenté dans l'ordre, une unité à la fois : imports, constantes, puis chaque fonction. Sous chaque bloc de code, l'explication de chaque ligne, repérée par son numéro dans le fichier.

### Imports · lignes 1 à 7

```python
import logging
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import requests

from src.commun.config import TIMEOUT_SECONDES, USER_AGENT
```

- **1** · Le module de journalisation.
- **2** · urlparse découpe une adresse web en morceaux (protocole, site, chemin).
- **3** · RobotFileParser, de la bibliothèque standard, sait lire les règles d'un robots.txt.
- **5** · requests, pour télécharger le robots.txt.
- **7** · Le délai maximal et l'identité du robot.

### Constantes et réglages · ligne 10

```python
log = logging.getLogger(__name__)
```

- **10** · Le journal de ce module.

### Fonction `url_robots` · lignes 13 à 16

```python
def url_robots(url):
    """Construit l'adresse du robots.txt du site qui héberge l'URL."""
    parties = urlparse(url)
    return f"{parties.scheme}://{parties.netloc}/robots.txt"
```

- **13** · Fonction qui trouve l'adresse du robots.txt d'un site.
- **14** · Docstring.
- **15** · Découpe l'adresse. Pour https://fr.wikipedia.org/wiki/…, scheme vaut « https » et netloc « fr.wikipedia.org ».
- **16** · Le robots.txt est toujours à la racine du site : https://fr.wikipedia.org/robots.txt.

### Fonction `analyser_robots` · lignes 19 à 23

```python
def analyser_robots(texte):
    """Transforme le contenu d'un robots.txt en analyseur prêt à interroger."""
    analyseur = RobotFileParser()
    analyseur.parse(texte.splitlines())
    return analyseur
```

- **19** · Fonction qui prépare l'analyseur à partir du texte du robots.txt.
- **20** · Docstring.
- **21** · Crée un analyseur vide.
- **22** · Lui donne les lignes du fichier. splitlines() découpe le texte ligne par ligne.
- **23** · Retourne l'analyseur, prêt à répondre à « ai-je le droit ? ».

### Fonction `peut_collecter` · lignes 26 à 46

```python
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
```

- **26** · La fonction principale : a-t-on le droit de collecter cette adresse ?
- **27** · Docstring : elle retourne True seulement si c'est autorisé.
- **28** · Calcule l'adresse du robots.txt.
- **30** · Bloc try.
- **31** · Télécharge le robots.txt en s'identifiant avec le User-Agent du projet.
- **32** · Si le site est injoignable…
- **33** · …on écrit un avertissement…
- **34** · …et on refuse par prudence : dans le doute, on ne collecte pas.
- **36** · 404 : le site n'a pas de robots.txt.
- **37** · On le note…
- **38** · …et on autorise : aucune restriction n'est déclarée.
- **40** · Tout autre code (403 interdit, 500…) :
- **41** · on le note en avertissement…
- **42** · …et on refuse par prudence.
- **44** · Le robots.txt a été reçu : on l'analyse et on demande si notre robot (agent) peut lire cette adresse (url).
- **45** · Note la réponse dans le journal. L'expression conditionnelle choisit le mot « autorisée » ou « interdite ».
- **46** · Retourne True ou False.

### Lancement direct du fichier · lignes 49 à 54

```python
if __name__ == "__main__":
    from src.commun.config import URL_CENTRALES
    from src.commun.journal import configurer_journal

    configurer_journal()
    peut_collecter(URL_CENTRALES)
```

- **49** · Test manuel du module.
- **50** · Importe l'adresse de la page des centrales.
- **51** · Importe la préparation du journal.
- **53** · Prépare le journal.
- **54** · Vérifie la page des centrales ; le résultat s'affiche dans le journal.
