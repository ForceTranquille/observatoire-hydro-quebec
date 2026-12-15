# `src/journal.py`

[← Tous les fichiers](README.md) · 1. Entrée et collecte · 34 lignes · [ouvrir le fichier](https://github.com/ForceTranquille/observatoire-hydro-quebec/blob/main/src/journal.py)

Le fichier est présenté dans l'ordre, une unité à la fois : imports, constantes, puis chaque fonction. Sous chaque bloc de code, l'explication de chaque ligne, repérée par son numéro dans le fichier.

### Imports · lignes 1 à 3

```python
import logging

from src.config import DOSSIER_LOGS
```

- **1** · logging est le module standard de Python pour écrire des messages de suivi (INFO, WARNING, ERROR…).
- **3** · Importe le dossier où ranger le fichier du journal.

### Constantes et réglages · lignes 6 à 10

```python
FORMAT = "%(asctime)s | %(levelname)-7s | %(name)-24s | %(message)s"
FORMAT_DATE = "%Y-%m-%d %H:%M:%S"

# Bibliothèques trop bavardes au niveau INFO : on ne garde que leurs avertissements et erreurs
BIBLIOTHEQUES_DISCRETES = ("kafka",)
```

- **6** · Le format de chaque ligne : date, niveau (sur 7 caractères), nom du module (sur 24) et message. Les largeurs fixes alignent les colonnes.
- **7** · Le format de la date : année-mois-jour heure:minutes:secondes.
- **9** · Commentaire : pourquoi certaines bibliothèques sont rendues discrètes.
- **10** · La liste des bibliothèques dont on cache les messages INFO. Kafka en écrit des dizaines par seconde.

### Fonction `configurer_journal` · lignes 13 à 34

```python
def configurer_journal(niveau=logging.INFO, dossier=DOSSIER_LOGS, nom_fichier="pipeline.log"):
    """Envoie les logs à la fois dans la console et dans un fichier. À appeler une seule fois."""
    dossier.mkdir(parents=True, exist_ok=True)
    formateur = logging.Formatter(FORMAT, FORMAT_DATE)

    fichier = logging.FileHandler(dossier / nom_fichier, encoding="utf-8")
    fichier.setFormatter(formateur)

    console = logging.StreamHandler()
    console.setFormatter(formateur)

    racine = logging.getLogger()
    for ancien in list(racine.handlers):
        racine.removeHandler(ancien)
        ancien.close()

    racine.setLevel(niveau)
    racine.addHandler(fichier)
    racine.addHandler(console)

    for bibliotheque in BIBLIOTHEQUES_DISCRETES:
        logging.getLogger(bibliotheque).setLevel(logging.WARNING)
```

- **13** · Définit la fonction, avec trois paramètres qui ont des valeurs par défaut : le niveau minimal, le dossier et le nom du fichier.
- **14** · Docstring : la fonction envoie les messages à deux endroits.
- **15** · Crée le dossier logs s'il n'existe pas (parents=True crée aussi les dossiers parents ; exist\_ok=True évite une erreur s'il existe déjà).
- **16** · Crée le formateur qui applique le format défini plus haut.
- **18** · Un gestionnaire (handler) qui écrit dans logs/pipeline.log, en UTF-8 pour garder les accents.
- **19** · Lui applique le format.
- **21** · Un second gestionnaire, qui écrit dans la console.
- **22** · Même format pour la console.
- **24** · Récupère le journal racine : tous les journaux des modules (logging.getLogger(\_\_name\_\_)) lui transmettent leurs messages.
- **25** · Parcourt les gestionnaires déjà installés. list() fait une copie, car on modifie la liste pendant la boucle.
- **26** · Retire l'ancien gestionnaire…
- **27** · …et le ferme. Appeler la fonction deux fois ne double donc pas chaque message.
- **29** · Fixe le niveau minimal : avec INFO, les messages DEBUG sont ignorés.
- **30** · Branche le gestionnaire du fichier.
- **31** · Branche celui de la console.
- **33** · Pour chaque bibliothèque bavarde…
- **34** · …on ne garde que ses avertissements et ses erreurs.
