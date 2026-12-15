# Livrables du TP

Tout ce qui se remet ou se présente pour le cours 420-C71-BB, au même endroit.

| Livrable | Fichier | Pour quoi faire |
|---|---|---|
| Rapport | [PDF](rapport-observatoire-hydro-quebec.pdf) · [Word](rapport-observatoire-hydro-quebec.docx) | Le document à remettre : question, sources, démarche, architecture, chaque outil du cours, résultats, tests, limites |
| Présentation | [PowerPoint](presentation-observatoire-hydro-quebec.pptx) · [PDF](presentation-observatoire-hydro-quebec.pdf) | Les 15 diapositives de la soutenance, avec les notes de discours dans le PowerPoint |
| Tableau consolidé | [CSV d'exemple](../exemple/observatoire_exemple.csv) | Le livrable du pipeline : une ligne par heure, neuf colonnes |
| Code commenté | [Une page par fichier](../code-commente/README.md) | Chaque ligne de code et son explication, pour préparer les questions |
| Conception | [Diagrammes UML](../conception.md) | L'architecture ETL et six diagrammes, avec leurs explications |
| Conformité | [Exigences de l'énoncé](../conformite-enonce.md) | Chaque exigence du TP et l'endroit du dépôt qui y répond |
| Lien avec le cours | [Le cours et le TP](../cours-et-tp.md) | Chaque notion vue en classe et où elle se trouve dans le projet |
| Orchestration | [Comparaison et travail Airflow](../orchestration.md) | Airflow, Prefect, Luigi et NiFi comparés, et le DAG T1 → T2 → T3 |

## Démonstration en soutenance

Dans l'ordre, environ 5 minutes :

1. `python mod_main.py` : la collecte, le contrôle de qualité et le résumé dans le terminal.
2. http://localhost:8080 : le DAG `observatoire_hydro_quebec` dans la vue Graph, puis `travail_airflow` et le journal de T2.
3. La console Athena : `SELECT * FROM demande_horaire LIMIT 10;`, si une session Learner Lab est ouverte.
4. GitHub : le README, son graphique animé et la chaîne CI verte.

Les chiffres du rapport et de la présentation portent sur les données du 10 au 14 décembre 2026. Les graphiques du README, eux, sont redessinés à chaque collecte.
