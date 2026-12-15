# `src/collecte/api_meteo.py`

[← Tous les fichiers](README.md) · 1. Entrée et collecte · 59 lignes · [ouvrir le fichier](https://github.com/ForceTranquille/observatoire-hydro-quebec/blob/main/src/collecte/api_meteo.py)

Le fichier est présenté dans l'ordre, une unité à la fois : imports, constantes, puis chaque fonction. Sous chaque bloc de code, l'explication de chaque ligne, repérée par son numéro dans le fichier.

### Imports · lignes 1 à 6

```python
import logging

import requests

from src.collecte.erreurs import ErreurCollecte
from src.config import PARAMS_METEO, TIMEOUT_SECONDES, URL_METEO
```

- **1** · Le module de journalisation.
- **3** · requests, pour les requêtes HTTP.
- **5** · L'exception du projet.
- **6** · Les paramètres de la source météo, définis dans config.py.

### Constantes et réglages · ligne 9

```python
log = logging.getLogger(__name__)
```

- **9** · Le journal de ce module.

### Fonction `_erreur` · lignes 12 à 15

```python
def _erreur(message):
    """Écrit l'erreur dans le journal et retourne l'exception correspondante."""
    log.error(message)
    return ErreurCollecte(message)
```

- **12** · Même fonction utilitaire que dans api\_demande.
- **13** · Docstring.
- **14** · Écrit le message dans le journal…
- **15** · …et retourne l'exception, que l'appelant lèvera.

### Fonction `telecharger_meteo` · lignes 18 à 49

```python
def telecharger_meteo(url=URL_METEO, params=PARAMS_METEO, timeout=TIMEOUT_SECONDES):
    """Télécharge la température horaire et retourne la réponse en dictionnaire."""
    log.info("Téléchargement de la météo : %s", url)

    # 1. Envoyer la requête, avec les paramètres
    try:
        reponse = requests.get(url, params=params, timeout=timeout)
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

    # 4. Vérifier la structure : deux listes parallèles de même longueur
    horaire = donnees.get("hourly", {})
    if "time" not in horaire or "temperature_2m" not in horaire:
        raise _erreur("Les listes 'hourly.time' et 'hourly.temperature_2m' sont absentes du JSON reçu")

    if len(horaire["time"]) != len(horaire["temperature_2m"]):
        raise _erreur("Les listes d'heures et de températures n'ont pas la même longueur")

    log.info("Réponse reçue : %d heures", len(horaire["time"]))
    return donnees
```

- **18** · La fonction de collecte, avec l'adresse, les paramètres et le délai par défaut.
- **19** · Docstring.
- **20** · Note l'adresse interrogée.
- **22** · Commentaire : étape 1.
- **23** · Bloc try.
- **24** · params=params : requests ajoute les paramètres à l'adresse (latitude, longitude, fuseau…).
- **25** · Délai dépassé…
- **26** · …erreur claire.
- **27** · Autre erreur réseau…
- **28** · …erreur claire avec le détail.
- **30** · Commentaire : étape 2.
- **31** · Le code HTTP doit être 200.
- **32** · Sinon, erreur.
- **34** · Commentaire : étape 3.
- **35** · Bloc try.
- **36** · Décode le JSON.
- **37** · Contenu qui n'est pas du JSON…
- **38** · …erreur claire.
- **40** · Commentaire : la météo arrive en deux listes parallèles, les heures et les températures.
- **41** · Récupère la partie « hourly ». .get(…, {}) retourne un dictionnaire vide si elle manque, au lieu de planter.
- **42** · Les deux listes doivent exister…
- **43** · …sinon, erreur.
- **45** · Les deux listes doivent avoir la même longueur, sinon on associerait une température à la mauvaise heure.
- **46** · Sinon, erreur.
- **48** · Note le nombre d'heures reçues.
- **49** · Retourne le dictionnaire.

### Lancement direct du fichier · lignes 52 à 59

```python
if __name__ == "__main__":
    from src.journal import configurer_journal

    configurer_journal()
    donnees = telecharger_meteo()
    horaire = donnees["hourly"]
    for heure, temperature in list(zip(horaire["time"], horaire["temperature_2m"]))[:5]:
        print(heure, temperature, "°C")
```

- **52** · Test manuel du module.
- **53** · Import du journal pour ce test.
- **55** · Prépare le journal.
- **56** · Télécharge la météo.
- **57** · Récupère la partie horaire.
- **58** · zip associe chaque heure à sa température ; [:5] garde les 5 premières paires.
- **59** · Affiche l'heure et la température.
