# Conformité à l'énoncé du TP

Chaque exigence de l'énoncé du TP 420-C71-BB, et l'endroit du dépôt qui y répond.

| Exigence | Où elle est couverte | Vérification |
|---|---|---|
| 1. Travail individuel ou en équipe de 2 ou 3 | Travail individuel | — |
| 2. Collecte par web scraping et par appels d'API | `src/collecte/scraping_centrales.py` ; `src/collecte/api_demande.py`, `src/collecte/api_meteo.py` | `tests/test_scraping_centrales.py`, `test_api_demande.py`, `test_api_meteo.py` |
| 2. Approche 1 : programmation Python | Tout le dépôt | `pytest -q` : 190 tests sans Internet |
| 2. Approche 2 : outil ou agent IA | [Approche 2](approche2-agent-ia.md) : essais et comparaison | — |
| 3. Notation et workflow, décrits avant le code | [Workflow](workflow.md) | — |
| 4.a.i Domaine d'intérêt | Énergie électrique au Québec ([besoins](besoins-donnees.md)) | — |
| 4.a.ii Besoins en données | [Besoins en données](besoins-donnees.md) | — |
| 4.a.iii Collecte avec des modules appropriés | `requests`, `beautifulsoup4`, `urllib.robotparser`, `pandas` | `requirements.txt` |
| 4.a.iv Accès aux données par une API | Hydro-Québec et Open-Meteo, deux API REST en JSON | `tests/test_integration.py` (sources en direct) |
| 4.a.v Représentation en DataFrame | `src/transformation.py`, `src/fusion.py` : un DataFrame horaire consolidé | `tests/test_fusion.py` ; exemple dans `docs/exemple/` |
| 4.b Code Python dans des modules dédiés | Un module par responsabilité : `collecte/`, `transformation`, `qualite`, `fusion`, `stockage`, `persistance`, `modele` | [Conception](conception.md) |
| Éthique de la collecte | [Éthique et conformité](ethique-collecte.md) | `tests/test_robots.py`, tests de la pause aléatoire |
| Sérialisation et modèle objet (SERDER) | `src/modele.py` : `Centrale.vers_dict()` et `Centrale.depuis_dict()` | `tests/test_modele.py` |
| Persistance SQL et NoSQL, avec Python | `src/persistance.py` : PostgreSQL avec psycopg, MongoDB avec pymongo | `tests/test_persistance.py` |
| Collecte en flux avec Kafka | `src/flux/producteur.py`, `src/flux/consommateur.py` | `tests/test_flux.py` |
| Docker | `Dockerfile`, `docker-compose.yml` : bases, Kafka, pipeline et Airflow | Image du pipeline construite en CI (`docker build`) |
| Chaîne CI en six étapes | `.github/workflows/ci.yml` | GitHub Actions, à chaque push |
| ETL sur AWS (S3, Glue, Athena) | `src/etl_aws.py` | `tests/test_etl_aws.py`, avec `moto` |
| Orchestration avec Airflow | `src/orchestration/dag_observatoire.py` : neuf tâches, toutes les 6 heures | `tests/test_orchestration.py` |
| Travail Airflow : comparaison d'outils, puis T1 → T2 → T3 | [Orchestration](orchestration.md) ; `src/orchestration/dag_travail_airflow.py` | Validation dans l'interface web d'Airflow |
