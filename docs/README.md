# Documentation

La documentation de l'Observatoire Hydro-Québec tient en cinq pages et un dossier de livrables. Chaque sujet est traité à un seul endroit ; les autres pages y renvoient.

## Par où commencer

| Vous êtes… | Lisez d'abord | Puis |
|---|---|---|
| **Correcteur du TP** | [Le TP, exigence par exigence](enonce.md) : chaque exigence et où elle se trouve | Les [livrables](#livrables), puis [le cours et le TP](cours-et-tp.md) |
| **Recruteur ou gestionnaire** | Le [README du projet](../README.md) : la question, les résultats, les choix | La [présentation](livrables/presentation-observatoire-hydro-quebec.pdf), 15 diapositives |
| **Développeur** | Le [guide technique](guide-technique.md) : chaque module et chaque fonction | La [conception](conception.md), puis le [code commenté](code-commente/README.md) |

## Les pages

| Page | Ce qu'on y trouve | Longueur |
|---|---|---|
| [Le TP, exigence par exigence](enonce.md) | La conformité à l'énoncé, les besoins en données, le workflow, l'éthique de la collecte, l'approche 2 (agent IA) et le travail Airflow | 5 sections |
| [Guide technique](guide-technique.md) | Le format de chaque source, le rôle de chaque module et de chaque fonction, la qualité, la persistance, Kafka, Docker, la CI, AWS et Airflow, les tests | 17 sections |
| [Conception](conception.md) | L'architecture ETL et six diagrammes UML, chacun avec son explication | 7 diagrammes |
| [Code commenté](code-commente/README.md) | Chaque fichier Python, fonction par fonction, avec l'explication de chaque ligne | Une page par fichier |
| [Le cours et le TP](cours-et-tp.md) | Chaque notion vue en classe, séance par séance, et l'endroit du projet qui l'applique | 10 séances |

## Livrables

| Livrable | Fichiers | Contenu |
|---|---|---|
| Rapport | [PDF](livrables/rapport-observatoire-hydro-quebec.pdf) · [Word](livrables/rapport-observatoire-hydro-quebec.docx) | 16 sections, de la question aux limites, 17 pages |
| Présentation | [PDF](livrables/presentation-observatoire-hydro-quebec.pdf) · [PowerPoint](livrables/presentation-observatoire-hydro-quebec.pptx) | 15 diapositives ; les notes de discours sont dans le PowerPoint |
| Tableau consolidé | [CSV d'exemple](exemple/observatoire_exemple.csv) | Le livrable du pipeline : une ligne par heure, neuf colonnes |

### Démonstration en soutenance

Environ 5 minutes, dans cet ordre :

1. `python mod_main.py` : la collecte, le contrôle de qualité et le résumé dans le terminal.
2. http://localhost:8080 : le DAG `observatoire_hydro_quebec` dans la vue Graph, puis `travail_airflow` et le journal de T2.
3. La console Athena : `SELECT * FROM demande_horaire LIMIT 10;`, si une session Learner Lab est ouverte.
4. GitHub : le README, son graphique animé et la chaîne CI verte.

Les chiffres du rapport et de la présentation portent sur les données du 10 au 14 décembre 2026. Les graphiques du README, eux, sont redessinés à chaque collecte.

## Ce que contient le dossier

```
docs/
├── README.md            cette page
├── enonce.md            le TP, exigence par exigence
├── guide-technique.md   le fonctionnement interne, module par module
├── conception.md        l'architecture et les diagrammes UML
├── cours-et-tp.md       les notions du cours et où elles sont appliquées
├── code-commente/       une page par fichier Python
├── livrables/           rapport et présentation, en PDF, Word et PowerPoint
├── uml/                 sources Mermaid (.mmd) et images (.png) de chaque diagramme
├── captures/            graphiques (PNG et GIF animés) redessinés à chaque collecte
└── exemple/             un tableau consolidé réel
```
