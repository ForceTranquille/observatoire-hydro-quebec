# Orchestration : comparaison des outils et travail Airflow

Ce document répond au travail Airflow du cours : comparer les outils d'orchestration de workflow, puis mettre Airflow en place dans un conteneur Docker avec trois tâches en séquence.

## 1. Le besoin

Un pipeline de collecte enchaîne des étapes qui dépendent les unes des autres : télécharger, vérifier, consolider, charger. Lancé par le Planificateur de tâches, il tourne d'un seul bloc ; s'il échoue, on sait seulement qu'il a échoué. Un orchestrateur découpe le pipeline en tâches et apporte ce qu'un simple `cron` n'a pas :

- l'ordre des tâches, décrit comme un graphe orienté sans cycle (DAG) ;
- la planification et le déclenchement manuel ;
- de nouveaux essais automatiques quand une tâche échoue ;
- un journal par tâche et un historique des exécutions (succès, échec, durée) ;
- une interface pour surveiller le tout et relancer une tâche.

## 2. Quatre outils comparés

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

## 3. Le travail demandé : trois tâches en séquence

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

## 4. Le même modèle appliqué au vrai pipeline

Le DAG du projet, `observatoire_hydro_quebec`, garde la structure de l'exercice : il commence par la même tâche Bash de démarrage et se termine par la même tâche Bash de fin. Entre les deux, les tâches Python font le vrai travail :

```
debut ──► extraire ──► transformer ──► charger ─────┐
             │             ├─────────► dessiner ────┼──► fin
             │             └─────────► publier_aws ─┤
             └──► diffuser ──► consommer ───────────┘
```

La tâche `fin` utilise la règle `trigger_rule="none_failed"` : elle s'exécute même si Kafka ou AWS ont été sautés, faute de configuration, mais pas si une tâche a échoué.
