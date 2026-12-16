# Le TP, exigence par exigence

Tout ce que l'énoncé du TP demande, au même endroit : la conformité de chaque exigence, les cinq documents demandés en dehors du code, puis la correspondance avec chaque séance du cours. Le code lui-même est décrit dans le [guide technique](guide-technique.md).

**Sur cette page :** [Les exigences](#les-exigences-une-par-une) · [1. Besoins en données](#1-besoins-en-données) · [2. Workflow](#2-workflow-de-la-collecte) · [3. Éthique](#3-éthique-de-la-collecte) · [4. Approche 2](#4-approche-2--un-agent-ia) · [5. Travail Airflow](#5-travail-airflow) · [6. Le cours](#6-le-cours-séance-par-séance)

## Les exigences, une par une

| Exigence | Où elle est couverte | Vérification |
|---|---|---|
| 1. Travail individuel ou en équipe de 2 ou 3 | Travail individuel | — |
| 2. Collecte par web scraping et par appels d'API | `src/collecte/scraping_centrales.py` ; `src/collecte/api_demande.py`, `src/collecte/api_meteo.py` | `tests/test_scraping_centrales.py`, `test_api_demande.py`, `test_api_meteo.py` |
| 2. Approche 1 : programmation Python | Tout le dépôt | `pytest -q` : 203 tests sans Internet |
| 2. Approche 2 : outil ou agent IA | [Approche 2](#4-approche-2--un-agent-ia) : essais et comparaison | — |
| 3. Notation et workflow, décrits avant le code | [Workflow](#2-workflow-de-la-collecte) | — |
| 4.a.i Domaine d'intérêt | Énergie électrique au Québec ([besoins](#1-besoins-en-données)) | — |
| 4.a.ii Besoins en données | [Besoins en données](#1-besoins-en-données) | — |
| 4.a.iii Collecte avec des modules appropriés | `requests`, `beautifulsoup4`, `urllib.robotparser`, `pandas` | `requirements.txt` |
| 4.a.iv Accès aux données par une API | Hydro-Québec et Open-Meteo, deux API REST en JSON | `tests/test_integration.py` (sources en direct) |
| 4.a.v Représentation en DataFrame | `src/traitement/transformation.py`, `src/traitement/fusion.py` : un DataFrame horaire consolidé | `tests/test_fusion.py` ; exemple dans `docs/exemple/` |
| 4.b Code Python dans des modules dédiés | Un module par responsabilité : `collecte/`, `transformation`, `qualite`, `fusion`, `stockage`, `persistance`, `modele` | [Conception](conception.md) |
| Éthique de la collecte | [Éthique et conformité](#3-éthique-de-la-collecte) | `tests/test_robots.py`, tests de la pause aléatoire |
| Sérialisation et modèle objet (SERDER) | `src/commun/modele.py` : `Centrale.vers_dict()` et `Centrale.depuis_dict()` | `tests/test_modele.py` |
| Persistance SQL et NoSQL, avec Python | `src/stockage/bases.py` : PostgreSQL avec psycopg, MongoDB avec pymongo | `tests/test_bases.py` |
| Collecte en flux avec Kafka | `src/flux/producteur.py`, `src/flux/consommateur.py` | `tests/test_flux.py` |
| Docker | `Dockerfile`, `docker-compose.yml` : bases, Kafka, pipeline et Airflow | Image du pipeline construite en CI (`docker build`) |
| Chaîne CI en six étapes | `.github/workflows/ci.yml` | GitHub Actions, à chaque push |
| ETL sur AWS (S3, Glue, Athena) | `src/cloud/etl_aws.py` | `tests/test_etl_aws.py`, avec `moto` |
| Orchestration avec Airflow | `src/orchestration/dag_observatoire.py` : neuf tâches, toutes les 6 heures | `tests/test_orchestration.py` |
| Travail Airflow : comparaison d'outils, puis T1 → T2 → T3 | [Orchestration](#5-travail-airflow) ; `src/orchestration/dag_travail_airflow.py` | Validation dans l'interface web d'Airflow |

## 1. Besoins en données

### Domaine et thème

| | |
|---|---|
| **Domaine** | L'énergie électrique au Québec |
| **Thème** | La demande d'électricité selon l'heure de la journée et la température |
| **Question de recherche** | Comment la demande varie-t-elle selon l'heure et la température, et quelle part de la capacité de production les pointes représentent-elles ? |
| **Utilisation future** | Le tableau consolidé servira de base à un modèle de prévision de la demande, dans un cours suivant |

### Ce qu'il faut savoir pour répondre

| Besoin | Champs utiles | Source | Granularité | Accès | Format |
|---|---|---|---|---|---|
| Demande d'électricité du Québec | date, demande totale (MW) | Hydro-Québec, données ouvertes | 15 minutes, fenêtre glissante de 48 heures | API REST ouverte | JSON |
| Température | date, température à 2 m (°C) | Open-Meteo, Montréal | 1 heure, 7 jours passés et le jour courant | API REST ouverte, sans clé | JSON |
| Capacité de production | nom, puissance (MW), type, mise en service, région | Wikipédia, liste des centrales hydroélectriques | Instantané | Web scraping, aucune API | HTML |

### Pourquoi ces trois sources

- La demande est la variable à expliquer. Hydro-Québec n'en garde que 48 heures : il faut la collecter régulièrement pour avoir un historique.
- La température est le facteur externe le plus lié au chauffage électrique, qui domine la consommation d'hiver au Québec.
- La capacité installée donne l'échelle : elle dit quelle part de ce que le réseau peut produire une pointe de 28 000 MW représente.

### Données écartées

| Source envisagée | Raison |
|---|---|
| Pannes en cours d'Hydro-Québec | Utile pour un autre thème, sans lien direct avec la demande |
| Température de plusieurs villes | Plus juste, mais Montréal suffit pour une première version ; c'est noté dans les limites |
| Production par filière (éolien, thermique) | Pas de source ouverte à jour au pas horaire |

### Livrable attendu

Un tableau horaire consolidé, une ligne par heure, décrit dans le [guide technique](guide-technique.md#7-consolidation) : date, demande, nombre de mesures, anomalie, température, taux d'utilisation, heure, jour et type de jour.

## 2. Workflow de la collecte

L'énoncé demande de décrire le processus par une notation et un workflow, avant le code. Ce document le fait.

### La notation

Un organigramme (*flowchart*) inspiré de BPMN, dessiné en Mermaid :

| Symbole | Sens |
|---|---|
| Ovale | Début ou fin du processus |
| Rectangle | Tâche |
| Losange | Décision, avec ses deux sorties « oui » et « non » |
| Cylindre | Stockage : fichier ou base de données |
| Rectangle à double bord | Sous-processus, détaillé dans un cadre |

### Le schéma

```mermaid
flowchart TD
    A([Début : comprendre la demande<br/>d'électricité au Québec]) --> B[Définir les besoins en données]
    B --> C[[Collecte des trois sources]]

    subgraph COL["Sous-processus : collecte d'une source"]
        direction TB
        C1{Scraping ?}
        C2{robots.txt<br/>autorise ?}
        C3[Pause aléatoire<br/>13, 15 ou 18 s]
        C4[Requête HTTP<br/>User-Agent identifié]
        C5{Réponse<br/>valide ?}
        C6[(Zone brute<br/>data/raw · JSON daté)]
        C7{Fichier brut<br/>de secours ?}
        C1 -- oui --> C2
        C2 -- oui --> C3 --> C4
        C1 -- non --> C4
        C4 --> C5
        C5 -- oui --> C6
        C5 -- non --> C7
        C2 -- non --> C7
        C7 -- oui --> C6
    end

    C --> C1
    C7 -- non --> X([Fin : arrêt, code de sortie 1])
    C6 --> K[(Kafka<br/>sujet hydro-quebec.demande)]
    K -. consommateur .-> KM[(MongoDB<br/>demande_flux)]
    C6 --> D[Typage en DataFrame]
    D --> E[Contrôle de qualité<br/>doublons · trous · variations]
    E --> F[Consolidation<br/>moyenne horaire · fusion · taux]
    F --> G[(CSV consolidé<br/>data/processed)]
    G --> H[(Base SQL<br/>PostgreSQL)]
    G --> I[(Base NoSQL<br/>MongoDB)]
    G --> J[Graphiques<br/>PNG et GIF animés]
    G -. session Learner Lab .-> S3[(S3 input)]
    S3 --> GA[Crawler Glue<br/>requête Athena]
    GA --> S3O[(S3 output)]
    J --> Z([Fin : code de sortie 0])
```

Image : [`uml/workflow.png`](uml/workflow.png)

### Comment le lire

1. Le domaine, la question de recherche et les données nécessaires sont fixés avant toute ligne de code ([besoins en données](#1-besoins-en-données)).
2. Pour la source scrapée, le `robots.txt` est lu d'abord ; s'il refuse, aucune requête n'est envoyée vers la page. Sinon, une pause de 13, 15 ou 18 secondes, tirée au hasard, sépare les deux requêtes vers le même site. Les API sont appelées directement.
3. Chaque réponse valide est sauvegardée telle quelle dans un fichier JSON daté.
4. Chaque mesure de demande est aussi publiée dans Kafka ; un consommateur indépendant la range dans MongoDB, à son rythme.
5. Si une source ne répond pas, ou répond mal, le pipeline reprend son dernier fichier brut. S'il n'en existe aucun, il s'arrête avec le code de sortie 1.
6. Le pipeline type les données en DataFrame, contrôle leur qualité sans rien supprimer, puis consolide les trois sources en un tableau horaire.
7. Le tableau est écrit en CSV, puis enregistré dans une base SQL et une base NoSQL ; les graphiques sont redessinés, en image fixe et en animation.
8. Pendant une session AWS Learner Lab, le CSV est déposé dans S3, catalogué par un crawler Glue et interrogé avec Athena ; le résultat est publié dans un second bucket.

Le code suit ce schéma pas à pas : `src/pipeline.py`, fonctions `extraire()`, `transformer()` et `executer()`. Toutes les 6 heures, Airflow déroule le même workflow, découpé en tâches : voir le [DAG](guide-technique.md#17-orchestration-avec-airflow) et [le cours, séance par séance](#6-le-cours-séance-par-séance).

## 3. Éthique de la collecte

Les règles que le projet s'impose avant et pendant chaque requête vers un site externe. Elles sont appliquées par le code et vérifiées par des tests.

### Règles appliquées

| Règle | Application | Où dans le code |
|---|---|---|
| Lire le `robots.txt` avant de scraper | Aucune requête vers la page tant que le `robots.txt` ne l'autorise pas | `collecte/robots.py`, `peut_collecter()` |
| Interpréter prudemment le `robots.txt` | 200 : règles appliquées · 404 : aucune restriction déclarée · autre code ou site injoignable : refus par prudence | `peut_collecter()` |
| Respecter un refus | La page refusée n'est jamais demandée ; le pipeline se rabat sur le dernier fichier brut, s'il existe | `telecharger_page()`, `collecter()` |
| Espacer les requêtes | Pause de 13, 15 ou 18 secondes, tirée au hasard, entre le `robots.txt` et la page | `pause_aleatoire()` |
| S'identifier | `User-Agent` avec le nom du projet et un moyen de contact | `config.USER_AGENT` |
| Rester honnête | Pas de proxy ni d'adresse IP tournante pour échapper à un blocage : un robot bloqué s'arrête | Choix documenté |
| Limiter la fréquence | Quatre exécutions par jour au plus, une seule requête par source | DAG Airflow `0 */6 * * *` (ou Planificateur de tâches Windows) |
| Ne garder que l'utile | Cinq champs par centrale, la demande totale, la température | `COLONNES_UTILES`, `extraire_mesures()` |
| Protéger les personnes | Aucune donnée personnelle : rien à anonymiser avant une jointure | — |
| Citer les sources et respecter les licences | Hydro-Québec (CC BY-NC 4.0, usage non commercial), Wikipédia (CC BY-SA 4.0), Open-Meteo (CC BY 4.0) | README, section Les trois sources |
| Aucun secret dans le dépôt | Les mots de passe de PostgreSQL et MongoDB vivent dans `.env`, ignoré par Git ; les identifiants AWS restent dans le profil de l'utilisateur | `.gitignore`, `.env.example` |

### Verdicts observés

| Site | Ressource | Méthode | Décision |
|---|---|---|---|
| `www.hydroquebec.com` | `demande.json` | API, fichier de données ouvertes publié pour être réutilisé | Collecté |
| `api.open-meteo.com` | API Forecast | API publique, conditions d'utilisation : usage non commercial, moins de 10 000 appels par jour | Collecté |
| `fr.wikipedia.org` | Liste des centrales hydroélectriques au Québec | Scraping, `robots.txt` vérifié à chaque exécution et consigné dans `logs/pipeline.log` | Collecté tant que le `robots.txt` l'autorise |

### Pourquoi 13, 15 ou 18 secondes

Une pause courte et fixe ressemble à un robot agressif. Une pause longue, choisie au hasard parmi trois valeurs, répartit la charge, évite un rythme mécanique et laisse le serveur répondre aux visiteurs humains. Elle ne s'applique qu'entre deux requêtes vers le même site, jamais avant la première.

### Limites

- Le `robots.txt` exprime la politique d'un site ; il ne remplace ni ses conditions d'utilisation, ni la licence des données.
- Les API ne sont pas soumises au `robots.txt` : leurs conditions d'utilisation ont été lues à la place.

## 4. Approche 2 : un agent IA

L'énoncé demande deux approches. L'approche 1 est le code Python de ce dépôt. L'approche 2 confie tout ou partie de la collecte à un outil ou à un agent IA. Cette section compare les deux à partir d'essais réels.

### Essais réalisés

| Date | Tâche demandée à l'agent | Résultat observé |
|---|---|---|
| 24 nov. 2026 | Lire `demande.json` d'Hydro-Québec | Réussi : l'agent a décrit la structure (une liste `details` de mesures aux 15 minutes, la valeur dans `valeurs.demandeTotal`, les créneaux futurs vides) |
| 24 nov. 2026 | Proposer un collecteur Python | Réussi : le squelette a servi de point de départ, puis le code a été réécrit et testé (`src/collecte/api_demande.py`) |
| 24 nov. 2026 | Lire le `robots.txt` du site | Refusé par l'outil : l'agent n'a pas pu vérifier la politique du site |
| 28 nov. 2026 | Interroger l'API Explore de `donnees.hydroquebec.com` | Refusé par l'outil : domaine hors de sa liste autorisée |
| — | Collecter toutes les 6 heures pour bâtir un historique | Impossible : l'agent ne tourne pas en continu |

### Comparaison

| Critère | Approche 1 : Python | Approche 2 : agent IA |
|---|---|---|
| Mise en route | Écrire, tester et documenter du code | Une consigne suffit |
| Reproductibilité | Même commande, même résultat ; 206 tests automatisés | Dépend de l'outil, de la session et de la formulation |
| Respect du `robots.txt` | Vérifié par le code avant chaque scraping | Non garanti : l'outil peut refuser ou ignorer la règle |
| Collecte régulière | Toutes les 6 heures, par Airflow | Impossible sans intervention humaine |
| Contrôle de qualité | Règles explicites, testées sur des cas réels | Un résumé peut tronquer ou arrondir sans le dire |
| Meilleur usage | Le pipeline de production | Explorer vite une source inconnue, générer un premier squelette |

### Conclusion

Les deux approches se complètent. L'agent a fait gagner du temps pour **découvrir** la structure d'une source et écrire un premier jet. Le code Python, lui, **exécute** la collecte : il respecte le `robots.txt`, tourne sans surveillance, garde une trace de chaque collecte et peut être vérifié par des tests. La décision de collecter ou non une source n'est jamais déléguée à un agent.

## 5. Travail Airflow

Ce document répond au travail Airflow du cours : comparer les outils d'orchestration de workflow, puis mettre Airflow en place dans un conteneur Docker avec trois tâches en séquence.

### Le besoin

Un pipeline de collecte enchaîne des étapes qui dépendent les unes des autres : télécharger, vérifier, consolider, charger. Lancé par le Planificateur de tâches, il tourne d'un seul bloc ; s'il échoue, on sait seulement qu'il a échoué. Un orchestrateur découpe le pipeline en tâches et apporte ce qu'un simple `cron` n'a pas :

- l'ordre des tâches, décrit comme un graphe orienté sans cycle (DAG) ;
- la planification et le déclenchement manuel ;
- de nouveaux essais automatiques quand une tâche échoue ;
- un journal par tâche et un historique des exécutions (succès, échec, durée) ;
- une interface pour surveiller le tout et relancer une tâche.

### Quatre outils comparés

| | **Apache Airflow** | **Prefect** | **Luigi** | **Apache NiFi** |
|---|---|---|---|---|
| Origine | Airbnb, puis fondation Apache | Prefect Technologies | Spotify | NSA, puis fondation Apache |
| Langage du workflow | Python : un fichier par DAG, des opérateurs | Python : des fonctions décorées `@flow` et `@task` | Python : une classe par tâche, avec `requires()`, `output()` et `run()` | Aucun code : un flux dessiné dans le navigateur, bloc par bloc |
| Modèle | DAG planifié, tâches indépendantes qui se passent de petites valeurs (XCom) | Flux Python ordinaire, qui peut décider de ses tâches pendant l'exécution | Dépendances par fichiers : une tâche est faite si sa sortie existe | Flux de données continu : chaque donnée circule de processeur en processeur |
| Planification | Intégrée (`schedule`, expressions cron) | Intégrée, par les déploiements | Absente : il faut un `cron` qui lance Luigi | Intégrée, par processeur |
| Interface web | Complète : graphe, journaux, relances, historique | Complète (serveur local ou Prefect Cloud) | Minimale : l'état des tâches en cours | C'est l'outil lui-même : on y construit le flux |
| Installation | Lourde : base de métadonnées, ordonnanceur, serveur web (Docker conseillé) | Légère : `pip install`, et le flux tourne déjà sans serveur | Très légère : `pip install` | Lourde : application Java |
| Point fort pour la collecte | Standard du marché, des centaines d'opérateurs (AWS, bases de données, Kafka, Spark…) | Simplicité : du code Python presque inchangé devient un flux surveillé | Reprise naturelle : une étape déjà faite n'est pas refaite | Ingestion en continu, suivi de chaque donnée (provenance), contrôle du débit |
| Limite pour la collecte | Pensé pour le traitement par lots, pas pour le temps réel ; courbe d'apprentissage | Écosystème plus petit ; certaines fonctions sont réservées à l'offre payante | Peu de fonctions de surveillance ; plus d'ordonnanceur, plus de relances fines | Peu adapté aux transformations complexes en Python ; flux difficile à versionner dans Git |

### Ce qu'il faut retenir

- **Airflow** convient quand le pipeline est un lot planifié, composé d'étapes à surveiller une à une, avec beaucoup de services externes (bases de données, nuage). C'est l'outil le plus demandé en entreprise.
- **Prefect** convient quand on veut transformer rapidement un script Python en flux surveillé, sans installer d'infrastructure lourde.
- **Luigi** convient à de petits pipelines par fichiers, où l'essentiel est de ne pas refaire une étape terminée.
- **NiFi** convient à l'ingestion en continu de nombreuses sources, quand la circulation des données compte plus que leur transformation. Il se rapproche plus de Kafka que d'Airflow.

### Le choix pour ce projet : Airflow

| Critère du projet | Pourquoi Airflow |
|---|---|
| Une collecte par lots, toutes les 6 heures | Le cas d'usage exact d'Airflow : un DAG planifié |
| Des étapes de nature différente (API, scraping, PostgreSQL, MongoDB, Kafka, AWS) | Chaque étape devient une tâche, avec son journal et ses nouveaux essais |
| Kafka déjà en place pour le flux continu | Le temps réel est confié à Kafka ; Airflow n'a pas à le faire, ce qui écarte l'argument principal de NiFi |
| Du code Python déjà écrit et testé | Les opérateurs Python appellent les fonctions existantes, sans les réécrire |
| Un outil vu en classe, demandé sur le marché | Airflow |

### Le travail demandé : trois tâches en séquence

Le DAG `travail_airflow` (`src/orchestration/dag_travail_airflow.py`) reprend exactement l'énoncé :

| Tâche | Opérateur | Ce qu'elle fait |
|---|---|---|
| T1 `tache1_demarrage` | `BashOperator` | `echo "Démarrage de la collecte de données"` |
| T2 `tache2_imprimer` | `PythonOperator` | `imprimer()` appelle `collecter()`, qui retourne « Travail terminée », puis affiche la chaîne reçue |
| T3 `tache3_fin` | `BashOperator` | `echo "Fin du traitement"` |

La séquence T1 → T2 → T3 est écrite avec les deux méthodes vues en classe : `tache1.set_downstream(tache2)` et `tache3.set_upstream(tache2)`. Le DAG n'a pas d'horaire (`schedule=None`) : on le lance à la main.

### Validation dans l'interface web

```powershell
docker compose up -d
docker compose --profile airflow up -d --build
```

1. Ouvrir http://localhost:8080 : les deux DAG, `travail_airflow` et `observatoire_hydro_quebec`, sont listés.
2. Activer `travail_airflow` avec l'interrupteur, puis le lancer avec ▶ (*Trigger*).
3. Vue *Graph* : les trois tâches passent au vert, dans l'ordre T1, T2, T3.
4. Cliquer sur chaque tâche, puis *Logs* : T1 affiche « Démarrage de la collecte de données », T2 « Travail terminée » et T3 « Fin du traitement ». La valeur retournée par T2 est aussi visible dans l'onglet *XCom*.

Le conteneur et ses réglages sont décrits dans le [guide technique](guide-technique.md#17-orchestration-avec-airflow).

Le DAG du projet, `observatoire_hydro_quebec`, reprend la même forme (une tâche Bash au début et à la fin, des tâches Python entre les deux) : il est décrit dans le [guide technique](guide-technique.md#17-orchestration-avec-airflow).

## 6. Le cours, séance par séance

Les notions vues en classe dans le cours 420-C71-BB, séance par séance, et l'endroit du projet qui applique chacune.

| Statut | Sens |
|---|---|
| ✅ | Appliqué dans le code ou la documentation |
| ➖ | Hors de la portée du C71 (vu en classe pour situer le cours) |

### 24 septembre : introduction générale

| Notion | Dans le projet | Statut |
|---|---|---|
| Le chemin du programme : programmation Python, puis collecte programmée, puis collecte AWS | Le pipeline Python, sa collecte programmée (Planificateur de tâches puis Airflow) et l’ETL sur AWS sont en place | ✅ |
| C71 est la mine : il extrait le minerai que C72 raffine et que C74 façonne | Le projet s'arrête au tableau consolidé, prêt pour le prétraitement et la modélisation. Aucun modèle n'est entraîné ici | ✅ |
| Processus de développement d'un modèle : collecte, EDA, prétraitement, développement, évaluation, production | La collecte livre un DataFrame tabulaire ; le [livrable](guide-technique.md#7-consolidation) décrit chaque colonne pour l'étape suivante | ✅ |
| Le DataFrame : axe 0 pour les données (lignes), axe 1 pour les descripteurs (colonnes) | Une ligne par heure (axe 0), neuf colonnes (axe 1) : la date, les descripteurs et la demande, future variable cible | ✅ |
| Données structurées, semi-structurées et non structurées | Les deux API livrent du JSON (semi-structuré), Wikipédia du HTML (semi-structuré), et le livrable est un CSV (structuré). Voir [les sources](guide-technique.md#3-extraction) | ✅ |
| Données d'entraînement et données réelles : loi normale, valeurs aberrantes, dérive (*drift*) | Le contrôle de qualité signale les variations aberrantes au lieu de les supprimer, et la dérive est citée dans les [limites](guide-technique.md#19-limites-connues) | ✅ |
| Rôles : ingénieur de données, gouvernance, anonymisation, DPO | Le projet joue le rôle de l'ingénieur de données. Gouvernance et anonymisation sont traitées dans [Éthique et sécurité](#3-éthique-de-la-collecte) | ✅ |
| Outils de collecte (SSIS, Fabric, Azure, AWS) ou programmation | Collecte programmée en Python, puis chargement sur AWS avec S3, Glue et Athena | ✅ |
| Projet de base : `mod_main.py` et un environnement `.venv` | `mod_main.py` à la racine est le point d'entrée ; les bibliothèques sont installées dans `.venv` | ✅ |
| PEP 8 : `snake_case` pour les variables et fonctions, `MAJUSCULES` pour les constantes, `CamelCase` pour les classes | `ajouter_taux_utilisation()`, `SEUIL_VARIATION_MW`, `ErreurCollecte`, `Centrale` | ✅ |
| Intelligence artificielle, apprentissage supervisé, non supervisé, par renforcement | Contexte du programme ; le tableau horaire servira plus tard à un modèle de régression | ➖ |

### 8 octobre : tests et boucles

| Notion | Dans le projet | Statut |
|---|---|---|
| Structures de test : `if`, `elif`, `else` | Les décisions du contrôle de qualité et de la collecte de secours, par exemple dans `collecter()` | ✅ |
| Boucles `for` et `while`, `range()` | Parcours des lignes du tableau Wikipédia, des fichiers bruts et des mesures | ✅ |
| Contrainte de validité (dénominateur ≠ 0) | Un graphique sans assez de points n'est pas tracé ; une ligne de tableau incomplète est ignorée | ✅ |
| TP de session : domaine, thème, données, équipe de 2 ou 3, présentation de 20 minutes | Domaine : énergie. Thème : la demande d'électricité selon l'heure et la température. Données : trois sources ouvertes | ✅ |

### 15 octobre : fonctions

| Notion | Dans le projet | Statut |
|---|---|---|
| Paradigme procédural : des fonctions qui reçoivent des données | Chaque module est un ensemble de fonctions courtes, une responsabilité chacune | ✅ |
| Docstrings et refactorisation | Chaque fonction a sa docstring ; le code a été remanié plusieurs fois, les tests servant de filet | ✅ |
| `__name__` vaut `'__main__'` quand le module est lancé directement | `mod_main.py` et plusieurs modules ont un bloc `if __name__ == "__main__":` pour être testés à la main | ✅ |
| Consolidation : plusieurs types de sources (fichiers, JSON, BDR, NoSQL, API REST, scraping, streaming) vers un DataFrame | `traitement/fusion.py` consolide deux API et un scraping en un seul DataFrame horaire | ✅ |
| Bases de données relationnelles (BDR) et NoSQL | `stockage/bases.py` enregistre le tableau dans PostgreSQL (tables, clés primaires, contraintes) et dans MongoDB (documents JSON), deux serveurs lancés avec `docker-compose.yml` | ✅ |
| Proposition de projet sur une page | Résumée dans la section [La question](https://github.com/ForceTranquille/observatoire-hydro-quebec#la-question) | ✅ |

### 22 octobre : séquences et collections

| Notion | Dans le projet | Statut |
|---|---|---|
| `list` : mutable, doublons permis, indexation | Liste des centrales, liste des mesures, liste des fichiers bruts | ✅ |
| `tuple` : immuable | `Centrale` est un `NamedTuple`, donc immuable | ✅ |
| `set` : unicité des éléments | Les doublons de date sont retirés par `retirer_doublons()` (même idée, appliquée au DataFrame) | ✅ |
| `dict` et JSON : clé et valeur, `items()`, `keys()`, `values()` | `COLONNES_UTILES` associe les titres de Wikipédia aux noms de nos colonnes ; les réponses JSON des API sont lues comme des dictionnaires | ✅ |

### 29 octobre : classes et objets

| Notion | Dans le projet | Statut |
|---|---|---|
| Besoins, identification, modélisation dans un diagramme de domaine | Le [diagramme des modules et fonctions](conception.md#3-modules-et-fonctions) | ✅ |
| Classe, attributs, méthodes, constructeur, objets | `Centrale` (attributs `nom`, `puissance_mw`, `type`… et méthodes `vers_dict()`, `depuis_dict()`) ; `ErreurCollecte` hérite d'`Exception` | ✅ |
| Collaboration entre objets | Le pipeline crée les objets `Centrale`, les sérialise dans la zone brute, puis les relit pour calculer la capacité | ✅ |

### 2 novembre : collecte à partir de fichiers et pipeline ETL

| Notion | Dans le projet | Statut |
|---|---|---|
| La collecte, fondement du processus ML (C71 → C75 → C74) | Le livrable du projet est l'entrée de l'EDA et du prétraitement | ✅ |
| Caractériser les sources, puis les données de chaque source | Tableau des [trois sources](guide-technique.md#3-extraction) : méthode, format, fréquence, licence | ✅ |
| Structure de travail : A consolidation, B orchestration, C chaîne CI | A : `traitement/fusion.py`. B : `pipeline.py` et le Planificateur de tâches, puis le DAG Airflow de `orchestration/`. C : GitHub Actions | ✅ |
| Biais des données | Une seule ville pour la température : biais documenté dans les [limites](guide-technique.md#19-limites-connues) | ✅ |
| Fournisseur et courtier de données : pipeline, base NoSQL, puis service API pour les clients | La base MongoDB joue le rôle du stockage du courtier ; un service API pourrait la servir. Aucune donnée personnelle : rien à anonymiser avant une jointure. Voir [Éthique et sécurité](#3-éthique-de-la-collecte) | ✅ |
| Pipeline ETL : extraction, transformation, chargement | Le découpage même du code : `collecte/`, `traitement/transformation.py` · `traitement/qualite.py` · `traitement/fusion.py`, `stockage/fichiers.py` | ✅ |
| Sérialiser et désérialiser (SERDER) | Les objets `Centrale` sont sérialisés en JSON dans la zone brute (`vers_dict()`), puis désérialisés (`depuis_dict()`) | ✅ |
| Organisation du projet : `mod_main.py`, le modèle (classes), les entrées-sorties (fichiers), les utilitaires | `mod_main.py` ; `commun/modele.py` ; `stockage/fichiers.py` pour lire et écrire les fichiers ; `sortie/affichage.py` pour les utilitaires. Le nom `io` n'est pas utilisé, car il masquerait le module `io` de Python | ✅ |

### 5 novembre : collecte par API JSON

| Notion | Dans le projet | Statut |
|---|---|---|
| Client et serveur : connexion, récupération, fermeture, extraction (*parsing*) | `requests.get()` ouvre la connexion, lit la réponse puis la ferme ; `response.json()` fait l'extraction | ✅ |
| Appels d'API : la disponibilité de l'*endpoint* n'est pas garantie | Délai maximal, contrôle du code HTTP et du JSON, et repli sur le dernier fichier brut si la source tombe | ✅ |
| Clé d'API et authentification | Les deux API choisies sont ouvertes, sans clé. Aucun secret dans le dépôt | ✅ |
| Combiner API et scraping dans un même TP | Deux API et un scraping | ✅ |

### 19 novembre : web scraping et Docker

| Notion | Dans le projet | Statut |
|---|---|---|
| Absence d'API : la donnée n'est accessible que par scraping | La liste des centrales n'existe que sous forme de page web | ✅ |
| Usage professionnel : éthique, aspect juridique, conditions d'utilisation | Le `robots.txt` est vérifié par le code ; la licence CC BY-SA est respectée | ✅ |
| Étapes : se connecter, récupérer les balises HTML, en extraire la donnée | `telecharger_page()`, `trouver_tableau_centrales()`, `extraire_centrales()` avec Beautiful Soup | ✅ |
| Ajouter un en-tête (*header*) à la requête | Un `User-Agent` qui nomme le projet et donne un moyen de contact | ✅ |
| Horaires aléatoires de scraping | `pause_aleatoire()` attend 13, 15 ou 18 secondes, au hasard, entre le `robots.txt` et la page | ✅ |
| Proxies aléatoires pour éviter les bannissements | Pas utilisés, par choix : Wikipédia autorise la collecte, et masquer l'origine des requêtes irait contre l'éthique. Le robot reste identifiable | ✅ |
| Vérifier si la page est en HTML ou générée en JavaScript (sinon Selenium) | Le tableau est présent dans le HTML ; s'il disparaissait, `trouver_tableau_centrales()` lèverait une erreur claire | ✅ |
| `NamedTuple` | `Centrale` | ✅ |
| Image, conteneur, `docker-compose.yml` | PostgreSQL et MongoDB tournent dans des conteneurs, décrits dans `docker-compose.yml` avec des volumes nommés | ✅ |
| Serveur, machine virtuelle, conteneur ; `Dockerfile` | `Dockerfile` sur `python:3.11-slim`, dépendances d'abord, `.dockerignore` sans secret ; service `pipeline` dans `docker-compose.yml` | ✅ |

### 26 novembre et 3 décembre : Kafka et AWS

| Notion | Dans le projet | Statut |
|---|---|---|
| Collecte en flux (*streaming*) : vitesse, volume, variété | La demande d'Hydro-Québec arrive toutes les 15 minutes : chaque mesure est publiée dans Kafka en plus du traitement par lots | ✅ |
| Kafka : producteur, courtier, sujet (*topic*), consommateur, découplage, Zookeeper | `flux/producteur.py` publie dans le sujet `hydro-quebec.demande` ; `flux/consommateur.py` lit avec un groupe et range dans MongoDB | ✅ |
| Kafka et Zookeeper dans Docker, avec `docker-compose.yml` | Deux services de `docker-compose.yml`, à côté de PostgreSQL et MongoDB | ✅ |
| ETL sur AWS : S3 en entrée, robot d'exploration (*crawler*) Glue, requêtes Athena, S3 en sortie, rôle IAM | `cloud/etl_aws.py` : buckets `observatoire-hydro-quebec-input` et `-output`, crawler avec le rôle `LabRole`, requête Athena, résultat publié dans S3 | ✅ |

### 7 décembre : outils collaboratifs

| Notion | Dans le projet | Statut |
|---|---|---|
| Git et GitHub : dépôt local, *commit*, *push*, branche `main` | Le projet est versionné sur GitHub depuis sa première ligne | ✅ |
| Chaîne CI en six étapes : *pull*, *push*, serveur CI, *build*, notification, livrable | `.github/workflows/ci.yml` : `flake8`, 203 tests contre un PostgreSQL jetable, image Docker, résumé, rapport de tests en artefact | ✅ |
| CI puis CD : du développement à la production | La CI tourne à chaque push ; le chargement vers AWS se lance à la main, car les identifiants du Learner Lab expirent à chaque session | ✅ |
| Orchestration avec Airflow : workflow, DAG, opérateurs (`BashOperator`, `PythonOperator`), dépendances | `orchestration/dag_observatoire.py` : neuf tâches, du `BashOperator` de démarrage au `BashOperator` de fin, avec l'extraction, la transformation et le chargement (PostgreSQL et MongoDB avec Python, graphiques, AWS) et le flux Kafka, toutes les 6 heures. Voir le [guide technique](guide-technique.md#17-orchestration-avec-airflow) | ✅ |
| Travail Airflow : comparer 3 ou 4 outils d'orchestration, puis T1 → T2 → T3 dans un conteneur Docker | [Orchestration](enonce.md#5-travail-airflow) : Airflow, Prefect, Luigi et NiFi comparés ; `orchestration/dag_travail_airflow.py` : T1 et T3 en `BashOperator`, T2 `imprimer()` → `collecter()` en `PythonOperator`, validé dans l'interface web | ✅ |
