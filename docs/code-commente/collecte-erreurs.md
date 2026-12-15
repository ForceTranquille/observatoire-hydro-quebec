# `src/collecte/erreurs.py`

[← Tous les fichiers](README.md) · 1. Entrée et collecte · 8 lignes · [ouvrir le fichier](https://github.com/ForceTranquille/observatoire-hydro-quebec/blob/main/src/collecte/erreurs.py)

Le fichier est présenté dans l'ordre, une unité à la fois : imports, constantes, puis chaque fonction. Sous chaque bloc de code, l'explication de chaque ligne, repérée par son numéro dans le fichier.

### Classe `ErreurCollecte` · lignes 1 à 2

```python
class ErreurCollecte(Exception):
    """Levée quand une source ne peut pas être récupérée correctement."""
```

- **1** · Crée une exception propre au projet, en héritant d'Exception. Toutes les pannes de collecte deviennent cette seule erreur : le pipeline n'a qu'une exception à surveiller.
- **2** · Docstring : dans quel cas l'exception est levée.

### Fonction `journaliser_erreur` · lignes 5 à 8

```python
def journaliser_erreur(journal, message):
    """Écrit l'erreur dans le journal du module appelant et retourne l'ErreurCollecte à lever."""
    journal.error(message)
    return ErreurCollecte(message)
```

- **5** · Une fonction partagée par les trois modules de collecte. Elle reçoit le journal du module appelant, pour que le message indique d'où vient la panne.
- **6** · Docstring : ce que fait la fonction.
- **7** · Écrit le message au niveau ERROR dans ce journal.
- **8** · Retourne l'exception sans la lever : c'est l'appelant qui écrit raise journaliser\_erreur(log, …). On garde ainsi une seule copie de ces deux lignes au lieu de trois.
