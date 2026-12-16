# `mod_main.py`

[← Tous les fichiers](README.md) · 1. Entrée et collecte · 36 lignes · [ouvrir le fichier](https://github.com/ForceTranquille/observatoire-hydro-quebec/blob/main/mod_main.py)

Le fichier est présenté dans l'ordre, une unité à la fois : imports, constantes, puis chaque fonction. Sous chaque bloc de code, l'explication de chaque ligne, repérée par son numéro dans le fichier.

### Présentation du module · lignes 1 à 6

```python
"""Point d'entrée du projet.

    python mod_main.py             pipeline complet : collecte, qualité, consolidation, chargement
    python mod_main.py consommer   lit les mesures publiées dans Kafka et les range dans MongoDB
    python mod_main.py aws         ETL sur AWS : S3, crawler Glue, Athena (session Learner Lab active)
"""
```

- **1 à 6** · Docstring du module : le texte entre triples guillemets décrit le fichier. Ici, il sert de mode d'emploi : les trois commandes possibles et ce que chacune fait.

### Imports · lignes 8 à 14

```python
import argparse
import sys

from src import etl_aws
from src.flux import consommateur
from src.commun.journal import configurer_journal
from src.pipeline import main as executer_pipeline
```

- **8** · argparse est la bibliothèque standard de Python pour lire les arguments tapés après le nom du programme (ici « consommer » ou « aws »).
- **9** · sys donne accès à l'interpréteur ; on s'en sert à la dernière ligne pour renvoyer le code de sortie à Windows.
- **11** · Importe le module de l'ETL sur AWS (S3, Glue, Athena), lancé par la commande « aws ».
- **12** · Importe le consommateur Kafka, lancé par la commande « consommer ».
- **13** · Importe la fonction qui prépare le journal (console + fichier logs/pipeline.log).
- **14** · Importe la fonction main du pipeline sous un autre nom, executer\_pipeline, pour ne pas la confondre avec le main de ce fichier.

### Fonction `main` · lignes 17 à 32

```python
def main(arguments=None):
    """Lance la commande demandée et retourne son code de sortie."""
    analyseur = argparse.ArgumentParser(description="Observatoire Hydro-Québec")
    analyseur.add_argument(
        "commande", nargs="?", default="pipeline", choices=["pipeline", "consommer", "aws"],
        help="pipeline (par défaut), consommer ou aws",
    )
    commande = analyseur.parse_args(arguments).commande

    if commande == "consommer":
        configurer_journal()
        return consommateur.main()
    if commande == "aws":
        configurer_journal()
        return etl_aws.main()
    return executer_pipeline()
```

- **17** · Définit la fonction principale. Le paramètre arguments vaut None en usage normal (argparse lit alors la ligne de commande) ; les tests lui passent une liste, par exemple ["aws"].
- **18** · Docstring : la fonction lance une commande et retourne son code de sortie (0 = succès, 1 = échec).
- **19** · Crée l'analyseur d'arguments, avec une description affichée par python mod\_main.py --help.
- **20** · Déclare l'argument attendu. L'appel continue sur les lignes suivantes.
- **21** · « commande » est un argument positionnel ; nargs="?" le rend facultatif, default="pipeline" donne sa valeur s'il est absent, et choices refuse toute autre valeur avec un message d'erreur clair.
- **22** · Le texte d'aide affiché pour cet argument.
- **23** · Ferme l'appel à add\_argument.
- **24** · Lit les arguments, puis garde seulement la commande choisie.
- **26** · Si l'utilisateur a demandé « consommer »…
- **27** · …on prépare d'abord le journal, pour voir les messages du consommateur…
- **28** · …puis on lance le consommateur Kafka et on retourne son code de sortie.
- **29** · Même logique pour la commande « aws ».
- **30** · Le journal est préparé avant toute chose.
- **31** · Lance l'ETL sur AWS et retourne son code de sortie.
- **32** · Aucune des deux : c'est le pipeline complet. Il prépare lui-même son journal, c'est pourquoi on ne l'appelle pas ici.

### Lancement direct du fichier · lignes 35 à 36

```python
if __name__ == "__main__":
    sys.exit(main())
```

- **35** · Cette condition n'est vraie que si le fichier est lancé directement (python mod\_main.py), pas s'il est importé par un test.
- **36** · Appelle main() et transmet son résultat à sys.exit : Windows et le Planificateur de tâches reçoivent 0 ou 1 et savent si l'exécution a réussi.
