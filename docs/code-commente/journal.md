# `src/commun/journal.py`

[← Tous les fichiers](README.md) · 1. Entrée et collecte · 40 lignes · [ouvrir le fichier](https://github.com/ForceTranquille/observatoire-hydro-quebec/blob/main/src/commun/journal.py)

Le fichier est présenté dans l'ordre, une unité à la fois : imports, constantes, puis chaque fonction. Sous chaque bloc de code, l'explication de chaque ligne, repérée par son numéro dans le fichier.

### Imports · lignes 1 à 3

```python
import logging

from src.commun.config import DOSSIER_LOGS
```

- **1** · logging est le module standard de Python pour écrire des messages de suivi (INFO, WARNING, ERROR…).
- **3** · Importe le dossier où ranger le fichier du journal.

### Constantes et réglages · lignes 6 à 11

```python
FORMAT = "%(asctime)s | %(levelname)-7s | %(name)-24s | %(message)s"
FORMAT_DATE = "%Y-%m-%d %H:%M:%S"
FORMAT_CONSOLE_COURT = "        ! %(message)s"  # console du pipeline : avertissements et erreurs seulement

# Bibliothèques trop bavardes au niveau INFO : on ne garde que leurs avertissements et erreurs
BIBLIOTHEQUES_DISCRETES = ("kafka",)
```

- **6** · Le format de chaque ligne : date, niveau (sur 7 caractères), nom du module (sur 24) et message. Les largeurs fixes alignent les colonnes.
- **7** · Le format de la date : année-mois-jour heure:minutes:secondes.
- **8** · Un format court pour la console du pipeline : seulement le message, décalé sous la section en cours, précédé d'un point d'exclamation.
- **10** · Commentaire : pourquoi certaines bibliothèques sont rendues discrètes.
- **11** · La liste des bibliothèques dont on cache les messages INFO. Kafka en écrit des dizaines par seconde.

### Fonction `configurer_journal` · lignes 14 à 40

```python
def configurer_journal(niveau=logging.INFO, dossier=DOSSIER_LOGS, nom_fichier="pipeline.log", console=logging.INFO):
    """Envoie les logs dans un fichier et dans la console. À appeler une seule fois.

    Le fichier reçoit tout à partir de `niveau`. La console peut être plus discrète : avec
    console=logging.WARNING, elle n'affiche que les avertissements et les erreurs, en une ligne courte.
    """
    dossier.mkdir(parents=True, exist_ok=True)
    formateur = logging.Formatter(FORMAT, FORMAT_DATE)

    fichier = logging.FileHandler(dossier / nom_fichier, encoding="utf-8")
    fichier.setFormatter(formateur)

    sortie = logging.StreamHandler()
    sortie.setLevel(console)
    sortie.setFormatter(formateur if console <= logging.INFO else logging.Formatter(FORMAT_CONSOLE_COURT))

    racine = logging.getLogger()
    for ancien in list(racine.handlers):
        racine.removeHandler(ancien)
        ancien.close()

    racine.setLevel(niveau)
    racine.addHandler(fichier)
    racine.addHandler(sortie)

    for bibliotheque in BIBLIOTHEQUES_DISCRETES:
        logging.getLogger(bibliotheque).setLevel(logging.WARNING)
```

- **14** · Définit la fonction, avec quatre paramètres qui ont des valeurs par défaut : le niveau minimal, le dossier, le nom du fichier et le niveau de la console.
- **15 à 19** · Docstring : le fichier reçoit tout, la console peut n'afficher que les avertissements et les erreurs.
- **20** · Crée le dossier logs s'il n'existe pas (parents=True crée aussi les dossiers parents ; exist\_ok=True évite une erreur s'il existe déjà).
- **21** · Crée le formateur qui applique le format défini plus haut.
- **23** · Un gestionnaire (handler) qui écrit dans logs/pipeline.log, en UTF-8 pour garder les accents.
- **24** · Lui applique le format.
- **26** · Un second gestionnaire, qui écrit dans la console. Il s'appelle sortie pour ne pas le confondre avec le paramètre console.
- **27** · Il ne laisse passer que les messages du niveau console ou plus graves.
- **28** · Format complet si la console montre tout (INFO), format court si elle ne montre que les avertissements.
- **30** · Récupère le journal racine : tous les journaux des modules (logging.getLogger(\_\_name\_\_)) lui transmettent leurs messages.
- **31** · Parcourt les gestionnaires déjà installés. list() fait une copie, car on modifie la liste pendant la boucle.
- **32** · Retire l'ancien gestionnaire…
- **33** · …et le ferme. Appeler la fonction deux fois ne double donc pas chaque message.
- **35** · Fixe le niveau minimal : avec INFO, les messages DEBUG sont ignorés.
- **36** · Branche le gestionnaire du fichier.
- **37** · Branche celui de la console.
- **39** · Pour chaque bibliothèque bavarde…
- **40** · …on ne garde que ses avertissements et ses erreurs.
