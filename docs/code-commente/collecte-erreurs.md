# `src/collecte/erreurs.py`

[← Tous les fichiers](README.md) · 1. Entrée et collecte · 2 lignes · [ouvrir le fichier](https://github.com/ForceTranquille/observatoire-hydro-quebec/blob/main/src/collecte/erreurs.py)

Le fichier est présenté dans l'ordre, une unité à la fois : imports, constantes, puis chaque fonction. Sous chaque bloc de code, l'explication de chaque ligne, repérée par son numéro dans le fichier.

### Classe `ErreurCollecte` · lignes 1 à 2

```python
class ErreurCollecte(Exception):
    """Levée quand une source ne peut pas être récupérée correctement."""
```

- **1** · Crée une exception propre au projet, en héritant d'Exception. Toutes les pannes de collecte deviennent cette seule erreur : le pipeline n'a qu'une exception à surveiller.
- **2** · Docstring : dans quel cas l'exception est levée.
