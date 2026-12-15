# `src/collecte/erreurs.py` commenté ligne par ligne

[← Tous les fichiers](README.md) · 1. Entrée et collecte · 2 lignes · [le fichier dans le dépôt](../../src/collecte/erreurs.py)

| Ligne | Code | Ce que fait la ligne |
|---:|---|---|
| 1 | <code>class ErreurCollecte(Exception):</code> | Crée une exception propre au projet, en héritant d'Exception. Toutes les pannes de collecte deviennent cette seule erreur : le pipeline n'a qu'une exception à surveiller. |
| 2 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Levée quand une source ne peut pas être récupérée correctement.&quot;&quot;&quot;</code> | Docstring : dans quel cas l'exception est levée. |
