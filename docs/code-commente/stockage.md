# `src/stockage/fichiers.py`

[← Tous les fichiers](README.md) · 1. Entrée et collecte · 62 lignes · [ouvrir le fichier](https://github.com/ForceTranquille/observatoire-hydro-quebec/blob/main/src/stockage/fichiers.py)

Le fichier est présenté dans l'ordre, une unité à la fois : imports, constantes, puis chaque fonction. Sous chaque bloc de code, l'explication de chaque ligne, repérée par son numéro dans le fichier.

### Imports · lignes 1 à 4

```python
import json
import logging
from datetime import datetime
from pathlib import Path
```

- **1** · json, pour écrire et lire les fichiers JSON.
- **2** · Le module de journalisation.
- **3** · datetime, pour la date et l'heure actuelles.
- **4** · Path, pour les chemins.

### Constantes et réglages · ligne 7

```python
log = logging.getLogger(__name__)
```

- **7** · Le journal de ce module.

### Fonction `formater_date_fichier` · lignes 10 à 13

```python
def formater_date_fichier(moment=None):
    """Retourne la date et l'heure au format AAAAMMJJ_HHMM, pratique dans un nom de fichier."""
    moment = moment or datetime.now()
    return moment.strftime("%Y%m%d_%H%M")
```

- **10** · Fonction qui fabrique la partie datée des noms de fichiers.
- **11** · Docstring.
- **12** · Si aucun moment n'est donné (None), on prend maintenant. Les tests passent une date fixe pour obtenir un résultat prévisible.
- **13** · Formate en 20261214\_1815. Grâce à ce format, l'ordre alphabétique des fichiers est aussi l'ordre chronologique.

### Fonction `sauvegarder_json` · lignes 16 à 27

```python
def sauvegarder_json(donnees, dossier, prefixe, moment=None):
    """Écrit les données dans un fichier JSON daté et retourne son chemin."""
    dossier = Path(dossier)
    dossier.mkdir(parents=True, exist_ok=True)

    chemin = dossier / f"{prefixe}_{formater_date_fichier(moment)}.json"

    with open(chemin, "w", encoding="utf-8") as fichier:
        json.dump(donnees, fichier, ensure_ascii=False, indent=2)

    log.info("Fichier enregistré : %s", chemin.name)
    return chemin
```

- **16** · Fonction qui écrit un fichier JSON daté.
- **17** · Docstring.
- **18** · Convertit le dossier en Path, au cas où on aurait passé du texte.
- **19** · Crée le dossier s'il n'existe pas.
- **21** · Construit le chemin, par exemple data/raw/demande\_20261214\_1815.json.
- **23** · Ouvre le fichier en écriture ("w"), en UTF-8. with ferme le fichier automatiquement, même en cas d'erreur.
- **24** · Écrit les données. ensure\_ascii=False garde les accents lisibles ; indent=2 rend le fichier lisible par un humain.
- **26** · Note le nom du fichier créé.
- **27** · Retourne le chemin.

### Fonction `lire_json` · lignes 30 à 34

```python
def lire_json(chemin):
    """Relit un fichier JSON sauvegardé et retourne son contenu."""
    log.info("Lecture du fichier : %s", Path(chemin).name)
    with open(chemin, encoding="utf-8") as fichier:
        return json.load(fichier)
```

- **30** · Fonction qui relit un fichier JSON.
- **31** · Docstring.
- **32** · Note le fichier lu.
- **33** · Ouvre le fichier en lecture (le mode par défaut), en UTF-8.
- **34** · Lit le JSON et le retourne sous forme d'objets Python.

### Fonction `sauvegarder_csv` · lignes 37 à 46

```python
def sauvegarder_csv(df, dossier, prefixe, moment=None):
    """Écrit un DataFrame dans un fichier CSV daté et retourne son chemin."""
    dossier = Path(dossier)
    dossier.mkdir(parents=True, exist_ok=True)

    chemin = dossier / f"{prefixe}_{formater_date_fichier(moment)}.csv"
    df.to_csv(chemin, index=False, encoding="utf-8-sig")

    log.info("Fichier enregistré : %s (%d lignes)", chemin.name, len(df))
    return chemin
```

- **37** · Fonction qui écrit un tableau pandas en CSV daté.
- **38** · Docstring.
- **39** · Convertit le dossier en Path.
- **40** · Crée le dossier s'il n'existe pas.
- **42** · Construit le chemin, par exemple data/processed/observatoire\_20261214\_1815.csv.
- **43** · Écrit le CSV. index=False n'écrit pas la colonne de numéros de ligne ; utf-8-sig ajoute une marque (BOM) qui fait afficher les accents correctement dans Excel.
- **45** · Note le fichier et son nombre de lignes.
- **46** · Retourne le chemin.

### Fonction `dernier_fichier` · lignes 49 à 52

```python
def dernier_fichier(dossier, prefixe, extension="json"):
    """Retourne le fichier le plus récent du préfixe donné, ou None s'il n'y en a aucun."""
    fichiers = sorted(Path(dossier).glob(f"{prefixe}_*.{extension}"))
    return fichiers[-1] if fichiers else None
```

- **49** · Fonction qui trouve le fichier le plus récent d'un type donné.
- **50** · Docstring.
- **51** · glob cherche les fichiers qui correspondent au motif, par exemple demande\_\*.json ; sorted les range par nom, donc par date.
- **52** · Retourne le dernier de la liste, le plus récent, ou None si la liste est vide.

### Lancement direct du fichier · lignes 55 à 62

```python
if __name__ == "__main__":
    from src.collecte.api_demande import telecharger_demande
    from src.commun.config import DOSSIER_RAW
    from src.commun.journal import configurer_journal

    configurer_journal()
    donnees = telecharger_demande()
    sauvegarder_json(donnees, DOSSIER_RAW, "demande")
```

- **55** · Test manuel du module.
- **56** · Importe la collecte de la demande.
- **57** · Importe le dossier de la zone brute.
- **58** · Importe la préparation du journal.
- **60** · Prépare le journal.
- **61** · Télécharge la demande.
- **62** · La sauvegarde dans la zone brute.
