<div align="center">

# Observatoire Hydro-Québec

**Un pipeline de collecte qui réunit trois sources ouvertes pour comprendre quand et pourquoi le Québec consomme le plus d'électricité.**

[![CI](https://github.com/ForceTranquille/observatoire-hydro-quebec/actions/workflows/ci.yml/badge.svg)](https://github.com/ForceTranquille/observatoire-hydro-quebec/actions/workflows/ci.yml)
[![Tests](https://img.shields.io/badge/tests-206-2EA44F?logo=pytest&logoColor=white)](docs/guide-technique.md#13-tests)
[![Couverture](https://img.shields.io/badge/couverture-88%25-2EA44F?logo=pytest&logoColor=white)](docs/guide-technique.md#couverture)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org)
[![Documentation](https://img.shields.io/badge/documentation-site_web-0B3D6B)](https://forcetranquille.github.io/observatoire-hydro-quebec/)

![Profil horaire de la demande d'électricité au Québec, une courbe par jour complet : deux pointes par jour](docs/captures/profil-horaire.gif)

<sub>Redessiné à chaque collecte, à partir des vraies données d'Hydro-Québec.</sub>

</div>

## La question

Hydro-Québec publie sa demande d'électricité en temps réel, mais n'en garde que 48 heures. Sans collecte régulière, il n'y a pas d'historique, et un chiffre seul ne dit pas grand-chose : pour lire 28 000 MW un matin de décembre, il faut l'heure, la température et la capacité du réseau.

> **Comment la demande varie-t-elle selon l'heure et la température, et quelle part de la capacité de production les pointes représentent-elles ?**

Projet du cours 420-C71-BB – Collecte de données, au Collège de Bois-de-Boulogne.

## Ce que fait le pipeline

| Étape | Ce qu'elle fait |
|---|---|
| Collecte | La demande d'Hydro-Québec aux 15 minutes et la température de Montréal par API ; les 63 centrales hydroélectriques par scraping de Wikipédia, après lecture du `robots.txt` |
| Zone brute | Chaque collecte est gardée telle quelle dans un JSON daté, ce qui bâtit l'historique au-delà de 48 heures |
| Contrôle de qualité | Doublons retirés, trous et variations brusques signalés, aucune mesure supprimée |
| Consolidation | Un tableau horaire : demande, température, taux d'utilisation de la capacité, heure et type de jour |
| Stockage | CSV, PostgreSQL et MongoDB ; la demande passe aussi par Kafka ; le tableau est publié sur AWS (S3, Glue, Athena) |
| Automatisation | Airflow lance tout le pipeline à 0 h, 6 h, 12 h et 18 h, avec deux nouveaux essais en cas d'échec |

Python, pandas, Beautiful Soup, PostgreSQL, MongoDB, Kafka, Docker Compose, GitHub Actions, AWS et Airflow.

## Premiers résultats

Sur les données du 10 au 14 décembre 2026 :

- Deux pointes par jour, vers 7 h–8 h et vers 17 h–18 h ; le creux est vers 3 h.
- La mesure la plus haute atteint 28 492 MW, environ 77 % de la puissance hydroélectrique installée.
- La nuit, chaque degré de plus fait baisser la demande d'environ 470 MW.

![Demande de nuit selon la température à Montréal, avec la droite de tendance](docs/captures/demande-temperature.gif)

Les habitudes de vie fixent l'heure des pointes, la température leur niveau. Ces résultats portent sur quelques jours et se préciseront avec l'historique.

## Démarrage rapide

Prérequis : Python 3.11 ou plus récent, Git, et Docker Desktop pour les bases, Kafka et Airflow.

```powershell
git clone https://github.com/ForceTranquille/observatoire-hydro-quebec.git
cd observatoire-hydro-quebec
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

Copy-Item .env.example .env                       # puis remplacer les deux mots de passe
docker compose up -d                              # PostgreSQL, MongoDB, Zookeeper et Kafka
python mod_main.py                                # le pipeline complet
docker compose --profile airflow up -d --build    # Airflow sur http://localhost:8080
```

Pour une démo avec AWS et Airflow, une fois le Learner Lab démarré et Docker Desktop lancé, `python mod_main.py demarrer` fait tout le reste : identifiants du lab, buckets de la session, Athena, conteneurs et déclenchement du DAG ([détails](docs/guide-technique.md#tout-démarrer-en-une-commande)).

Sans Docker, le pipeline tourne quand même : il écrit le CSV et note dans le journal que les bases sont sautées. Les autres commandes (`consommer`, `aws`, tests) sont dans le [guide technique](docs/guide-technique.md#16-exploitation).

## Documentation

| Page | Ce qu'on y trouve |
|---|---|
| [Le TP, exigence par exigence](docs/enonce.md) | La conformité à l'énoncé, les besoins en données, le workflow, l'éthique, l'approche 2, le travail Airflow et la correspondance avec chaque séance du cours |
| [Guide technique](docs/guide-technique.md) | Chaque module et chaque fonction, le contrôle de qualité, les tests, Docker, la CI, AWS, Airflow, les décisions techniques et les limites |
| [Conception](docs/conception.md) | L'architecture ETL et six diagrammes UML |
| [Code commenté](docs/code-commente/README.md) | Les fichiers Python, ligne par ligne |
| [Livrables](docs/README.md#livrables) | Le rapport, la présentation et le plan de la démonstration |

La même documentation est publiée en [site web](https://forcetranquille.github.io/observatoire-hydro-quebec/), avec un menu et une recherche.

## Auteur

**Rabi Marhoum**, analyste-programmeur, données et IA<br>
AEC Spécialiste en IA, Collège de Bois-de-Boulogne · [GitHub](https://github.com/ForceTranquille) · [Portfolio](https://forcetranquille.github.io)
