# Le cours et le TP

Ce document reprend, séance par séance, les notions vues en classe dans le cours 420-C71-BB, et montre où chacune se retrouve dans le projet. Les notions marquées « à venir » sont planifiées dans la [feuille de route](https://github.com/ForceTranquille/observatoire-hydro-quebec#feuille-de-route).

| Statut | Sens |
|---|---|
| ✅ | Appliqué dans le code ou la documentation |
| 🔜 | À venir, étape planifiée |
| ➖ | Hors de la portée du C71 (vu en classe pour situer le cours) |

## 24 septembre : introduction générale

| Notion | Dans le projet | Statut |
|---|---|---|
| Le chemin du programme : programmation Python, puis collecte programmée, puis collecte AWS | Le pipeline Python, sa collecte programmée (Planificateur de tâches puis Airflow) et l’ETL sur AWS sont en place | ✅ |
| C71 est la mine : il extrait le minerai que C72 raffine et que C74 façonne | Le projet s'arrête au tableau consolidé, prêt pour le prétraitement et la modélisation. Aucun modèle n'est entraîné ici | ✅ |
| Processus de développement d'un modèle : collecte, EDA, prétraitement, développement, évaluation, production | La collecte livre un DataFrame tabulaire ; le [livrable](https://github.com/ForceTranquille/observatoire-hydro-quebec#livrable) décrit chaque colonne pour l'étape suivante | ✅ |
| Le DataFrame : axe 0 pour les données (lignes), axe 1 pour les descripteurs (colonnes) | Une ligne par heure (axe 0), neuf colonnes (axe 1) : la date, les descripteurs et la demande, future variable cible | ✅ |
| Données structurées, semi-structurées et non structurées | Les deux API livrent du JSON (semi-structuré), Wikipédia du HTML (semi-structuré), et le livrable est un CSV (structuré). Voir [les sources](https://github.com/ForceTranquille/observatoire-hydro-quebec#les-trois-sources) | ✅ |
| Données d'entraînement et données réelles : loi normale, valeurs aberrantes, dérive (*drift*) | Le contrôle de qualité signale les variations aberrantes au lieu de les supprimer, et la dérive est citée dans les [limites](https://github.com/ForceTranquille/observatoire-hydro-quebec#limites-connues) | ✅ |
| Rôles : ingénieur de données, gouvernance, anonymisation, DPO | Le projet joue le rôle de l'ingénieur de données. Gouvernance et anonymisation sont traitées dans [Éthique et sécurité](https://github.com/ForceTranquille/observatoire-hydro-quebec#éthique-et-sécurité) | ✅ |
| Outils de collecte (SSIS, Fabric, Azure, AWS) ou programmation | Collecte programmée en Python, puis chargement sur AWS avec S3, Glue et Athena | ✅ |
| Projet de base : `mod_main.py` et un environnement `.venv` | `mod_main.py` à la racine est le point d'entrée ; les bibliothèques sont installées dans `.venv` | ✅ |
| PEP 8 : `snake_case` pour les variables et fonctions, `MAJUSCULES` pour les constantes, `CamelCase` pour les classes | `ajouter_taux_utilisation()`, `SEUIL_VARIATION_MW`, `ErreurCollecte`, `Centrale` | ✅ |
| Intelligence artificielle, apprentissage supervisé, non supervisé, par renforcement | Contexte du programme ; le tableau horaire servira plus tard à un modèle de régression | ➖ |

## 8 octobre : tests et boucles

| Notion | Dans le projet | Statut |
|---|---|---|
| Structures de test : `if`, `elif`, `else` | Les décisions du contrôle de qualité et de la collecte de secours, par exemple dans `collecter()` | ✅ |
| Boucles `for` et `while`, `range()` | Parcours des lignes du tableau Wikipédia, des fichiers bruts et des mesures | ✅ |
| Contrainte de validité (dénominateur ≠ 0) | Un graphique sans assez de points n'est pas tracé ; une ligne de tableau incomplète est ignorée | ✅ |
| TP de session : domaine, thème, données, équipe de 2 ou 3, présentation de 20 minutes | Domaine : énergie. Thème : la demande d'électricité selon l'heure et la température. Données : trois sources ouvertes | ✅ |

## 15 octobre : fonctions

| Notion | Dans le projet | Statut |
|---|---|---|
| Paradigme procédural : des fonctions qui reçoivent des données | Chaque module est un ensemble de fonctions courtes, une responsabilité chacune | ✅ |
| Docstrings et refactorisation | Chaque fonction a sa docstring ; le code a été remanié plusieurs fois, les tests servant de filet | ✅ |
| `__name__` vaut `'__main__'` quand le module est lancé directement | `mod_main.py` et plusieurs modules ont un bloc `if __name__ == "__main__":` pour être testés à la main | ✅ |
| Consolidation : plusieurs types de sources (fichiers, JSON, BDR, NoSQL, API REST, scraping, streaming) vers un DataFrame | `fusion.py` consolide deux API et un scraping en un seul DataFrame horaire | ✅ |
| Bases de données relationnelles (BDR) et NoSQL | `persistance.py` enregistre le tableau dans PostgreSQL (tables, clés primaires, contraintes) et dans MongoDB (documents JSON), deux serveurs lancés avec `docker-compose.yml` | ✅ |
| Proposition de projet sur une page | Résumée dans la section [Pourquoi ce projet](https://github.com/ForceTranquille/observatoire-hydro-quebec#pourquoi-ce-projet) | ✅ |

## 22 octobre : séquences et collections

| Notion | Dans le projet | Statut |
|---|---|---|
| `list` : mutable, doublons permis, indexation | Liste des centrales, liste des mesures, liste des fichiers bruts | ✅ |
| `tuple` : immuable | `Centrale` est un `NamedTuple`, donc immuable | ✅ |
| `set` : unicité des éléments | Les doublons de date sont retirés par `retirer_doublons()` (même idée, appliquée au DataFrame) | ✅ |
| `dict` et JSON : clé et valeur, `items()`, `keys()`, `values()` | `COLONNES_UTILES` associe les titres de Wikipédia aux noms de nos colonnes ; les réponses JSON des API sont lues comme des dictionnaires | ✅ |

## 29 octobre : classes et objets

| Notion | Dans le projet | Statut |
|---|---|---|
| Besoins, identification, modélisation dans un diagramme de domaine | Le [diagramme des modules et fonctions](conception.md#3-modules-et-fonctions) | ✅ |
| Classe, attributs, méthodes, constructeur, objets | `Centrale` (attributs `nom`, `puissance_mw`, `type`… et méthodes `vers_dict()`, `depuis_dict()`) ; `ErreurCollecte` hérite d'`Exception` | ✅ |
| Collaboration entre objets | Le pipeline crée les objets `Centrale`, les sérialise dans la zone brute, puis les relit pour calculer la capacité | ✅ |

## 2 novembre : collecte à partir de fichiers et pipeline ETL

| Notion | Dans le projet | Statut |
|---|---|---|
| La collecte, fondement du processus ML (C71 → C75 → C74) | Le livrable du projet est l'entrée de l'EDA et du prétraitement | ✅ |
| Caractériser les sources, puis les données de chaque source | Tableau des [trois sources](https://github.com/ForceTranquille/observatoire-hydro-quebec#les-trois-sources) : méthode, fréquence, format, type de données, licence | ✅ |
| Structure de travail : A consolidation, B orchestration, C chaîne CI | A : `fusion.py`. B : `pipeline.py` et le Planificateur de tâches, puis le DAG Airflow de `orchestration/`. C : GitHub Actions | ✅ |
| Biais des données | Une seule ville pour la température : biais documenté dans les [limites](https://github.com/ForceTranquille/observatoire-hydro-quebec#limites-connues) | ✅ |
| Fournisseur et courtier de données : pipeline, base NoSQL, puis service API pour les clients | La base MongoDB joue le rôle du stockage du courtier ; un service API pourrait la servir. Aucune donnée personnelle : rien à anonymiser avant une jointure. Voir [Éthique et sécurité](https://github.com/ForceTranquille/observatoire-hydro-quebec#éthique-et-sécurité) | ✅ |
| Pipeline ETL : extraction, transformation, chargement | Le découpage même du code : `collecte/`, `transformation.py` · `qualite.py` · `fusion.py`, `stockage.py` | ✅ |
| Sérialiser et désérialiser (SERDER) | Les objets `Centrale` sont sérialisés en JSON dans la zone brute (`vers_dict()`), puis désérialisés (`depuis_dict()`) | ✅ |
| Organisation du projet : `mod_main.py`, le modèle (classes), les entrées-sorties (fichiers), les utilitaires | `mod_main.py` ; `modele.py` ; `stockage.py` pour lire et écrire les fichiers ; `affichage.py` pour les utilitaires. Le nom `io` n'est pas utilisé, car il masquerait le module `io` de Python | ✅ |

## 5 novembre : collecte par API JSON

| Notion | Dans le projet | Statut |
|---|---|---|
| Client et serveur : connexion, récupération, fermeture, extraction (*parsing*) | `requests.get()` ouvre la connexion, lit la réponse puis la ferme ; `response.json()` fait l'extraction | ✅ |
| Appels d'API : la disponibilité de l'*endpoint* n'est pas garantie | Délai maximal, contrôle du code HTTP et du JSON, et repli sur le dernier fichier brut si la source tombe | ✅ |
| Clé d'API et authentification | Les deux API choisies sont ouvertes, sans clé. Aucun secret dans le dépôt | ✅ |
| Combiner API et scraping dans un même TP | Deux API et un scraping | ✅ |

## 19 novembre : web scraping et Docker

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

## 26 novembre et 3 décembre : Kafka et AWS

| Notion | Dans le projet | Statut |
|---|---|---|
| Collecte en flux (*streaming*) : vitesse, volume, variété | La demande d'Hydro-Québec arrive toutes les 15 minutes : chaque mesure est publiée dans Kafka en plus du traitement par lots | ✅ |
| Kafka : producteur, courtier, sujet (*topic*), consommateur, découplage, Zookeeper | `flux/producteur.py` publie dans le sujet `hydro-quebec.demande` ; `flux/consommateur.py` lit avec un groupe et range dans MongoDB | ✅ |
| Kafka et Zookeeper dans Docker, avec `docker-compose.yml` | Deux services de `docker-compose.yml`, à côté de PostgreSQL et MongoDB | ✅ |
| ETL sur AWS : S3 en entrée, robot d'exploration (*crawler*) Glue, requêtes Athena, S3 en sortie, rôle IAM | `etl_aws.py` : buckets `observatoire-hydro-quebec-input` et `-output`, crawler avec le rôle `LabRole`, requête Athena, résultat publié dans S3 | ✅ |

## 7 décembre : outils collaboratifs

| Notion | Dans le projet | Statut |
|---|---|---|
| Git et GitHub : dépôt local, *commit*, *push*, branche `main` | Le projet est versionné sur GitHub depuis sa première ligne | ✅ |
| Chaîne CI en six étapes : *pull*, *push*, serveur CI, *build*, notification, livrable | `.github/workflows/ci.yml` : `flake8`, 195 tests contre un PostgreSQL jetable, image Docker, résumé, rapport de tests en artefact | ✅ |
| CI puis CD : du développement à la production | La CI tourne à chaque push ; le chargement vers AWS se lance à la main, car les identifiants du Learner Lab expirent à chaque session | ✅ |
| Orchestration avec Airflow : workflow, DAG, opérateurs (`BashOperator`, `PythonOperator`), dépendances | `orchestration/dag_observatoire.py` : neuf tâches, du `BashOperator` de démarrage au `BashOperator` de fin, avec l'extraction, la transformation et le chargement (PostgreSQL et MongoDB avec Python, graphiques, AWS) et le flux Kafka, toutes les 6 heures. Voir le [guide technique](guide-technique.md#17-orchestration-avec-airflow) | ✅ |
| Travail Airflow : comparer 3 ou 4 outils d'orchestration, puis T1 → T2 → T3 dans un conteneur Docker | [Orchestration](enonce.md#5-travail-airflow) : Airflow, Prefect, Luigi et NiFi comparés ; `orchestration/dag_travail_airflow.py` : T1 et T3 en `BashOperator`, T2 `imprimer()` → `collecter()` en `PythonOperator`, validé dans l'interface web | ✅ |
