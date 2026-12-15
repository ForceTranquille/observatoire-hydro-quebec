# Le TP, exigence par exigence

Tout ce que l'énoncé du TP demande, au même endroit : la conformité de chaque exigence, puis les cinq documents demandés en dehors du code. Le code lui-même est décrit dans le [guide technique](guide-technique.md).

**Sur cette page :** [Les exigences](#les-exigences-une-par-une) · [1. Besoins en données](#1-besoins-en-données) · [2. Workflow](#2-workflow-de-la-collecte) · [3. Éthique](#3-éthique-de-la-collecte) · [4. Approche 2](#4-approche-2--un-agent-ia) · [5. Travail Airflow](#5-travail-airflow)

## Les exigences, une par une

| Exigence | Où elle est couverte | Vérification |
|---|---|---|
| 1. Travail individuel ou en équipe de 2 ou 3 | Travail individuel | — |
| 2. Collecte par web scraping et par appels d'API | `src/collecte/scraping_centrales.py` ; `src/collecte/api_demande.py`, `src/collecte/api_meteo.py` | `tests/test_scraping_centrales.py`, `test_api_demande.py`, `test_api_meteo.py` |
| 2. Approche 1 : programmation Python | Tout le dépôt | `pytest -q` : 190 tests sans Internet |
| 2. Approche 2 : outil ou agent IA | [Approche 2](#4-approche-2--un-agent-ia) : essais et comparaison | — |
| 3. Notation et workflow, décrits avant le code | [Workflow](#2-workflow-de-la-collecte) | — |
| 4.a.i Domaine d'intérêt | Énergie électrique au Québec ([besoins](#1-besoins-en-données)) | — |
| 4.a.ii Besoins en données | [Besoins en données](#1-besoins-en-données) | — |
| 4.a.iii Collecte avec des modules appropriés | `requests`, `beautifulsoup4`, `urllib.robotparser`, `pandas` | `requirements.txt` |
| 4.a.iv Accès aux données par une API | Hydro-Québec et Open-Meteo, deux API REST en JSON | `tests/test_integration.py` (sources en direct) |
| 4.a.v Représentation en DataFrame | `src/transformation.py`, `src/fusion.py` : un DataFrame horaire consolidé | `tests/test_fusion.py` ; exemple dans `docs/exemple/` |
| 4.b Code Python dans des modules dédiés | Un module par responsabilité : `collecte/`, `transformation`, `qualite`, `fusion`, `stockage`, `persistance`, `modele` | [Conception](conception.md) |
| Éthique de la collecte | [Éthique et conformité](#3-éthique-de-la-collecte) | `tests/test_robots.py`, tests de la pause aléatoire |
| Sérialisation et modèle objet (SERDER) | `src/modele.py` : `Centrale.vers_dict()` et `Centrale.depuis_dict()` | `tests/test_modele.py` |
| Persistance SQL et NoSQL, avec Python | `src/persistance.py` : PostgreSQL avec psycopg, MongoDB avec pymongo | `tests/test_persistance.py` |
| Collecte en flux avec Kafka | `src/flux/producteur.py`, `src/flux/consommateur.py` | `tests/test_flux.py` |
| Docker | `Dockerfile`, `docker-compose.yml` : bases, Kafka, pipeline et Airflow | Image du pipeline construite en CI (`docker build`) |
| Chaîne CI en six étapes | `.github/workflows/ci.yml` | GitHub Actions, à chaque push |
| ETL sur AWS (S3, Glue, Athena) | `src/etl_aws.py` | `tests/test_etl_aws.py`, avec `moto` |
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

- **La demande** est la variable à expliquer. Hydro-Québec ne garde que 48 heures : il faut la collecter régulièrement pour bâtir un historique.
- **La température** est le facteur externe le plus lié au chauffage électrique, qui domine la consommation d'hiver au Québec.
- **La capacité installée** permet de mettre la pointe en perspective : 28 000 MW, c'est quelle part de ce que le réseau peut produire ?

### Données écartées

| Source envisagée | Raison |
|---|---|
| Pannes en cours d'Hydro-Québec | Utile pour un autre thème, sans lien direct avec la demande |
| Température de plusieurs villes | Plus juste, mais Montréal suffit pour une première version ; c'est noté dans les limites |
| Production par filière (éolien, thermique) | Pas de source ouverte à jour au pas horaire |

### Livrable attendu

Un tableau horaire consolidé, une ligne par heure, décrit dans le [README](../README.md#livrable) : date, demande, nombre de mesures, anomalie, température, taux d'utilisation, heure, jour et type de jour.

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

1. **Besoins.** Le domaine, la question de recherche et les données nécessaires sont fixés avant toute ligne de code ([besoins en données](#1-besoins-en-données)).
2. **Collecte, source par source.** Pour la source scrapée, le `robots.txt` est lu d'abord ; s'il refuse, aucune requête n'est envoyée vers la page. Sinon, une pause de 13, 15 ou 18 secondes, tirée au hasard, sépare les deux requêtes vers le même site. Les API sont appelées directement.
3. **Zone brute.** Chaque réponse valide est sauvegardée telle quelle dans un fichier JSON daté.
4. **Flux.** Chaque mesure de demande est aussi publiée dans Kafka ; un consommateur indépendant la range dans MongoDB, à son rythme.
5. **Secours.** Si une source ne répond pas, ou répond mal, le pipeline reprend son dernier fichier brut. S'il n'en existe aucun, il s'arrête avec le code de sortie 1.
6. **Transformation.** Typage en DataFrame, contrôle de qualité qui signale sans supprimer, puis consolidation des trois sources en un tableau horaire.
7. **Chargement.** Le tableau est écrit en CSV, puis enregistré dans une base SQL et une base NoSQL ; les graphiques sont redessinés, en image fixe et en animation.
8. **Nuage.** Pendant une session AWS Learner Lab, le CSV est déposé dans S3, catalogué par un crawler Glue et interrogé avec Athena ; le résultat est publié dans un second bucket.

Le code suit ce schéma pas à pas : `src/pipeline.py`, fonctions `extraire()`, `transformer()` et `executer()`. Toutes les 6 heures, Airflow déroule le même workflow, découpé en tâches : voir le [DAG](guide-technique.md#17-orchestration-avec-airflow) et [le cours et le TP](cours-et-tp.md).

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
| Reproductibilité | Même commande, même résultat ; 193 tests automatisés | Dépend de l'outil, de la session et de la formulation |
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
