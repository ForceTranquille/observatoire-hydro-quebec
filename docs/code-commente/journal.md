# `src/journal.py` commenté ligne par ligne

[← Tous les fichiers](README.md) · 1. Entrée et collecte · 34 lignes · [le fichier dans le dépôt](../../src/journal.py)

| Ligne | Code | Ce que fait la ligne |
|---:|---|---|
| 1 | <code>import logging</code> | logging est le module standard de Python pour écrire des messages de suivi (INFO, WARNING, ERROR…). |
| 3 | <code>from src.config import DOSSIER_LOGS</code> | Importe le dossier où ranger le fichier du journal. |
| 6 | <code>FORMAT = &quot;%(asctime)s &#124; %(levelname)-7s &#124; %(name)-24s &#124; %(message)s&quot;</code> | Le format de chaque ligne : date, niveau (sur 7 caractères), nom du module (sur 24) et message. Les largeurs fixes alignent les colonnes. |
| 7 | <code>FORMAT_DATE = &quot;%Y-%m-%d %H:%M:%S&quot;</code> | Le format de la date : année-mois-jour heure:minutes:secondes. |
| 9 | <code># Bibliothèques trop bavardes au niveau INFO : on ne garde que leurs avertissements et erreurs</code> | Commentaire : pourquoi certaines bibliothèques sont rendues discrètes. |
| 10 | <code>BIBLIOTHEQUES_DISCRETES = (&quot;kafka&quot;,)</code> | La liste des bibliothèques dont on cache les messages INFO. Kafka en écrit des dizaines par seconde. |
| 13 | <code>def configurer_journal(niveau=logging.INFO, dossier=DOSSIER_LOGS, nom_fichier=&quot;pipeline.log&quot;):</code> | Définit la fonction, avec trois paramètres qui ont des valeurs par défaut : le niveau minimal, le dossier et le nom du fichier. |
| 14 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Envoie les logs à la fois dans la console et dans un fichier. À appeler une seule fois.&quot;&quot;&quot;</code> | Docstring : la fonction envoie les messages à deux endroits. |
| 15 | <code>&nbsp;&nbsp;&nbsp;&nbsp;dossier.mkdir(parents=True, exist_ok=True)</code> | Crée le dossier logs s'il n'existe pas (parents=True crée aussi les dossiers parents ; exist\_ok=True évite une erreur s'il existe déjà). |
| 16 | <code>&nbsp;&nbsp;&nbsp;&nbsp;formateur = logging.Formatter(FORMAT, FORMAT_DATE)</code> | Crée le formateur qui applique le format défini plus haut. |
| 18 | <code>&nbsp;&nbsp;&nbsp;&nbsp;fichier = logging.FileHandler(dossier / nom_fichier, encoding=&quot;utf-8&quot;)</code> | Un gestionnaire (handler) qui écrit dans logs/pipeline.log, en UTF-8 pour garder les accents. |
| 19 | <code>&nbsp;&nbsp;&nbsp;&nbsp;fichier.setFormatter(formateur)</code> | Lui applique le format. |
| 21 | <code>&nbsp;&nbsp;&nbsp;&nbsp;console = logging.StreamHandler()</code> | Un second gestionnaire, qui écrit dans la console. |
| 22 | <code>&nbsp;&nbsp;&nbsp;&nbsp;console.setFormatter(formateur)</code> | Même format pour la console. |
| 24 | <code>&nbsp;&nbsp;&nbsp;&nbsp;racine = logging.getLogger()</code> | Récupère le journal racine : tous les journaux des modules (logging.getLogger(\_\_name\_\_)) lui transmettent leurs messages. |
| 25 | <code>&nbsp;&nbsp;&nbsp;&nbsp;for ancien in list(racine.handlers):</code> | Parcourt les gestionnaires déjà installés. list() fait une copie, car on modifie la liste pendant la boucle. |
| 26 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;racine.removeHandler(ancien)</code> | Retire l'ancien gestionnaire… |
| 27 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;ancien.close()</code> | …et le ferme. Appeler la fonction deux fois ne double donc pas chaque message. |
| 29 | <code>&nbsp;&nbsp;&nbsp;&nbsp;racine.setLevel(niveau)</code> | Fixe le niveau minimal : avec INFO, les messages DEBUG sont ignorés. |
| 30 | <code>&nbsp;&nbsp;&nbsp;&nbsp;racine.addHandler(fichier)</code> | Branche le gestionnaire du fichier. |
| 31 | <code>&nbsp;&nbsp;&nbsp;&nbsp;racine.addHandler(console)</code> | Branche celui de la console. |
| 33 | <code>&nbsp;&nbsp;&nbsp;&nbsp;for bibliotheque in BIBLIOTHEQUES_DISCRETES:</code> | Pour chaque bibliothèque bavarde… |
| 34 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;logging.getLogger(bibliotheque).setLevel(logging.WARNING)</code> | …on ne garde que ses avertissements et ses erreurs. |
