# `mod_main.py` commenté ligne par ligne

[← Tous les fichiers](README.md) · 1. Entrée et collecte · 36 lignes · [le fichier dans le dépôt](../../mod_main.py)

| Ligne | Code | Ce que fait la ligne |
|---:|---|---|
| 1–6 | <code>&quot;&quot;&quot;Point d&#x27;entrée du projet.<br><br>&nbsp;&nbsp;&nbsp;&nbsp;python mod_main.py             pipeline complet : collecte, qualité, consolidation, chargement<br>&nbsp;&nbsp;&nbsp;&nbsp;python mod_main.py consommer   lit les mesures publiées dans Kafka et les range dans MongoDB<br>&nbsp;&nbsp;&nbsp;&nbsp;python mod_main.py aws         ETL sur AWS : S3, crawler Glue, Athena (session Learner Lab active)<br>&quot;&quot;&quot;</code> | Docstring du module : le texte entre triples guillemets décrit le fichier. Ici, il sert de mode d'emploi : les trois commandes possibles et ce que chacune fait. |
| 8 | <code>import argparse</code> | argparse est la bibliothèque standard de Python pour lire les arguments tapés après le nom du programme (ici « consommer » ou « aws »). |
| 9 | <code>import sys</code> | sys donne accès à l'interpréteur ; on s'en sert à la dernière ligne pour renvoyer le code de sortie à Windows. |
| 11 | <code>from src import etl_aws</code> | Importe le module de l'ETL sur AWS (S3, Glue, Athena), lancé par la commande « aws ». |
| 12 | <code>from src.flux import consommateur</code> | Importe le consommateur Kafka, lancé par la commande « consommer ». |
| 13 | <code>from src.journal import configurer_journal</code> | Importe la fonction qui prépare le journal (console + fichier logs/pipeline.log). |
| 14 | <code>from src.pipeline import main as executer_pipeline</code> | Importe la fonction main du pipeline sous un autre nom, executer\_pipeline, pour ne pas la confondre avec le main de ce fichier. |
| 17 | <code>def main(arguments=None):</code> | Définit la fonction principale. Le paramètre arguments vaut None en usage normal (argparse lit alors la ligne de commande) ; les tests lui passent une liste, par exemple ["aws"]. |
| 18 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Lance la commande demandée et retourne son code de sortie.&quot;&quot;&quot;</code> | Docstring : la fonction lance une commande et retourne son code de sortie (0 = succès, 1 = échec). |
| 19 | <code>&nbsp;&nbsp;&nbsp;&nbsp;analyseur = argparse.ArgumentParser(description=&quot;Observatoire Hydro-Québec&quot;)</code> | Crée l'analyseur d'arguments, avec une description affichée par python mod\_main.py --help. |
| 20 | <code>&nbsp;&nbsp;&nbsp;&nbsp;analyseur.add_argument(</code> | Déclare l'argument attendu. L'appel continue sur les lignes suivantes. |
| 21 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;commande&quot;, nargs=&quot;?&quot;, default=&quot;pipeline&quot;, choices=[&quot;pipeline&quot;, &quot;consommer&quot;, &quot;aws&quot;],</code> | « commande » est un argument positionnel ; nargs="?" le rend facultatif, default="pipeline" donne sa valeur s'il est absent, et choices refuse toute autre valeur avec un message d'erreur clair. |
| 22 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;help=&quot;pipeline (par défaut), consommer ou aws&quot;,</code> | Le texte d'aide affiché pour cet argument. |
| 23 | <code>&nbsp;&nbsp;&nbsp;&nbsp;)</code> | Ferme l'appel à add\_argument. |
| 24 | <code>&nbsp;&nbsp;&nbsp;&nbsp;commande = analyseur.parse_args(arguments).commande</code> | Lit les arguments, puis garde seulement la commande choisie. |
| 26 | <code>&nbsp;&nbsp;&nbsp;&nbsp;if commande == &quot;consommer&quot;:</code> | Si l'utilisateur a demandé « consommer »… |
| 27 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;configurer_journal()</code> | …on prépare d'abord le journal, pour voir les messages du consommateur… |
| 28 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return consommateur.main()</code> | …puis on lance le consommateur Kafka et on retourne son code de sortie. |
| 29 | <code>&nbsp;&nbsp;&nbsp;&nbsp;if commande == &quot;aws&quot;:</code> | Même logique pour la commande « aws ». |
| 30 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;configurer_journal()</code> | Le journal est préparé avant toute chose. |
| 31 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return etl_aws.main()</code> | Lance l'ETL sur AWS et retourne son code de sortie. |
| 32 | <code>&nbsp;&nbsp;&nbsp;&nbsp;return executer_pipeline()</code> | Aucune des deux : c'est le pipeline complet. Il prépare lui-même son journal, c'est pourquoi on ne l'appelle pas ici. |
| 35 | <code>if __name__ == &quot;__main__&quot;:</code> | Cette condition n'est vraie que si le fichier est lancé directement (python mod\_main.py), pas s'il est importé par un test. |
| 36 | <code>&nbsp;&nbsp;&nbsp;&nbsp;sys.exit(main())</code> | Appelle main() et transmet son résultat à sys.exit : Windows et le Planificateur de tâches reçoivent 0 ou 1 et savent si l'exécution a réussi. |
