# `src/stockage.py` commenté ligne par ligne

[← Tous les fichiers](README.md) · 1. Entrée et collecte · 62 lignes · [le fichier dans le dépôt](../../src/stockage.py)

| Ligne | Code | Ce que fait la ligne |
|---:|---|---|
| 1 | <code>import json</code> | json, pour écrire et lire les fichiers JSON. |
| 2 | <code>import logging</code> | Le module de journalisation. |
| 3 | <code>from datetime import datetime</code> | datetime, pour la date et l'heure actuelles. |
| 4 | <code>from pathlib import Path</code> | Path, pour les chemins. |
| 7 | <code>log = logging.getLogger(__name__)</code> | Le journal de ce module. |
| 10 | <code>def formater_date_fichier(moment=None):</code> | Fonction qui fabrique la partie datée des noms de fichiers. |
| 11 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Retourne la date et l&#x27;heure au format AAAAMMJJ_HHMM, pratique dans un nom de fichier.&quot;&quot;&quot;</code> | Docstring. |
| 12 | <code>&nbsp;&nbsp;&nbsp;&nbsp;moment = moment or datetime.now()</code> | Si aucun moment n'est donné (None), on prend maintenant. Les tests passent une date fixe pour obtenir un résultat prévisible. |
| 13 | <code>&nbsp;&nbsp;&nbsp;&nbsp;return moment.strftime(&quot;%Y%m%d_%H%M&quot;)</code> | Formate en 20261214\_1815. Grâce à ce format, l'ordre alphabétique des fichiers est aussi l'ordre chronologique. |
| 16 | <code>def sauvegarder_json(donnees, dossier, prefixe, moment=None):</code> | Fonction qui écrit un fichier JSON daté. |
| 17 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Écrit les données dans un fichier JSON daté et retourne son chemin.&quot;&quot;&quot;</code> | Docstring. |
| 18 | <code>&nbsp;&nbsp;&nbsp;&nbsp;dossier = Path(dossier)</code> | Convertit le dossier en Path, au cas où on aurait passé du texte. |
| 19 | <code>&nbsp;&nbsp;&nbsp;&nbsp;dossier.mkdir(parents=True, exist_ok=True)</code> | Crée le dossier s'il n'existe pas. |
| 21 | <code>&nbsp;&nbsp;&nbsp;&nbsp;chemin = dossier / f&quot;{prefixe}_{formater_date_fichier(moment)}.json&quot;</code> | Construit le chemin, par exemple data/raw/demande\_20261214\_1815.json. |
| 23 | <code>&nbsp;&nbsp;&nbsp;&nbsp;with open(chemin, &quot;w&quot;, encoding=&quot;utf-8&quot;) as fichier:</code> | Ouvre le fichier en écriture ("w"), en UTF-8. with ferme le fichier automatiquement, même en cas d'erreur. |
| 24 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;json.dump(donnees, fichier, ensure_ascii=False, indent=2)</code> | Écrit les données. ensure\_ascii=False garde les accents lisibles ; indent=2 rend le fichier lisible par un humain. |
| 26 | <code>&nbsp;&nbsp;&nbsp;&nbsp;log.info(&quot;Fichier enregistré : %s&quot;, chemin.name)</code> | Note le nom du fichier créé. |
| 27 | <code>&nbsp;&nbsp;&nbsp;&nbsp;return chemin</code> | Retourne le chemin. |
| 30 | <code>def lire_json(chemin):</code> | Fonction qui relit un fichier JSON. |
| 31 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Relit un fichier JSON sauvegardé et retourne son contenu.&quot;&quot;&quot;</code> | Docstring. |
| 32 | <code>&nbsp;&nbsp;&nbsp;&nbsp;log.info(&quot;Lecture du fichier : %s&quot;, Path(chemin).name)</code> | Note le fichier lu. |
| 33 | <code>&nbsp;&nbsp;&nbsp;&nbsp;with open(chemin, encoding=&quot;utf-8&quot;) as fichier:</code> | Ouvre le fichier en lecture (le mode par défaut), en UTF-8. |
| 34 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return json.load(fichier)</code> | Lit le JSON et le retourne sous forme d'objets Python. |
| 37 | <code>def sauvegarder_csv(df, dossier, prefixe, moment=None):</code> | Fonction qui écrit un tableau pandas en CSV daté. |
| 38 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Écrit un DataFrame dans un fichier CSV daté et retourne son chemin.&quot;&quot;&quot;</code> | Docstring. |
| 39 | <code>&nbsp;&nbsp;&nbsp;&nbsp;dossier = Path(dossier)</code> | Convertit le dossier en Path. |
| 40 | <code>&nbsp;&nbsp;&nbsp;&nbsp;dossier.mkdir(parents=True, exist_ok=True)</code> | Crée le dossier s'il n'existe pas. |
| 42 | <code>&nbsp;&nbsp;&nbsp;&nbsp;chemin = dossier / f&quot;{prefixe}_{formater_date_fichier(moment)}.csv&quot;</code> | Construit le chemin, par exemple data/processed/observatoire\_20261214\_1815.csv. |
| 43 | <code>&nbsp;&nbsp;&nbsp;&nbsp;df.to_csv(chemin, index=False, encoding=&quot;utf-8-sig&quot;)</code> | Écrit le CSV. index=False n'écrit pas la colonne de numéros de ligne ; utf-8-sig ajoute une marque (BOM) qui fait afficher les accents correctement dans Excel. |
| 45 | <code>&nbsp;&nbsp;&nbsp;&nbsp;log.info(&quot;Fichier enregistré : %s (%d lignes)&quot;, chemin.name, len(df))</code> | Note le fichier et son nombre de lignes. |
| 46 | <code>&nbsp;&nbsp;&nbsp;&nbsp;return chemin</code> | Retourne le chemin. |
| 49 | <code>def dernier_fichier(dossier, prefixe, extension=&quot;json&quot;):</code> | Fonction qui trouve le fichier le plus récent d'un type donné. |
| 50 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Retourne le fichier le plus récent du préfixe donné, ou None s&#x27;il n&#x27;y en a aucun.&quot;&quot;&quot;</code> | Docstring. |
| 51 | <code>&nbsp;&nbsp;&nbsp;&nbsp;fichiers = sorted(Path(dossier).glob(f&quot;{prefixe}_*.{extension}&quot;))</code> | glob cherche les fichiers qui correspondent au motif, par exemple demande\_\*.json ; sorted les range par nom, donc par date. |
| 52 | <code>&nbsp;&nbsp;&nbsp;&nbsp;return fichiers[-1] if fichiers else None</code> | Retourne le dernier de la liste, le plus récent, ou None si la liste est vide. |
| 55 | <code>if __name__ == &quot;__main__&quot;:</code> | Test manuel du module. |
| 56 | <code>&nbsp;&nbsp;&nbsp;&nbsp;from src.collecte.api_demande import telecharger_demande</code> | Importe la collecte de la demande. |
| 57 | <code>&nbsp;&nbsp;&nbsp;&nbsp;from src.config import DOSSIER_RAW</code> | Importe le dossier de la zone brute. |
| 58 | <code>&nbsp;&nbsp;&nbsp;&nbsp;from src.journal import configurer_journal</code> | Importe la préparation du journal. |
| 60 | <code>&nbsp;&nbsp;&nbsp;&nbsp;configurer_journal()</code> | Prépare le journal. |
| 61 | <code>&nbsp;&nbsp;&nbsp;&nbsp;donnees = telecharger_demande()</code> | Télécharge la demande. |
| 62 | <code>&nbsp;&nbsp;&nbsp;&nbsp;sauvegarder_json(donnees, DOSSIER_RAW, &quot;demande&quot;)</code> | La sauvegarde dans la zone brute. |
