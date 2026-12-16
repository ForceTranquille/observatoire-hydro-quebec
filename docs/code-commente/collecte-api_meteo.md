# `src/collecte/api_meteo.py`

[← Tous les fichiers](README.md) · 1. Entrée et collecte · 53 lignes · [ouvrir le fichier](https://github.com/ForceTranquille/observatoire-hydro-quebec/blob/main/src/collecte/api_meteo.py)

Le fichier est présenté dans l'ordre, une unité à la fois : imports, constantes, puis chaque fonction. Sous chaque bloc de code, l'explication de chaque ligne, repérée par son numéro dans le fichier.

### Imports · lignes 1 à 6

```python
import logging

import requests

from src.collecte.erreurs import journaliser_erreur
from src.commun.config import PARAMS_METEO, TIMEOUT_SECONDES, URL_METEO
```

- **1** · Le module de journalisation.
- **3** · requests, pour les requêtes HTTP.
- **5** · Importe journaliser\_erreur, partagée par les trois modules de collecte : elle écrit l'erreur dans le journal et retourne l'ErreurCollecte à lever.
- **6** · Les paramètres de la source météo, définis dans commun/config.py.

### Constantes et réglages · ligne 9

```python
log = logging.getLogger(__name__)
```

- **9** · Le journal de ce module.

### Fonction `telecharger_meteo` · lignes 12 à 43

```python
def telecharger_meteo(url=URL_METEO, params=PARAMS_METEO, timeout=TIMEOUT_SECONDES):
    """Télécharge la température horaire et retourne la réponse en dictionnaire."""
    log.info("Téléchargement de la météo : %s", url)

    # 1. Envoyer la requête, avec les paramètres
    try:
        reponse = requests.get(url, params=params, timeout=timeout)
    except requests.exceptions.Timeout as erreur:
        raise journaliser_erreur(log, f"Délai dépassé ({timeout} s) pour {url}") from erreur
    except requests.exceptions.RequestException as erreur:
        raise journaliser_erreur(log, f"Impossible de joindre {url} : {erreur}") from erreur

    # 2. Vérifier le code de statut HTTP
    if reponse.status_code != 200:
        raise journaliser_erreur(log, f"Réponse HTTP {reponse.status_code} pour {url}")

    # 3. Décoder le JSON
    try:
        donnees = reponse.json()
    except ValueError as erreur:
        raise journaliser_erreur(log, "Le contenu reçu n'est pas du JSON valide") from erreur

    # 4. Vérifier la structure : deux listes parallèles de même longueur
    horaire = donnees.get("hourly", {})
    if "time" not in horaire or "temperature_2m" not in horaire:
        raise journaliser_erreur(log, "Les listes 'hourly.time' et 'hourly.temperature_2m' sont absentes du JSON reçu")

    if len(horaire["time"]) != len(horaire["temperature_2m"]):
        raise journaliser_erreur(log, "Les listes d'heures et de températures n'ont pas la même longueur")

    log.info("Réponse reçue : %d heures", len(horaire["time"]))
    return donnees
```

- **12** · La fonction de collecte, avec l'adresse, les paramètres et le délai par défaut.
- **13** · Docstring.
- **14** · Note l'adresse interrogée.
- **16** · Commentaire : étape 1.
- **17** · Bloc try.
- **18** · params=params : requests ajoute les paramètres à l'adresse (latitude, longitude, fuseau…).
- **19** · Délai dépassé…
- **20** · …erreur claire.
- **21** · Autre erreur réseau…
- **22** · …erreur claire avec le détail.
- **24** · Commentaire : étape 2.
- **25** · Le code HTTP doit être 200.
- **26** · Sinon, erreur.
- **28** · Commentaire : étape 3.
- **29** · Bloc try.
- **30** · Décode le JSON.
- **31** · Contenu qui n'est pas du JSON…
- **32** · …erreur claire.
- **34** · Commentaire : la météo arrive en deux listes parallèles, les heures et les températures.
- **35** · Récupère la partie « hourly ». .get(…, {}) retourne un dictionnaire vide si elle manque, au lieu de planter.
- **36** · Les deux listes doivent exister…
- **37** · …sinon, erreur.
- **39** · Les deux listes doivent avoir la même longueur, sinon on associerait une température à la mauvaise heure.
- **40** · Sinon, erreur.
- **42** · Note le nombre d'heures reçues.
- **43** · Retourne le dictionnaire.

### Lancement direct du fichier · lignes 46 à 53

```python
if __name__ == "__main__":
    from src.commun.journal import configurer_journal

    configurer_journal()
    donnees = telecharger_meteo()
    horaire = donnees["hourly"]
    for heure, temperature in list(zip(horaire["time"], horaire["temperature_2m"]))[:5]:
        print(heure, temperature, "°C")
```

- **46** · Test manuel du module.
- **47** · Import du journal pour ce test.
- **49** · Prépare le journal.
- **50** · Télécharge la météo.
- **51** · Récupère la partie horaire.
- **52** · zip associe chaque heure à sa température ; [:5] garde les 5 premières paires.
- **53** · Affiche l'heure et la température.
