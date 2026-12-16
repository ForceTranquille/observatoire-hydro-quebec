# `src/commun/modele.py`

[← Tous les fichiers](README.md) · 1. Entrée et collecte · 28 lignes · [ouvrir le fichier](https://github.com/ForceTranquille/observatoire-hydro-quebec/blob/main/src/commun/modele.py)

Le fichier est présenté dans l'ordre, une unité à la fois : imports, constantes, puis chaque fonction. Sous chaque bloc de code, l'explication de chaque ligne, repérée par son numéro dans le fichier.

### Imports · ligne 1

```python
from typing import NamedTuple
```

- **1** · NamedTuple sert à créer une petite classe de données à champs nommés.

### Classe `Centrale` · lignes 4 à 23

```python
class Centrale(NamedTuple):
    """Une centrale hydroélectrique, telle que décrite dans le tableau de Wikipédia.

    Un NamedTuple est une classe immuable : une fois lue sur la page, une centrale ne change plus.
    """

    nom: str
    puissance_mw: float
    type: str = ""
    mise_en_service: str = ""
    region: str = ""

    def vers_dict(self):
        """Sérialise la centrale en dictionnaire, pour l'écrire dans un fichier JSON."""
        return self._asdict()

    @classmethod
    def depuis_dict(cls, donnees):
        """Désérialise une centrale lue dans un fichier JSON."""
        return cls(**donnees)
```

- **4** · La classe Centrale hérite de NamedTuple : c'est le modèle objet du projet.
- **5 à 8** · Docstring de la classe : elle est immuable, une centrale lue sur la page ne change plus. Une tentative de modification lève une erreur.
- **10** · Champ nom, de type texte. Les annotations (: str) documentent le type attendu.
- **11** · Champ puissance\_mw, un nombre décimal.
- **12** · Champ type, avec une valeur par défaut vide : il est facultatif.
- **13** · Champ mise\_en\_service, facultatif.
- **14** · Champ region, facultatif.
- **16** · Méthode de sérialisation : objet → dictionnaire, pour l'écrire en JSON (SERDER vu en classe).
- **17** · Docstring.
- **18** · \_asdict() est fourni par NamedTuple et retourne les champs dans un dictionnaire.
- **20** · @classmethod : la méthode reçoit la classe (cls) au lieu d'un objet. On l'appelle sur la classe : Centrale.depuis\_dict(…).
- **21** · Méthode de désérialisation : dictionnaire → objet.
- **22** · Docstring.
- **23** · Crée un objet Centrale avec les clés du dictionnaire comme arguments nommés.

### Fonction `capacite_totale` · lignes 26 à 28

```python
def capacite_totale(centrales):
    """Additionne la puissance installée d'une liste de centrales, en MW."""
    return sum(centrale.puissance_mw for centrale in centrales)
```

- **26** · Fonction qui calcule la puissance installée totale.
- **27** · Docstring.
- **28** · Additionne la puissance de chaque centrale. L'expression entre parenthèses est un générateur : il produit les valeurs une à une, sans créer de liste.
