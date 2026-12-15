# `src/collecte/api_demande.py`

[← Tous les fichiers](README.md) · 1. Entrée et collecte · 53 lignes · [ouvrir le fichier](https://github.com/ForceTranquille/observatoire-hydro-quebec/blob/main/src/collecte/api_demande.py)

Le fichier est présenté dans l'ordre, une unité à la fois : imports, constantes, puis chaque fonction. Sous chaque bloc de code, l'explication de chaque ligne, repérée par son numéro dans le fichier.

### Imports · lignes 1 à 6

```python
import logging

import requests

from src.config import URL_DEMANDE, TIMEOUT_SECONDES
from src.collecte.erreurs import ErreurCollecte
```

- **1** · Le module de journalisation.
- **3** · requests, la bibliothèque qui envoie les requêtes HTTP.
- **5** · Importe l'adresse de la source et le délai maximal, définis dans config.py.
- **6** · Importe l'exception du projet.

### Constantes et réglages · ligne 8

```python
log = logging.getLogger(__name__)
```

- **8** · Crée le journal de ce module. \_\_name\_\_ vaut « src.collecte.api\_demande » : on sait d'où vient chaque message.

### Fonction `_erreur` · lignes 12 à 15

```python
def _erreur(message):
    """Écrit l'erreur dans le journal et retourne l'exception correspondante."""
    log.error(message)
    return ErreurCollecte(message)
```

- **12** · Une petite fonction utilitaire. Le \_ au début du nom signale qu'elle est interne au module.
- **13** · Docstring.
- **14** · Écrit le message d'erreur dans le journal…
- **15** · …et retourne l'exception, sans la lever : c'est l'appelant qui écrit raise. On évite ainsi de répéter ces deux lignes partout.

### Fonction `telecharger_demande` · lignes 18 à 45

```python
def telecharger_demande(url=URL_DEMANDE, timeout=TIMEOUT_SECONDES):
    """Télécharge le JSON de la demande d'électricité et le retourne en dictionnaire."""
    log.info("Téléchargement de la demande : %s", url)

    # 1. Envoyer la requête
    try:
        reponse = requests.get(url, timeout=timeout)
    except requests.exceptions.Timeout as erreur:
        raise _erreur(f"Délai dépassé ({timeout} s) pour {url}") from erreur
    except requests.exceptions.RequestException as erreur:
        raise _erreur(f"Impossible de joindre {url} : {erreur}") from erreur

    # 2. Vérifier le code de statut HTTP
    if reponse.status_code != 200:
        raise _erreur(f"Réponse HTTP {reponse.status_code} pour {url}")

    # 3. Décoder le JSON
    try:
        donnees = reponse.json()
    except ValueError as erreur:
        raise _erreur("Le contenu reçu n'est pas du JSON valide") from erreur

    # 4. Vérifier que la structure attendue est là
    if "details" not in donnees:
        raise _erreur("La clé 'details' est absente du JSON reçu")

    log.info("Réponse reçue : %d créneaux", len(donnees["details"]))
    return donnees
```

- **18** · La fonction de collecte. L'adresse et le délai ont des valeurs par défaut ; les tests peuvent en passer d'autres.
- **19** · Docstring : la fonction retourne un dictionnaire Python.
- **20** · Note dans le journal l'adresse interrogée. %s est remplacé par url.
- **22** · Commentaire : étape 1 sur 4.
- **23** · try ouvre un bloc dont on veut rattraper les erreurs.
- **24** · Envoie la requête GET. timeout coupe l'attente après 30 secondes.
- **25** · Cas 1 : le site n'a pas répondu à temps.
- **26** · On lève ErreurCollecte avec un message clair. « from erreur » garde l'erreur d'origine attachée, utile pour déboguer.
- **27** · Cas 2 : toute autre erreur réseau (pas d'Internet, adresse introuvable…). RequestException est la classe mère de toutes les erreurs de requests.
- **28** · Même traitement, avec le détail de l'erreur.
- **30** · Commentaire : étape 2.
- **31** · 200 veut dire « OK ». Tout autre code (404 introuvable, 500 erreur du serveur…) est un échec.
- **32** · On lève l'erreur en indiquant le code reçu.
- **34** · Commentaire : étape 3.
- **35** · Nouveau bloc try.
- **36** · Transforme le texte JSON de la réponse en dictionnaire Python.
- **37** · Si le texte n'est pas du JSON (une page HTML d'erreur, par exemple), json() lève ValueError.
- **38** · On la transforme en ErreurCollecte.
- **40** · Commentaire : étape 4.
- **41** · Vérifie que la clé « details », qui contient les mesures, est bien présente. Si Hydro-Québec change son format, on le sait tout de suite.
- **42** · Sinon, erreur claire.
- **44** · Tout s'est bien passé : on note le nombre de créneaux de 15 minutes reçus.
- **45** · Retourne le dictionnaire complet.

### Lancement direct du fichier · lignes 48 à 53

```python
if __name__ == "__main__":
    from src.journal import configurer_journal

    configurer_journal()
    donnees = telecharger_demande()
    print("Première mesure :", donnees["details"][0])
```

- **48** · Bloc exécuté seulement avec python -m src.collecte.api\_demande : un test manuel du module.
- **49** · Import fait ici, et non en haut, car il ne sert qu'au test manuel.
- **51** · Prépare le journal.
- **52** · Télécharge la demande.
- **53** · Affiche la première mesure pour vérifier le format à l'œil.
