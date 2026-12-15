<div align="center">

# Observatoire Hydro-Québec

**Un pipeline de collecte qui réunit trois sources ouvertes pour comprendre quand et pourquoi le Québec consomme le plus d'électricité.**

La demande d'Hydro-Québec aux 15 minutes, la température heure par heure et la puissance des centrales sont collectées, vérifiées, puis consolidées en un seul tableau horaire, prêt pour l'analyse et la modélisation.

[![CI](https://github.com/ForceTranquille/observatoire-hydro-quebec/actions/workflows/ci.yml/badge.svg)](https://github.com/ForceTranquille/observatoire-hydro-quebec/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org)
[![pandas 3](https://img.shields.io/badge/pandas-3-150458?logo=pandas&logoColor=white)](https://pandas.pydata.org)
[![Beautiful Soup](https://img.shields.io/badge/scraping-Beautiful_Soup-4B8BBE)](https://www.crummy.com/software/BeautifulSoup/)
[![Tests](https://img.shields.io/badge/tests-193-2EA44F?logo=pytest&logoColor=white)](#qualité)
[![Sources](https://img.shields.io/badge/sources-3_ouvertes-0B3D6B)](#les-trois-sources)
[![SQL](https://img.shields.io/badge/SQL-PostgreSQL_16-4169E1?logo=postgresql&logoColor=white)](docs/guide-technique.md#9-persistance-sql-et-nosql)
[![NoSQL](https://img.shields.io/badge/NoSQL-MongoDB_7-47A248?logo=mongodb&logoColor=white)](docs/guide-technique.md#9-persistance-sql-et-nosql)
[![Kafka](https://img.shields.io/badge/flux-Kafka-231F20?logo=apachekafka&logoColor=white)](docs/guide-technique.md#10-collecte-en-flux-avec-kafka)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](docker-compose.yml)
[![AWS](https://img.shields.io/badge/AWS-S3_·_Glue_·_Athena-FF9900?logo=amazonwebservices&logoColor=white)](docs/guide-technique.md#15-etl-sur-aws)
[![Airflow](https://img.shields.io/badge/orchestration-Airflow_3-017CEE?logo=apacheairflow&logoColor=white)](docs/guide-technique.md#17-orchestration-avec-airflow)
[![UML](https://img.shields.io/badge/conception-6_diagrammes_UML-6A4CE2)](docs/conception.md)

![Profil horaire de la demande d'électricité au Québec, une courbe par jour complet : deux pointes par jour](docs/captures/profil-horaire.gif)

<sub>Animation redessinée automatiquement à chaque collecte, à partir des vraies données d'Hydro-Québec : les courbes se tracent heure par heure.</sub>

</div>

## Sommaire

- [Pourquoi ce projet](#pourquoi-ce-projet)
- [Démarche](#démarche)
- [Fonctionnalités](#fonctionnalités)
- [Premiers résultats](#premiers-résultats)
- [Les trois sources](#les-trois-sources)
- [Architecture](#architecture)
- [Le cœur : un contrôle de qualité qui signale sans cacher](#le-cœur--un-contrôle-de-qualité-qui-signale-sans-cacher)
- [Conception](#conception)
- [Décisions techniques](#décisions-techniques)
- [Éthique et sécurité](#éthique-et-sécurité)
- [Qualité](#qualité)
- [Démarrage rapide](#démarrage-rapide)
- [Livrable](#livrable)
- [Limites connues](#limites-connues)
- [Documentation détaillée](#documentation-détaillée)
- [Feuille de route](#feuille-de-route)
- [Auteur](#auteur)

## Pourquoi ce projet

Hydro-Québec publie sa demande d'électricité en temps réel, mais seulement sur une fenêtre de 48 heures. Ce qui n'est pas collecté disparaît. Et un chiffre seul ne dit pas grand-chose : 28 000 MW un matin de décembre, est-ce beaucoup ? Est-ce le froid ? L'heure de pointe ? Que reste-t-il comme marge au réseau ?

Ce projet répond à une question précise :

> **Comment la demande d'électricité au Québec varie-t-elle selon l'heure de la journée et la température, et quelle part de la capacité de production les pointes représentent-elles ?**

Pour y répondre, il faut trois sources qui n'ont ni la même fréquence, ni le même format, ni le même mode d'accès. Le pipeline les collecte, garde une copie intacte de chaque collecte, contrôle leur qualité et les consolide en un seul tableau horaire. Ce tableau servira ensuite de base à un modèle de prévision de la demande.

Projet réalisé dans le cadre du cours **420-C71-BB – Collecte de données**, au Collège de Bois-de-Boulogne.

## Démarche

Le processus a été décrit avant d'écrire le code, comme le demande l'énoncé :

| Étape | Document |
|---|---|
| Fixer le domaine, la question et les données nécessaires | [Besoins en données](docs/besoins-donnees.md) |
| Décrire le processus avec une notation et un workflow | [Workflow](docs/workflow.md) |
| Fixer les règles de collecte avant la première requête | [Éthique et conformité](docs/ethique-collecte.md) |
| Comparer le code Python à un agent IA | [Approche 2](docs/approche2-agent-ia.md) |
| Vérifier chaque exigence de l'énoncé | [Conformité à l'énoncé](docs/conformite-enonce.md) |

## Fonctionnalités

| Étape | Ce qu'elle fait |
|---|---|
| **Collecte par API** | Télécharge la demande d'Hydro-Québec (JSON, aux 15 minutes) et la température horaire de Montréal (Open-Meteo). Gère les délais dépassés, les codes HTTP, le JSON invalide et les structures inattendues. |
| **Collecte par scraping** | Vérifie le `robots.txt`, s'identifie avec un `User-Agent`, puis extrait le tableau des centrales hydroélectriques de Wikipédia avec Beautiful Soup. |
| **Zone brute** | Sauvegarde chaque collecte, telle que reçue, dans un fichier JSON daté. Rien n'y est jamais modifié. |
| **Historique** | Combine tous les fichiers bruts pour dépasser la fenêtre de 48 heures de la source. |
| **Contrôle de qualité** | Retire les doublons, signale les trous dans la série et les variations brusques, sans supprimer aucune mesure. |
| **Consolidation** | Passe la demande à l'heure, la fusionne avec la température, calcule le taux d'utilisation de la capacité et ajoute l'heure, le jour et le type de jour. |
| **Chargement** | Écrit le tableau consolidé en CSV, lisible dans Excel avec les accents. |
| **ETL sur AWS** | Dépose le tableau dans S3, le fait cataloguer par un crawler Glue, l'interroge avec Athena et publie le résultat dans un second bucket S3. |
| **Collecte en flux** | Publie chaque mesure de demande dans un sujet Kafka ; un consommateur indépendant la lit et la range dans MongoDB, sans perte ni doublon. |
| **Persistance SQL et NoSQL** | Enregistre le tableau et les centrales dans PostgreSQL (tables typées, contraintes) et dans MongoDB (documents JSON), deux serveurs lancés dans Docker, sans jamais dupliquer une heure. |
| **Graphiques** | Redessine les trois graphiques du README à partir du dernier tableau, en image fixe (PNG) et en animation (GIF) où les courbes se tracent pas à pas. Une erreur de tracé ne fait jamais échouer la collecte. |
| **Résilience** | Si une source ne répond pas, le pipeline se rabat sur son dernier fichier brut et continue. |
| **Automatisation** | Une seule commande, un code de sortie, un journal ; une exécution toutes les 6 heures par Airflow, ou par le Planificateur de tâches Windows. |
| **Orchestration avec Airflow** | Un DAG de neuf tâches, des opérateurs Bash et Python (début, extraire, transformer, charger, dessiner, publier sur AWS, diffuser et consommer le flux Kafka, fin), planifié toutes les 6 heures, avec nouvel essai automatique et suivi dans l'interface web d'Airflow. Un second DAG reprend le travail Airflow du cours (T1 → T2 → T3). |

## Premiers résultats

Sur les données collectées du 10 au 14 décembre 2026 :

- **Deux pointes par jour.** Le matin entre 7 h et 8 h, et en fin de journée vers 17 h–18 h. Le creux se situe la nuit, vers 3 h.
- **La pointe la plus haute** atteint 28 492 MW (le 11 décembre à 7 h 45), soit environ **77 %** de la puissance hydroélectrique installée.
- **Le dimanche, la pointe du matin est plus faible et plus tardive** : 26 100 MW à 8 h, contre plus de 28 200 MW en semaine.
- **La température pèse sur le niveau de la demande.** La nuit, quand les habitudes de vie jouent peu, chaque degré de plus fait baisser la demande d'environ **470 MW**.

![Demande de nuit selon la température à Montréal, avec la droite de tendance](docs/captures/demande-temperature.gif)

La réponse à la question de recherche est donc double : **les habitudes de vie fixent l'heure des pointes, et la température fixe leur niveau.**

> Ces résultats portent sur quelques jours seulement. Ils illustrent la méthode et deviendront plus solides à mesure que l'historique s'allonge.
>
> Les graphiques de ce README sont redessinés à chaque collecte par `src/graphiques.py` : ils montrent toujours les dernières données. Les chiffres du texte restent ceux de la semaine du 10 au 14 décembre.

## Les trois sources

| # | Source | Méthode | Format et type de données | Fréquence | Ce qu'elle apporte | Licence |
|---|---|---|---|---|---|---|
| 1 | [Demande d'électricité au Québec](https://www.hydroquebec.com/documents-donnees/donnees-ouvertes/), Hydro-Québec | API REST | JSON, semi-structuré | 15 minutes | Demande totale en MW, sur 48 heures | CC BY-NC 4.0 |
| 2 | [Centrales hydroélectriques au Québec](https://fr.wikipedia.org/wiki/Liste_des_centrales_hydro%C3%A9lectriques_au_Qu%C3%A9bec), Wikipédia | Scraping | HTML, semi-structuré | Fixe | Puissance installée de 63 centrales | CC BY-SA 4.0 |
| 3 | [Open-Meteo](https://open-meteo.com/) | API REST | JSON, semi-structuré | 1 heure | Température à Montréal | CC BY 4.0 |

Chaque source a demandé son propre travail d'observation avant d'écrire une ligne de code :

- **Hydro-Québec** range ses mesures dans une liste `details`, avec la valeur sur deux niveaux (`valeurs.demandeTotal`). Les créneaux futurs sont présents mais vides, et la demande arrive en décimal même si le navigateur affiche un entier.
- **Open-Meteo** envoie deux listes parallèles, les heures d'un côté et les températures de l'autre, associées par leur position. Les heures futures contiennent des prévisions.
- **Wikipédia** écrit les nombres à la française (`1 903` avec une espace insécable, `204,5` avec une virgule) et colle des notes de bas de page aux noms.

**Validation croisée de la source scrapée :** 63 centrales pour 36 778 MW, contre 62 centrales et 36 885 MW dans le rapport annuel 2023 d'Hydro-Québec. L'écart est de 0,3 %.

## Architecture

Un découpage ETL strict : chaque module a une seule responsabilité. La collecte ne nettoie rien, la transformation ne télécharge rien, et le pipeline se contente d'enchaîner les étapes. Le schéma du flux est dans la [conception](docs/conception.md#architecture-etl).

| Couche | Modules | Rôle |
|---|---|---|
| **Extraction** | `collecte/api_demande.py`, `api_meteo.py`, `robots.py`, `scraping_centrales.py`, `erreurs.py` | Deux API JSON et un scraper. Toutes les pannes deviennent une seule `ErreurCollecte`. |
| **Transformation** | `transformation.py`, `qualite.py`, `fusion.py` | JSON vers DataFrame typé, contrôle de qualité, passage à l'heure et fusion. |
| **Chargement** | `stockage.py` | Zone brute JSON datée, tableau final en CSV. |
| **Nuage** | `etl_aws.py` | S3, Glue et Athena avec boto3, lancés par `python mod_main.py aws`. |
| **Flux** | `flux/producteur.py`, `flux/consommateur.py` | Producteur et consommateur Kafka, découplés par un sujet. |
| **Persistance** | `persistance.py` | PostgreSQL et MongoDB, écritures idempotentes. |
| **Modèle** | `modele.py` | La classe `Centrale`, un `NamedTuple` sérialisé en JSON et désérialisé à la lecture. |
| **DAG Airflow** | `orchestration/etapes.py`, `orchestration/dag_observatoire.py`, `orchestration/dag_travail_airflow.py` | Les étapes du pipeline en tâches indépendantes, qui se passent les données par les fichiers. |
| **Point d'entrée et utilitaires** | `mod_main.py`, `pipeline.py`, `journal.py`, `config.py`, `affichage.py`, `graphiques.py` | Point d'entrée unique, journal, paramètres, résumé et graphiques animés. |

```
observatoire-hydro-quebec/
├── src/
│   ├── collecte/            Extraction : deux API, un scraper, le robots.txt
│   ├── transformation.py    JSON → DataFrame typé et enrichi
│   ├── qualite.py           Doublons, trous, variations brusques
│   ├── fusion.py            Passage à l'heure, fusion, taux d'utilisation
│   ├── stockage.py          Zone brute JSON, CSV, dernier fichier
│   ├── modele.py            Classe Centrale (NamedTuple), sérialisation
│   ├── persistance.py       Base SQL (PostgreSQL) et base NoSQL (MongoDB)
│   ├── flux/                Producteur et consommateur Kafka
│   ├── etl_aws.py           S3, crawler Glue, Athena
│   ├── orchestration/       Étapes, DAG du pipeline et DAG du travail Airflow
│   ├── graphiques.py        Graphiques PNG et GIF animés, redessinés à chaque collecte
│   ├── pipeline.py          Point d'entrée unique
│   └── config.py            URL, paramètres, chemins, seuil
├── tests/                   Un fichier de tests par module, et un vrai fichier figé
├── docs/                    Guide technique, conception UML, orchestration, lien avec le cours, captures, exemple
├── .github/workflows/ci.yml Chaîne d'intégration continue en six étapes
├── Dockerfile               Image du pipeline
├── docker-compose.yml       PostgreSQL, MongoDB, Zookeeper, Kafka, le pipeline et Airflow
├── .env.example             Modèle de configuration, sans vrai mot de passe
└── mod_main.py              Point d'entrée unique : pipeline, consommer, aws
```

## Le cœur : un contrôle de qualité qui signale sans cacher

Le 11 décembre à 10 h 45, la demande passe de 26 243 MW à 21 696 MW, soit **−4 547 MW en 15 minutes**, puis reste basse. Cette chute a servi de cas réel pour construire le contrôle de qualité.

![Chronologie de la demande : trous de collecte en gris, heures signalées en rouge](docs/captures/qualite-chronologie.gif)

La démarche suivie, de l'observation à la décision :

1. **Hypothèse** : une valeur provisoire, corrigée plus tard par Hydro-Québec.
2. **Test** : deux collectes à 14 minutes d'intervalle donnent la même valeur. Hypothèse écartée.
3. **Voisines** : ce n'est pas un point isolé, mais un changement de niveau soutenu.
4. **Météo** : +1 °C, une variation normale qui n'explique rien.
5. **Cause** : aucune panne majeure rapportée ce jour-là.
6. **Décision** : la mesure est **signalée, documentée et conservée**. Sa cause reste inconnue.

Le seuil de détection n'est pas inventé : il vient des données. Les variations normales entre deux mesures de 15 minutes ne dépassent pas 784 MW, même pendant la montée rapide du matin. Le seuil est fixé à 2 000 MW.

La règle ne compare que des mesures **réellement consécutives**. Sans cette précaution, la reprise après un trou de 36 heures aurait déclenché une fausse alerte :

```python
INTERVALLE_NORMAL = pd.Timedelta(minutes=15)

def signaler_variations_brusques(df, seuil_mw=SEUIL_VARIATION_MW):
    """Ajoute les colonnes variation_mw et anomalie, sans supprimer aucune ligne."""
    df = df.copy()

    consecutives = df["date"].diff() == INTERVALLE_NORMAL
    df["variation_mw"] = df["demande_mw"].diff().where(consecutives)
    df["anomalie"] = df["variation_mw"].abs() > seuil_mw
    ...
```

Le drapeau `anomalie` suit la donnée jusqu'au tableau final : une heure qui contient une mesure suspecte reste marquée après le passage à l'heure. Toute analyse future peut choisir de l'inclure ou de l'exclure.

## Conception

La conception est documentée par six diagrammes UML, réunis avec leurs explications dans **[docs/conception.md](docs/conception.md)**. Leurs sources Mermaid sont versionnées avec le code, dans [`docs/uml/`](docs/uml/).

| Diagramme | Ce qu'il montre |
|---|---|
| [Architecture ETL](docs/conception.md#architecture-etl) | Le chemin des données, de l'extraction aux graphiques |
| [Cas d'utilisation](docs/conception.md#1-cas-dutilisation) | Les acteurs (analyste, planificateur, trois sources) et ce qu'ils font avec le système |
| [Composants](docs/conception.md#2-composants-et-packages) | Les modules regroupés en packages et leurs dépendances, dont les DAG Airflow |
| [Modules et fonctions](docs/conception.md#3-modules-et-fonctions) | Les fonctions publiques de chaque module et l'exception commune |
| [Séquence](docs/conception.md#4-séquence-dune-exécution) | Le déroulement d'une exécution, panne comprise |
| [Activité](docs/conception.md#5-activité--le-contrôle-de-qualité) | Les décisions du contrôle de qualité, mesure par mesure |
| [Déploiement](docs/conception.md#6-déploiement) | Ce qui tourne sur le poste, dans Docker (bases, Kafka, Airflow), sur Internet, sur GitHub et sur AWS |

## Décisions techniques

| Choix | Pourquoi |
|---|---|
| **Une zone brute jamais modifiée** | La source ne garde que 48 heures. Les fichiers bruts permettent de bâtir l'historique, de rejouer la transformation après une correction, et servent de secours en cas de panne. |
| **Des noms de fichiers `AAAAMMJJ_HHMM`** | L'ordre alphabétique devient l'ordre chronologique. Trouver le fichier le plus récent se fait avec un simple tri. |
| **Une seule exception, `ErreurCollecte`** | Cinq façons d'échouer (délai, réseau, statut HTTP, JSON invalide, structure), une seule erreur à surveiller pour le pipeline. Les autres erreurs, celles du code, restent visibles. |
| **Signaler au lieu de supprimer** | On ne sait pas si l'anomalie du 11 décembre est réelle. La supprimer serait une décision cachée ; la signaler laisse le choix à l'analyse. |
| **Le tableau Wikipédia repéré par ses titres** | Les colonnes sont trouvées par leur nom, pas par leur position. Le scraper survit à l'ajout d'un tableau ou d'une colonne. |
| **Fusion `inner` sur l'heure** | Seules les heures présentes des deux côtés sont gardées. Les prévisions météo et les heures sans demande sont écartées automatiquement. |
| **Fuseau `America/Toronto` demandé à Open-Meteo** | Sans lui, les heures seraient en UTC, décalées de 5 heures, et la fusion serait fausse sans aucun message d'erreur. |
| **CSV en `utf-8-sig`** | La marque d'ordre des octets fait qu'Excel affiche correctement les accents. |
| **PostgreSQL et MongoDB dans Docker** | Deux vrais serveurs, lancés par un seul `docker compose up -d`, avec des volumes nommés pour garder les données. Les contraintes `CHECK` de PostgreSQL refusent une demande négative ou une heure hors de 0 à 23. |
| **Identifiants dans un `.env` non versionné** | `config.py` et `docker-compose.yml` lisent le même fichier `.env`. Seul le modèle `.env.example`, sans vrai mot de passe, est dans le dépôt. |
| **Kafka en plus du lot, pas à la place** | Le CSV reste produit toutes les 6 heures ; Kafka ajoute une voie en flux, découplée, pour la demande aux 15 minutes. |
| **La date comme clé des messages** | L'offset n'est confirmé qu'après l'écriture dans MongoDB : un message relu remplace son document au lieu de le dupliquer. |
| **Une base absente ne bloque rien** | Sans configuration, l'écriture est sautée ; en panne, elle est journalisée en `ERROR`. Le CSV reste le livrable de référence. |
| **La date comme clé, en SQL comme en NoSQL** | Relancer le pipeline met une heure à jour au lieu de la dupliquer : la persistance est idempotente. |
| **Un seul point d'entrée et un code de sortie** | `python mod_main.py` renvoie 0 ou 1 : le Planificateur de tâches et la chaîne CI savent si l'exécution a réussi. Aucun fichier de script à côté : tout passe par `mod_main.py` et les modules. |
| **Airflow dans Docker, avec sa propre base** | Airflow ne tourne pas sous Windows : il vit dans un conteneur du profil `airflow`. Son historique d'exécutions va dans une base PostgreSQL séparée, pour que la base du projet ne contienne que des données d'Hydro-Québec. Le DAG est un module de `src/orchestration/`, lu par Airflow, jamais lancé à la main. |
| **Des tâches qui se passent des fichiers, pas des tableaux** | Chaque tâche Airflow tourne dans son propre processus. Elles s'échangent les données par la zone brute et le CSV consolidé ; seul le chemin du CSV passe d'une tâche à l'autre. |
| **Airflow en local plutôt qu'un service en ligne** | Les identifiants du Learner Lab AWS expirent après chaque session. La collecte reste locale et continue ; la tâche `publier_aws` publie vers le nuage quand une session est ouverte, et se met en « sautée » sinon. |
| **Les buckets du Learner Lab, avec des dossiers `input/` et `output/`** | Le Learner Lab interdit de créer un bucket et de supprimer un objet. L'ETL écrit donc dans les deux buckets fournis, rangés par dossiers, et remplace un seul objet à chaque dépôt au lieu d'en accumuler. |
| **Des opérateurs Bash et Python, comme en classe** | Le DAG reprend la forme vue dans le cours (`BashOperator`, `PythonOperator`, dépendances avec `>>`) plutôt que les décorateurs, plus récents mais moins explicites. |
| **Des GIF à côté des PNG** | GitHub anime un GIF directement dans le README. Le PNG reste pour le rapport et la présentation. |

## Éthique et sécurité

- **Le `robots.txt` est vérifié par le code avant tout scraping.** S'il interdit l'accès, répond 403 ou ne répond pas, la collecte est abandonnée. La règle est dans le code, pas seulement dans le rapport.
- **Le robot s'identifie** avec le nom du projet et un moyen de contact.
- **Les requêtes sont espacées** : 13, 15 ou 18 secondes, au hasard, entre le `robots.txt` et la page.
- Détail des règles et des verdicts : [Éthique et conformité de la collecte](docs/ethique-collecte.md).
- **Quatre collectes par jour au plus.** La fenêtre de 48 heures de la source laisse une large marge.
- **Aucune donnée personnelle**, donc rien à anonymiser avant une jointure. Les trois sources sont des données publiques agrégées.
- **Un robot honnête.** Le `User-Agent` identifie le projet. Pas de proxy ni d'horaire aléatoire pour masquer l'origine des requêtes : le site autorise la collecte, et quatre requêtes par jour ne le justifieraient pas.
- **Aucun secret dans le dépôt.** Les identifiants AWS restent dans le fichier de configuration local d'AWS, en dehors du projet.
- **Les licences sont respectées** : mention des sources, usage non commercial pour les données d'Hydro-Québec.

## Qualité

| | |
|---|---|
| **Tests unitaires** | 184 tests `pytest`, un fichier par module. Les réponses HTTP sont simulées avec `monkeypatch`, MongoDB avec `mongomock`, AWS avec `moto`, Kafka avec de faux producteurs et consommateurs. Les tests PostgreSQL utilisent le vrai serveur de Docker, dans un schéma temporaire supprimé après chaque test. |
| **Données réelles figées** | 6 tests sur une vraie réponse d'Hydro-Québec, versionnée dans `tests/donnees/` pour rester reproductible. |
| **Intégration continue** | À chaque push : `flake8`, les 190 tests contre un vrai PostgreSQL et la construction de l'image Docker, sur GitHub Actions. Le rapport de tests est publié comme livrable. |
| **Intégration** | 3 tests sur les sources en direct, marqués `integration` et exclus par défaut. |
| **Cas réels** | Chaque difficulté observée a son test : l'espace insécable de Wikipédia, la chute du 11 décembre, le trou de 36 heures, une source en panne avec et sans fichier de secours, un graphique qui plante. |
| **Résilience** | Code de sortie 0 ou 1, journal à quatre niveaux, repli sur le dernier fichier brut quand une source ne répond pas, deux nouveaux essais par tâche dans Airflow. |
| **Validation croisée** | Le profil horaire calculé par Athena, dans le nuage, est identique à celui calculé par pandas sur le poste, à 1 MW près (arrondi). Les 63 centrales scrapées concordent à 0,3 % avec le rapport annuel d'Hydro-Québec. |
| **Exécutions de bout en bout** | Le pipeline, le flux Kafka (158 messages publiés et relus), l'ETL AWS (24 lignes de résultat dans Athena) et les deux DAG Airflow ont été exécutés pour de vrai. |

```powershell
pip install -r requirements-dev.txt               # outils de test
pytest -q                                        # 190 tests, sans Internet (6 demandent PostgreSQL, 3 demandent Airflow)
pytest -q -m integration                         # 3 tests, sources en direct
```

## Démarrage rapide

**Prérequis :** Python 3.11 ou plus récent, et Git. Docker Desktop pour les bases, Kafka et Airflow.

```powershell
git clone https://github.com/ForceTranquille/observatoire-hydro-quebec.git
cd observatoire-hydro-quebec

python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

python mod_main.py
```

**Bases de données** (Docker Desktop requis) :

```powershell
Copy-Item .env.example .env      # puis remplacer les deux mots de passe dans .env
docker compose up -d             # PostgreSQL, MongoDB, Zookeeper et Kafka
python mod_main.py               # pipeline complet, publie aussi la demande dans Kafka
python mod_main.py consommer     # lit le flux Kafka et le range dans MongoDB
docker compose run --rm pipeline # ou : le pipeline entier dans un conteneur
python mod_main.py aws           # ETL sur AWS (session Learner Lab ouverte)
docker compose --profile airflow up -d --build   # Airflow : interface sur http://localhost:8080
```

Dans Airflow, deux DAG apparaissent : `observatoire_hydro_quebec`, le pipeline complet toutes les 6 heures, et `travail_airflow`, l'exercice T1 → T2 → T3 du cours. Il faut activer chacun avec son interrupteur.

Sans Docker, le pipeline tourne quand même : il écrit le CSV et signale dans le journal que les bases sont sautées.

Le pipeline collecte les trois sources, contrôle la qualité, consolide, écrit le CSV dans `data/processed/`, l'enregistre dans PostgreSQL et MongoDB, redessine les graphiques et affiche un résumé :

![Exécution du pipeline dans PowerShell : collecte, contrôle de qualité, consolidation et profil horaire](docs/captures/pipeline-terminal.png)

| Tâche | Commande |
|---|---|
| Collecte automatique sans Airflow, toutes les 6 heures (`<projet>` = chemin complet du dossier ; ne pas l'activer en même temps qu'Airflow) | `schtasks /Create /TN "Observatoire HQ - Collecte" /TR "<projet>\.venv\Scripts\python.exe <projet>\mod_main.py" /SC HOURLY /MO 6 /F` |
| Redessiner les graphiques sans recollecter | `python -m src.graphiques` |
| Interroger la base SQL (demande moyenne et pointe par jour) | `python -m src.persistance` |
| Lire la fin du journal | `Get-Content logs\pipeline.log -Encoding UTF8 -Tail 20` |

## Livrable

Le livrable du pipeline est un tableau horaire consolidé. Un exemple réel est versionné dans [`docs/exemple/observatoire_exemple.csv`](docs/exemple/observatoire_exemple.csv) : 71 heures, du 10 au 14 décembre 2026.

| Colonne | Type | Description | Exemple |
|---|---|---|---|
| `date` | date et heure | Début de l'heure, heure du Québec | `2026-12-10 07:00:00` |
| `demande_mw` | entier | Moyenne des mesures de l'heure, en MW | `28247` |
| `nb_mesures` | entier | Mesures de 15 minutes dans l'heure (4 si complète) | `4` |
| `anomalie` | booléen | Au moins une mesure de l'heure a été signalée | `False` |
| `temperature_c` | décimal | Température à Montréal, en °C | `-1.9` |
| `taux_utilisation_pct` | décimal | Demande ÷ puissance installée, en % | `76.8` |
| `heure` | entier | Heure de la journée, de 0 à 23 | `7` |
| `jour_semaine` | texte | Nom du jour | `jeudi` |
| `type_jour` | texte | `semaine` ou `fin de semaine` | `semaine` |

## Limites connues

- **Historique court.** La collecte a été interrompue du 11 décembre à 11 h 30 au 13 décembre à minuit ; ces données sont perdues. C'est ce qui a mené à l'automatisation.
- **La détection repère les ruptures, pas les niveaux anormaux.** Après la chute du 11 décembre, les heures restées basses ne sont pas signalées.
- **Puissance installée n'est pas puissance disponible.** La capacité ne tient compte ni des groupes en entretien, ni de l'éolien et des centrales privées.
- **Alignement horaire.** La demande d'une heure est une moyenne sur 60 minutes ; la température est une valeur ponctuelle au début de l'heure.
- **Une seule ville.** La température de Montréal représente tout le Québec : c'est un biais connu, à corriger avec plusieurs stations pondérées par la population.
- **Dérive des données.** Un modèle entraîné sur l'hiver verra des données d'été très différentes. L'historique devra couvrir au moins une année complète.
- **Le nuage d'un compte étudiant.** Le Learner Lab interdit de créer un bucket, de supprimer un objet et de passer le rôle `LabRole` ; ses identifiants expirent à chaque session. L'ETL AWS ne tourne donc que pendant une session ouverte.
- **Airflow en mode développement.** Le conteneur utilise `airflow standalone`, sans écran de connexion, sur le poste seulement. En production, il faudrait séparer l'ordonnanceur et le serveur web, et activer l'authentification.

## Documentation détaillée

- **[Livrables](docs/livrables/README.md)** : le rapport (PDF et Word), la présentation de soutenance et le plan de la démonstration.
- [Conformité à l'énoncé](docs/conformite-enonce.md) : chaque exigence du TP et l'endroit du dépôt qui y répond.
- [Workflow](docs/workflow.md) : la notation et le schéma du processus de collecte.
- [Besoins en données](docs/besoins-donnees.md) : domaine, thème, sources retenues et écartées.
- [Approche 2](docs/approche2-agent-ia.md) : essais de collecte avec un agent IA, comparés au code Python.
- [Éthique et conformité](docs/ethique-collecte.md) : règles appliquées par le code et verdicts observés.
- [Orchestration](docs/orchestration.md) : comparaison d'Airflow, Prefect, Luigi et NiFi, et le travail Airflow du cours.
- [Code commenté ligne par ligne](docs/code-commente/README.md) : chaque fichier Python, fonction par fonction, avec l'explication de chaque ligne sous le code.
- [Guide technique](docs/guide-technique.md) : format de chaque source, rôle de chaque module et de chaque fonction, contrôle de qualité, consolidation, résilience, graphiques, journal et tests.
- [Conception](docs/conception.md) : l'architecture ETL et les six diagrammes UML, chacun avec son explication.
- [Le cours et le TP](docs/cours-et-tp.md) : chaque notion vue en classe, séance par séance, et où elle se trouve dans le projet.
- [Exemple de livrable](docs/exemple/observatoire_exemple.csv) : le tableau consolidé, tel que produit par le pipeline.

## Feuille de route

- [x] Trois sources : deux API et un scraping, avec `robots.txt`
- [x] Zone brute, historique multi-fichiers, contrôle de qualité
- [x] Consolidation horaire et taux d'utilisation
- [x] Pipeline unique, résilient, journalisé, planifié
- [x] Graphiques redessinés à chaque collecte, en PNG et en GIF animés
- [x] Modèle objet (`Centrale`), sérialisation JSON, point d'entrée `mod_main.py`
- [x] Persistance dans PostgreSQL et MongoDB, lancés avec Docker Compose
- [x] Collecte en flux avec Kafka : producteur, sujet, consommateur
- [x] Image Docker du pipeline et chaîne CI en six étapes avec GitHub Actions
- [x] ETL sur AWS : S3 en entrée, crawler Glue, requête Athena, S3 en sortie
- [x] 193 tests sur trois niveaux, conception UML
- [x] Documents de l'énoncé : workflow, besoins en données, approche 2, éthique
- [x] Pauses aléatoires de 13, 15 ou 18 s entre deux requêtes vers le même site
- [x] Orchestration avec Airflow : DAG de neuf tâches planifié toutes les 6 heures, travail Airflow du cours, comparaison Airflow, Prefect, Luigi et NiFi
- [x] Livrables : rapport, présentation, code commenté ligne par ligne
- [ ] Modèle de prévision de la demande (cours suivant)

## Auteur

**Rabi Marhoum**, analyste-programmeur, données et IA, Sainte-Julienne (Québec)<br>
Projet du cours 420-C71-BB – Collecte de données, AEC Spécialiste en IA, Collège de Bois-de-Boulogne<br>
[GitHub](https://github.com/ForceTranquille) · [Portfolio](https://forcetranquille.github.io)
