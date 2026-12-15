# `src/modele.py` commenté ligne par ligne

[← Tous les fichiers](README.md) · 1. Entrée et collecte · 28 lignes · [le fichier dans le dépôt](../../src/modele.py)

| Ligne | Code | Ce que fait la ligne |
|---:|---|---|
| 1 | <code>from typing import NamedTuple</code> | NamedTuple sert à créer une petite classe de données à champs nommés. |
| 4 | <code>class Centrale(NamedTuple):</code> | La classe Centrale hérite de NamedTuple : c'est le modèle objet du projet. |
| 5–8 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Une centrale hydroélectrique, telle que décrite dans le tableau de Wikipédia.<br><br>&nbsp;&nbsp;&nbsp;&nbsp;Un NamedTuple est une classe immuable : une fois lue sur la page, une centrale ne change plus.<br>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;</code> | Docstring de la classe : elle est immuable, une centrale lue sur la page ne change plus. Une tentative de modification lève une erreur. |
| 10 | <code>&nbsp;&nbsp;&nbsp;&nbsp;nom: str</code> | Champ nom, de type texte. Les annotations (: str) documentent le type attendu. |
| 11 | <code>&nbsp;&nbsp;&nbsp;&nbsp;puissance_mw: float</code> | Champ puissance\_mw, un nombre décimal. |
| 12 | <code>&nbsp;&nbsp;&nbsp;&nbsp;type: str = &quot;&quot;</code> | Champ type, avec une valeur par défaut vide : il est facultatif. |
| 13 | <code>&nbsp;&nbsp;&nbsp;&nbsp;mise_en_service: str = &quot;&quot;</code> | Champ mise\_en\_service, facultatif. |
| 14 | <code>&nbsp;&nbsp;&nbsp;&nbsp;region: str = &quot;&quot;</code> | Champ region, facultatif. |
| 16 | <code>&nbsp;&nbsp;&nbsp;&nbsp;def vers_dict(self):</code> | Méthode de sérialisation : objet → dictionnaire, pour l'écrire en JSON (SERDER vu en classe). |
| 17 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Sérialise la centrale en dictionnaire, pour l&#x27;écrire dans un fichier JSON.&quot;&quot;&quot;</code> | Docstring. |
| 18 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return self._asdict()</code> | \_asdict() est fourni par NamedTuple et retourne les champs dans un dictionnaire. |
| 20 | <code>&nbsp;&nbsp;&nbsp;&nbsp;@classmethod</code> | @classmethod : la méthode reçoit la classe (cls) au lieu d'un objet. On l'appelle sur la classe : Centrale.depuis\_dict(…). |
| 21 | <code>&nbsp;&nbsp;&nbsp;&nbsp;def depuis_dict(cls, donnees):</code> | Méthode de désérialisation : dictionnaire → objet. |
| 22 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Désérialise une centrale lue dans un fichier JSON.&quot;&quot;&quot;</code> | Docstring. |
| 23 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return cls(**donnees)</code> | Crée un objet Centrale avec les clés du dictionnaire comme arguments nommés. |
| 26 | <code>def capacite_totale(centrales):</code> | Fonction qui calcule la puissance installée totale. |
| 27 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Additionne la puissance installée d&#x27;une liste de centrales, en MW.&quot;&quot;&quot;</code> | Docstring. |
| 28 | <code>&nbsp;&nbsp;&nbsp;&nbsp;return sum(centrale.puissance_mw for centrale in centrales)</code> | Additionne la puissance de chaque centrale. L'expression entre parenthèses est un générateur : il produit les valeurs une à une, sans créer de liste. |
